# -*- coding: utf-8 -*-
from database import TicketDatabase
from agents import ceo_agent
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
import joblib
from routing import route_ticket
import time
import logging
import re
import json
import os
from datetime import datetime, timedelta
from collections import defaultdict
import difflib
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import threading

# Import voice agent modules
try:
    from voice_agent import voice_agent, CallRecord, IssueCategory
    from call_handler import call_handler
    VOICE_AGENT_AVAILABLE = True
    logger_voice = logging.getLogger("voice_agent")
except ImportError as e:
    logger_voice = logging.getLogger("voice_agent")
    logger_voice.warning(f"Voice agent modules not available: {e}")
    VOICE_AGENT_AVAILABLE = False

APPLICATIONS_FILE = "applications.json"

def load_applications() -> list:
    if not os.path.exists(APPLICATIONS_FILE):
        return []
    with open(APPLICATIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_application(app: dict):
    apps = load_applications()
    apps.append(app)
    with open(APPLICATIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(apps, f, indent=2, ensure_ascii=False)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Input validation model
class TicketInput(BaseModel):
    text: str = Field(..., min_length=5, max_length=1000, description="Ticket description")
    
    @validator('text')
    def validate_text(cls, v):
        if not v.strip():
            raise ValueError('Ticket text cannot be empty or whitespace only')
        return v.strip()


# Voice Call Input Models
class IncomingCallRequest(BaseModel):
    customer_phone: str = Field(..., description="Customer phone number")
    customer_name: str = Field(..., description="Customer name")


class VoiceInputRequest(BaseModel):
    call_id: str = Field(..., description="Call ID from incoming call")
    voice_text: str = Field(..., min_length=1, max_length=2000, description="Transcribed voice input or raw audio")


class CallEndRequest(BaseModel):
    call_id: str = Field(..., description="Call ID to end")
    satisfaction_score: int = Field(..., ge=1, le=5, description="Customer satisfaction (1-5)")
    resolution: str = Field(default="", description="Brief description of resolution")

app = FastAPI(
    title="AI Ticket Routing Service",
    description="Automated ticket classification and routing system",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Disable browser caching for static files (development helper)
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class NoCacheStaticMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

app.add_middleware(NoCacheStaticMiddleware)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Load the trained models
try:
    cat_model = joblib.load("category_model.pkl")
    pri_model = joblib.load("priority_model.pkl")
    logger.info("Models loaded successfully")
except Exception as e:
    logger.error(f"Failed to load models: {e}")
    raise

import secrets

# Demo users (in production replace with a real database + hashed passwords)
DEMO_USERS = {
    "admin@supportai.io":  {"password": "admin123", "role": "admin",  "name": "Admin User"},
    "agent@supportai.io":  {"password": "agent123", "role": "agent",  "name": "Support Agent"},
}

tickets_processed = 0
total_latency = 0

# Initialize ticket database for fraud duplicate detection
db = TicketDatabase()

# Auto-learning state
model_version = db.get_latest_model_version()
trend_check_counter = 0
MIN_CORRECTIONS_FOR_RETRAIN = 20
retrain_lock = threading.Lock()

# ─────────────────────────────────────────────────────────────
# FRAUD DETECTION ENGINE
# ─────────────────────────────────────────────────────────────

# Session-based submission tracking (in-memory)
# { session_id: [ { "text": ..., "timestamp": ... }, ... ] }
submission_tracker = defaultdict(list)

# ── Toxicity keyword lists ──
TOXIC_SEVERE = [
    "idiot", "stupid", "moron", "dumb", "pathetic", "disgusting", "trash",
    "garbage", "useless", "incompetent", "braindead", "clown", "joke",
    "worthless", "loser", "shut up", "go to hell", "damn", "crap", "suck",
    "piece of", "absolute joke", "waste of time", "waste of money"
]

TOXIC_THREATS = [
    "i will sue", "lawsuit", "legal action", "my lawyer", "court",
    "press charges", "report you", "get you fired", "destroy your company",
    "burn down", "kill", "threaten", "gonna regret", "watch out",
    "you'll pay", "i'll make sure", "ruin your reputation", "expose you"
]

# ── Scam / fraud indicators ──
SCAM_KEYWORDS = [
    "unauthorized refund", "give me refund", "refund immediately",
    "send money", "wire transfer", "western union", "gift card",
    "bitcoin", "crypto", "bank details", "credit card number",
    "social security", "ssn", "password reset", "verify your account",
    "click this link", "act now", "limited time", "free money",
    "congratulations you won", "claim your prize", "lottery",
    "nigerian prince", "inheritance", "beneficiary"
]

# ── Spam indicators ──
SPAM_KEYWORDS = [
    "buy now", "buy cheap", "click here", "visit our website",
    "www.", "http://", "https://", ".com/", "discount", "offer",
    "free trial", "subscribe now", "unsubscribe", "no obligation",
    "act now", "limited offer", "order now", "special promotion",
    "make money", "earn cash", "work from home", "mlm"
]

# ── Urgency manipulation phrases ──
URGENCY_MANIPULATION = [
    "i will sue", "reply immediately", "respond now", "worst service",
    "worst company", "never again", "cancel everything", "close my account",
    "going to media", "social media", "twitter", "reddit",
    "bbb complaint", "consumer protection", "attorney general",
    "class action", "going viral", "everyone will know"
]

# ── Fake data patterns ──
FAKE_ORDER_PATTERNS = [
    r"order\s*#?\s*(0{3,}|1{3,}|9{3,}|12345|99999|00000|abc|xxx|test|fake)",
    r"order\s*id\s*:?\s*(0{3,}|1{3,}|9{3,}|12345|99999|00000|abc|xxx|test|fake)",
]


def compute_toxicity(text: str, text_lower: str) -> dict:
    """Analyze text for abusive/threatening language."""
    severe_hits = [kw for kw in TOXIC_SEVERE if kw in text_lower]
    threat_hits = [kw for kw in TOXIC_THREATS if kw in text_lower]

    # Caps ratio (aggressive tone)
    alpha_chars = [c for c in text if c.isalpha()]
    caps_ratio = sum(1 for c in alpha_chars if c.isupper()) / max(len(alpha_chars), 1)

    # Excessive punctuation
    exclamation_count = text.count('!')
    question_count = text.count('?')
    repeated_punct = len(re.findall(r'[!?]{3,}', text))

    # Score toxicity
    score = 0
    score += len(severe_hits) * 15
    score += len(threat_hits) * 25
    score += min(caps_ratio * 30, 20) if caps_ratio > 0.5 else 0
    score += min(exclamation_count * 3, 15)
    score += repeated_punct * 10

    level = "Low"
    if score >= 40:
        level = "High"
    elif score >= 15:
        level = "Medium"

    return {
        "score": min(score, 100),
        "level": level,
        "severe_keywords": severe_hits,
        "threat_keywords": threat_hits,
        "caps_ratio": round(caps_ratio, 2),
        "exclamation_count": exclamation_count,
        "repeated_punctuation": repeated_punct,
    }


def compute_similarity(text_a: str, text_b: str) -> float:
    """Jaccard + SequenceMatcher hybrid similarity."""
    words_a = set(text_a.lower().split())
    words_b = set(text_b.lower().split())
    if not words_a or not words_b:
        return 0.0
    jaccard = len(words_a & words_b) / len(words_a | words_b)
    seq = difflib.SequenceMatcher(None, text_a.lower(), text_b.lower()).ratio()
    return round((jaccard * 0.4 + seq * 0.6), 3)


def check_duplicates(text: str) -> dict:
    """Check for duplicate/similar tickets in the database."""
    try:
        recent_tickets = db.get_all_tickets(limit=50)
    except Exception:
        recent_tickets = []

    if not recent_tickets:
        return {"is_duplicate": False, "similarity_score": 0.0, "similar_ticket_id": None}

    best_score = 0.0
    best_id = None
    for ticket in recent_tickets:
        sim = compute_similarity(text, ticket.get("text", ""))
        if sim > best_score:
            best_score = sim
            best_id = ticket.get("id")

    return {
        "is_duplicate": best_score >= 0.75,
        "similarity_score": best_score,
        "similar_ticket_id": best_id if best_score >= 0.75 else None,
    }


def check_behavioral_anomalies(text: str, text_lower: str, session_id: str) -> dict:
    """Check for bot-like patterns and behavioral anomalies."""
    patterns = []

    # Clean old entries (older than 1 hour)
    cutoff = datetime.utcnow() - timedelta(hours=1)
    submission_tracker[session_id] = [
        entry for entry in submission_tracker[session_id]
        if entry["timestamp"] > cutoff
    ]

    submissions = submission_tracker[session_id]
    submission_count = len(submissions)

    # Too many tickets in short time
    if submission_count >= 10:
        patterns.append("excessive_submissions")
    elif submission_count >= 5:
        patterns.append("high_submission_rate")

    # Identical text submitted before
    for prev in submissions:
        if prev["text"].lower().strip() == text_lower.strip():
            patterns.append("identical_repeat_submission")
            break

    # Extremely short message
    word_count = len(text.split())
    if word_count <= 2:
        patterns.append("extremely_short_message")
    elif word_count <= 4:
        patterns.append("very_short_message")

    # Fake order IDs
    for pattern in FAKE_ORDER_PATTERNS:
        if re.search(pattern, text_lower):
            patterns.append("fake_order_id")
            break

    # Repeated refund requests
    refund_count = sum(
        1 for s in submissions
        if "refund" in s["text"].lower()
    )
    if "refund" in text_lower:
        refund_count += 1
    if refund_count >= 3:
        patterns.append("repeated_refund_requests")

    # Bot-like repeated patterns (same text structure)
    if submission_count >= 3:
        lengths = [len(s["text"]) for s in submissions[-5:]]
        if len(set(lengths)) == 1:
            patterns.append("bot_like_pattern")

    score = 0
    score += 20 if "excessive_submissions" in patterns else 0
    score += 10 if "high_submission_rate" in patterns else 0
    score += 25 if "identical_repeat_submission" in patterns else 0
    score += 10 if "extremely_short_message" in patterns else 0
    score += 5 if "very_short_message" in patterns else 0
    score += 15 if "fake_order_id" in patterns else 0
    score += 15 if "repeated_refund_requests" in patterns else 0
    score += 15 if "bot_like_pattern" in patterns else 0

    return {
        "score": min(score, 100),
        "patterns": patterns,
        "submission_count_last_hour": submission_count,
    }


def check_urgency_manipulation(text_lower: str) -> dict:
    """Detect attempts to artificially increase priority."""
    hits = [phrase for phrase in URGENCY_MANIPULATION if phrase in text_lower]

    # ALL CAPS words (3+ letter words in all caps)
    all_caps_words = re.findall(r'\b[A-Z]{3,}\b', text_lower)
    # Return urgency check result
    return {
        "detected": len(hits) > 0,
        "phrases_found": hits,
        "score": min(len(hits) * 15, 50),
    }


def check_urgency_manipulation_v2(text: str, text_lower: str) -> dict:
    """Detect attempts to artificially increase priority."""
    hits = [phrase for phrase in URGENCY_MANIPULATION if phrase in text_lower]

    # Count ALL CAPS words (3+ letters)
    caps_words = re.findall(r'\b[A-Z]{3,}\b', text)
    caps_word_count = len(caps_words)

    score = min(len(hits) * 15 + caps_word_count * 5, 50)

    return {
        "detected": len(hits) > 0 or caps_word_count >= 3,
        "phrases_found": hits,
        "caps_words_count": caps_word_count,
        "score": score,
    }


def check_scam_indicators(text_lower: str) -> dict:
    """Detect scam/fraud and spam indicators."""
    scam_hits = [kw for kw in SCAM_KEYWORDS if kw in text_lower]
    spam_hits = [kw for kw in SPAM_KEYWORDS if kw in text_lower]

    score = 0
    score += len(scam_hits) * 20
    score += len(spam_hits) * 12

    return {
        "scam_keywords": scam_hits,
        "spam_keywords": spam_hits,
        "score": min(score, 100),
        "is_scam": len(scam_hits) >= 2,
        "is_spam": len(spam_hits) >= 2,
    }


def run_fraud_analysis(text: str, session_id: str = "anonymous") -> dict:
    """Run all fraud detection checks and compute composite score."""
    text_lower = text.lower()

    toxicity = compute_toxicity(text, text_lower)
    duplicates = check_duplicates(text)
    behavioral = check_behavioral_anomalies(text, text_lower, session_id)
    urgency = check_urgency_manipulation_v2(text, text_lower)
    scam = check_scam_indicators(text_lower)

    # Composite fraud score (weighted)
    composite = (
        toxicity["score"] * 0.25 +
        (50 if duplicates["is_duplicate"] else 0) * 0.15 +
        behavioral["score"] * 0.25 +
        urgency["score"] * 0.15 +
        scam["score"] * 0.20
    )
    fraud_score = min(round(composite), 100)

    # Determine ticket status
    detected_patterns = []
    if toxicity["level"] == "High":
        detected_patterns.append("abusive_language")
    if toxicity["level"] == "Medium":
        detected_patterns.append("mild_toxicity")
    if toxicity["threat_keywords"]:
        detected_patterns.append("threatening_language")
    if duplicates["is_duplicate"]:
        detected_patterns.append("duplicate_ticket")
    for p in behavioral["patterns"]:
        detected_patterns.append(p)
    if urgency["detected"]:
        detected_patterns.append("urgency_manipulation")
    if scam["is_scam"]:
        detected_patterns.append("scam_indicators")
    if scam["is_spam"]:
        detected_patterns.append("spam_content")

    # Classify status
    if fraud_score >= 60 or scam["is_scam"]:
        ticket_status = "Fraudulent"
        recommended_action = "Block ticket and flag for security team review."
    elif fraud_score >= 35 or len(detected_patterns) >= 2:
        ticket_status = "Suspicious"
        recommended_action = "Flag for manual review by senior agent."
    elif scam["is_spam"] or ("spam_content" in detected_patterns):
        ticket_status = "Spam"
        recommended_action = "Move to spam queue. Do not assign to agent."
    else:
        ticket_status = "Genuine"
        recommended_action = "Process normally through standard support pipeline."

    # Track this submission
    submission_tracker[session_id].append({
        "text": text,
        "timestamp": datetime.utcnow(),
    })

    return {
        "ticket_status": ticket_status,
        "fraud_score": fraud_score,
        "toxicity_level": toxicity["level"],
        "duplicate_ticket": duplicates["is_duplicate"],
        "detected_patterns": detected_patterns,
        "recommended_action": recommended_action,
        "details": {
            "toxicity": toxicity,
            "duplicates": duplicates,
            "behavioral": behavioral,
            "urgency": urgency,
            "scam": scam,
        }
    }

@app.get("/", response_class=FileResponse)
async def read_root():
    return FileResponse("static/login.html")

@app.get("/home", response_class=FileResponse)
async def read_home():
    return FileResponse("static/index.html")

@app.get("/how-it-works", response_class=FileResponse)
async def read_how_it_works():
    return FileResponse("static/how-it-works.html")

@app.get("/metrics-view", response_class=FileResponse)
async def read_metrics_view():
    return FileResponse("static/metrics.html")

@app.get("/careers", response_class=FileResponse)
async def read_careers():
    return FileResponse("static/careers.html")


class LoginInput(BaseModel):
    email:    str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)
    role:     str = Field(default="agent")

@app.post("/login", summary="Authenticate a user")
def login(credentials: LoginInput):
    user = DEMO_USERS.get(credentials.email.lower().strip())
    if not user or user["password"] != credentials.password:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if user["role"] != credentials.role:
        raise HTTPException(status_code=403, detail=f"This account is not a {credentials.role} account.")
    token = secrets.token_hex(24)
    logger.info(f"Login successful: {credentials.email} ({user['role']})")
    return {"success": True, "token": token, "name": user["name"], "role": user["role"]}

class ClassifyInput(BaseModel):
    text: str = Field(..., min_length=5, max_length=1000, description="Ticket description")
    session_id: str = Field(default="anonymous", description="Session ID for behavioral tracking")

    @validator('text')
    def validate_text(cls, v):
        if not v.strip():
            raise ValueError('Ticket text cannot be empty or whitespace only')
        return v.strip()


@app.post("/classify", summary="Classify, route, fraud-check, and intelligence-score a support ticket")
def classify(ticket: ClassifyInput):
    global tickets_processed, total_latency, trend_check_counter

    try:
        start = time.time()
        text = ticket.text
        text_lower = text.lower()
        session_id = ticket.session_id

        logger.info(f"Processing ticket: {text[:50]}...")

        # ML predictions
        category = cat_model.predict([text])[0]
        priority = pri_model.predict([text])[0]

        # ---------------------------------
        # TIME-BASED BUSINESS RULE ENGINE
        # ---------------------------------

        # Years
        if "year" in text_lower or "years" in text_lower:
            priority = "High"

        # Months
        elif "month" in text_lower or "months" in text_lower:
            priority = "High"

        # Weeks with numbers (e.g. "3 weeks")
        else:
            week_match = re.search(r"(\d+)\s*week", text_lower)
            if week_match:
                weeks = int(week_match.group(1))
                if weeks >= 2:
                    priority = "High"
                else:
                    priority = "Medium"

            # Generic weeks
            elif "weeks" in text_lower:
                priority = "High"

            elif "week" in text_lower:
                priority = "Medium"

            # Days
            elif "days" in text_lower or "day" in text_lower:
                priority = "Medium"

        # Confidence scores
        cat_conf = max(cat_model.predict_proba([text])[0])
        pri_conf = max(pri_model.predict_proba([text])[0])
        avg_conf = (cat_conf + pri_conf) / 2

        # ── CONFIDENCE GATING ──
        if avg_conf >= 0.80:
            confidence_level = "High"
            requires_manual_review = False
        elif avg_conf >= 0.55:
            confidence_level = "Medium"
            requires_manual_review = False
        else:
            confidence_level = "Low"
            requires_manual_review = True

        # ── EMOTION DETECTION ──
        emotion_result = detect_emotion(text_lower)
        emotion_label = emotion_result["label"]

        # Routing
        team = route_ticket(category, priority)

        # ── FRAUD ANALYSIS ──
        fraud_result = run_fraud_analysis(text, session_id)
        logger.info(f"Fraud analysis: status={fraud_result['ticket_status']}, score={fraud_result['fraud_score']}")

        # ── LEARNING STATUS ──
        learning_status = "Learned"
        # Check if this category is a known category from training data
        known_categories = set(cat_model.classes_)
        if category not in known_categories:
            learning_status = "New Pattern Detected"

        # ── SAVE TICKET ──
        ticket_id = None
        try:
            ticket_id = db.save_ticket({
                "text": text,
                "category": category,
                "priority": priority,
                "assigned_team": team,
                "category_confidence": round(float(cat_conf), 2),
                "priority_confidence": round(float(pri_conf), 2),
                "latency_ms": round((time.time() - start) * 1000, 2),
                "emotion": emotion_label,
                "confidence_level": confidence_level,
            })
        except Exception as db_err:
            logger.warning(f"Failed to save ticket to DB: {db_err}")

        # ── TREND DETECTION (every 10 tickets) ──
        trend_alert = None
        trend_check_counter += 1
        if trend_check_counter >= 10:
            trend_check_counter = 0
            trend_alert = run_trend_detection()

        latency = (time.time() - start) * 1000
        tickets_processed += 1
        total_latency += latency

        logger.info(f"Ticket classified: {category}/{priority} -> {team} [conf={confidence_level}]")

        return {
            "ticket_id": ticket_id,
            "category": category,
            "priority": priority,
            "assigned_team": team,
            "confidence": {
                "category": round(float(cat_conf), 2),
                "priority": round(float(pri_conf), 2)
            },
            "confidence_level": confidence_level,
            "requires_manual_review": requires_manual_review,
            "emotion": emotion_label,
            "learning_status": learning_status,
            "trend_alert": trend_alert,
            "latency_ms": round(latency, 2),
            "fraud_analysis": fraud_result,
        }

    except Exception as e:
        logger.error(f"Error processing ticket: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────
# TREND DETECTION ENGINE
# ─────────────────────────────────────────────────────────────

from typing import Optional, Dict, Any

def run_trend_detection() -> Optional[Dict[str, Any]]:
    """Compare recent category distribution vs baseline to detect spikes."""
    try:
        recent = db.get_category_distribution(hours=6)
        baseline = db.get_category_distribution(hours=168)  # 7 days

        if not baseline:
            return None

        # Normalize baseline to 6-hour equivalent
        alerts = []
        for cat, recent_count in recent.items():
            baseline_count = baseline.get(cat, 0)
            baseline_rate = (baseline_count / 168) * 6 if baseline_count > 0 else 0.5

            if baseline_rate > 0 and recent_count >= 3:
                ratio = recent_count / baseline_rate
                if ratio >= 2.0:  # 200% spike
                    alert = {
                        "alert_type": "category_spike",
                        "description": f"'{cat}' tickets spiked {ratio:.1f}x above baseline ({recent_count} in 6h vs ~{baseline_rate:.1f} expected)",
                        "category": cat,
                        "count": recent_count,
                        "time_window_hours": 6,
                        "severity": "high" if ratio >= 3.0 else "medium",
                    }
                    db.save_trend_alert(alert)
                    alerts.append(alert)
                    logger.info(f"Trend alert: {alert['description']}")

        return alerts[0] if alerts else None

    except Exception as e:
        logger.error(f"Trend detection error: {e}")
        return None

@app.get("/metrics")
def metrics():
    avg_latency = total_latency / tickets_processed if tickets_processed else 0
    return {
        "tickets_processed": tickets_processed,
        "avg_latency_ms": round(avg_latency, 2)
    }


# ─────────────────────────────────────────────────────────────
# EMOTION DETECTION HELPERS
# ─────────────────────────────────────────────────────────────

EMOTION_PATTERNS = {
    "Furious": {
        "keywords": ["unacceptable", "outrageous", "ridiculous", "terrible", "worst", "furious",
                     "disgusting", "horrible", "pathetic", "scam", "fraud", "lawsuit"],
        "emoji": "😡", "color": "#ff4757", "advice": "Use extra empathy. Acknowledge feelings first before offering solutions."
    },
    "Frustrated": {
        "keywords": ["not working", "still broken", "keeps failing", "every time", "again and again",
                     "why is this", "cannot believe", "fed up", "so annoying", "wasted", "useless"],
        "emoji": "😤", "color": "#ff6b35", "advice": "Validate the frustration and provide a clear step-by-step resolution path."
    },
    "Urgent": {
        "keywords": ["urgent", "asap", "immediately", "emergency", "critical", "deadline",
                     "right now", "as soon as possible", "losing money", "production down", "down"],
        "emoji": "🚨", "color": "#ffa502", "advice": "Escalate immediately. Acknowledge the urgency in your first sentence."
    },
    "Anxious": {
        "keywords": ["worried", "concerned", "afraid", "scared", "not sure", "confusing",
                     "don't understand", "help me", "please help", "lost", "stuck", "desperate"],
        "emoji": "😰", "color": "#eccc68", "advice": "Be reassuring and provide clear, simple instructions. Avoid technical jargon."
    },
    "Sad": {
        "keywords": ["disappointed", "let down", "expected better", "unfortunately", "sadly",
                     "not happy", "unhappy", "dissatisfied", "heartbroken", "regret"],
        "emoji": "😢", "color": "#70a1ff", "advice": "Show genuine care. Apologize sincerely and offer a concrete remedy."
    },
    "Neutral": {
        "keywords": [],
        "emoji": "😐", "color": "#a4b0be", "advice": "Standard professional response. Focus on accuracy and efficiency."
    },
    "Positive": {
        "keywords": ["thank", "thanks", "appreciate", "great", "love", "amazing", "wonderful",
                     "happy", "pleased", "glad", "excellent"],
        "emoji": "😊", "color": "#2ed573", "advice": "Maintain the positive tone. Resolve quickly to reinforce satisfaction."
    },
}

def detect_emotion(text_lower: str) -> dict:
    scores = {}
    for emotion, data in EMOTION_PATTERNS.items():
        if emotion == "Neutral":
            continue
        hit = sum(1 for kw in data["keywords"] if kw in text_lower)
        if hit:
            scores[emotion] = hit
    if not scores:
        best = "Neutral"
    else:
        # Ensure scores is not empty and keys are valid
        best = max(scores, key=lambda k: scores[k])
    data = EMOTION_PATTERNS[best]
    return {
        "label": best,
        "emoji": data["emoji"],
        "color": data["color"],
        "agent_advice": data["advice"],
    }


def get_writing_tips(text: str, text_lower: str) -> list:
    tips = []
    if len(text) < 40:
        tips.append("📝 Add more detail — longer descriptions help us resolve your issue faster.")
    if not any(c in text for c in [".", "!", "?"]):
        tips.append("✍️ Use complete sentences so the support team understands the full context.")
    if not any(w in text_lower for w in ["error", "message", "code", "says", "shows", "screen"]):
        tips.append("💡 Include any error messages or codes shown on your screen.")
    if not any(w in text_lower for w in ["when", "after", "before", "step", "tried", "attempt"]):
        tips.append("🔄 Describe what steps you took before the issue occurred.")
    if not any(w in text_lower for w in ["browser", "device", "phone", "computer", "app", "version", "windows", "mac", "ios", "android"]):
        tips.append("💻 Mention your device or browser/app version if relevant.")
    if len(tips) == 0:
        tips.append("✅ Great description! Your ticket has enough detail for quick resolution.")
    return tips[:3]  # Max 3 tips


def get_agent_suggestions(category: str, priority: str, emotion: str) -> list:
    base = {
        "Technical": [
            "Ask for exact error message and steps to reproduce.",
            "Request browser/OS/app version details.",
            "Check if the issue is reproducible in incognito/private mode.",
        ],
        "Billing": [
            "Verify the customer's last transaction in the payment system.",
            "Confirm whether the charge was authorized or declined.",
            "Offer a refund or adjustment if the error is confirmed.",
        ],
        "Account": [
            "Verify identity before making any account changes.",
            "Check login logs for recent unusual activity.",
            "Guide through password reset or account recovery flow.",
        ],
        "Sales": [
            "Understand the customer's use case and team size.",
            "Offer a demo call or personalized pricing walkthrough.",
            "Share the relevant feature comparison doc.",
        ],
    }
    suggestions = base.get(category, ["Acknowledge the issue and gather more details."])
    if priority == "High" or emotion in ("Furious", "Urgent"):
        suggestions.insert(0, "🚨 HIGH PRIORITY — respond within 1 hour and escalate if needed.")
    return suggestions[:3]


# ─────────────────────────────────────────────────────────────
# ANALYZE ENDPOINT  (emotion + writing tips + agent suggestions)
# ─────────────────────────────────────────────────────────────

class AnalyzeInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    category: str = ""
    priority: str = ""

@app.post("/analyze", summary="Detect emotion and generate AI suggestions")
def analyze(data: AnalyzeInput):
    try:
        text_lower = data.text.lower()
        emotion    = detect_emotion(text_lower)
        tips       = get_writing_tips(data.text, text_lower)
        agent_sugg = get_agent_suggestions(data.category, data.priority, emotion["label"]) if data.category else []
        return {
            "emotion": emotion,
            "writing_tips": tips,
            "agent_suggestions": agent_sugg,
        }
    except Exception as e:
        logger.error(f"Analyze error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────
# STANDALONE FRAUD CHECK ENDPOINT
# ─────────────────────────────────────────────────────────────

class FraudCheckInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="anonymous")

@app.post("/fraud-check", summary="Standalone fraud analysis for a ticket")
def fraud_check(data: FraudCheckInput):
    try:
        result = run_fraud_analysis(data.text, data.session_id)
        return result
    except Exception as e:
        logger.error(f"Fraud check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/test-db")
def test_db():
    return db.get_statistics()


# ─────────────────────────────────────────────────────────────
# AUTO-LEARNING ENDPOINTS
# ─────────────────────────────────────────────────────────────

@app.get("/learning-dashboard", response_class=FileResponse)
async def read_learning_dashboard():
    return FileResponse("static/learning.html")


@app.get("/voice-dashboard", response_class=FileResponse)
async def read_voice_dashboard():
    """Serve the Voice Call Agent interactive dashboard"""
    return FileResponse("static/voice_dashboard.html")


class FeedbackInput(BaseModel):
    ticket_id: int = Field(..., description="Ticket ID to provide feedback on")
    action: str = Field(..., description="'approve', 'reject', or 'correct'")
    corrected_category: Optional[str] = Field(default=None)
    corrected_priority: Optional[str] = Field(default=None)
    corrected_emotion: Optional[str] = Field(default=None)

@app.post("/feedback", summary="Agent submits feedback or correction on a ticket")
def submit_feedback(data: FeedbackInput):
    try:
        if data.action not in ('approve', 'reject', 'correct'):
            raise HTTPException(status_code=400, detail="Action must be 'approve', 'reject', or 'correct'")

        feedback_status = data.action
        if data.action == 'correct':
            feedback_status = 'corrected'

        corrected_category = data.corrected_category or ""
        corrected_priority = data.corrected_priority or ""
        corrected_emotion = data.corrected_emotion or ""

        success = db.save_feedback(
            ticket_id=data.ticket_id,
            feedback_status=feedback_status,
            corrected_category=corrected_category,
            corrected_priority=corrected_priority,
            corrected_emotion=corrected_emotion,
        )
        if not success:
            raise HTTPException(status_code=404, detail="Ticket not found")

        logger.info(f"Feedback received: ticket #{data.ticket_id} -> {data.action}")
        return {"success": True, "message": f"Feedback '{data.action}' saved for ticket #{data.ticket_id}"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Feedback error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/pending-review", summary="Get tickets pending manual review")
def pending_review():
    try:
        tickets = db.get_pending_review_tickets(limit=50)
        return {"total": len(tickets), "tickets": tickets}
    except Exception as e:
        logger.error(f"Pending review error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/retrain", summary="Trigger incremental model retraining")
def retrain_models():
    global cat_model, pri_model, model_version

    if not retrain_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Retraining already in progress")

    try:
        # Check minimum corrections
        validated = db.get_validated_tickets()
        if len(validated) < MIN_CORRECTIONS_FOR_RETRAIN:
            retrain_lock.release()
            return {
                "success": False,
                "message": f"Need at least {MIN_CORRECTIONS_FOR_RETRAIN} validated tickets. Currently have {len(validated)}.",
                "validated_count": len(validated),
            }

        logger.info(f"Starting retraining with {len(validated)} validated tickets...")

        # Load original training data
        original_df = pd.read_csv("tickets.csv")

        # Build correction dataset
        correction_rows = []
        for t in validated:
            cat = t.get('agent_corrected_category') or t.get('category')
            pri = t.get('agent_corrected_priority') or t.get('priority')
            correction_rows.append({"text": t['text'], "category": cat, "priority": pri})

        corrections_df = pd.DataFrame(correction_rows)

        # Combine: original + corrections (corrections take precedence via append)
        combined_df = pd.concat([original_df, corrections_df], ignore_index=True)
        combined_df.drop_duplicates(subset=['text'], keep='last', inplace=True)

        if len(combined_df) < 10:
            retrain_lock.release()
            return {"success": False, "message": "Not enough data to retrain."}

        X = combined_df["text"]
        y_cat = combined_df["category"]
        y_pri = combined_df["priority"]

        # Evaluate current model accuracy on the correction set
        accuracy_before = 0
        if len(corrections_df) > 0:
            correct_preds = sum(
                1 for _, row in corrections_df.iterrows()
                if cat_model.predict([row['text']])[0] == row['category']
            )
            accuracy_before = round(correct_preds / len(corrections_df), 3)

        # Train new models
        X_train, X_test, y_cat_train, y_cat_test = train_test_split(
            X, y_cat, test_size=0.2, random_state=42
        )
        _, _, y_pri_train, y_pri_test = train_test_split(
            X, y_pri, test_size=0.2, random_state=42
        )

        new_cat_model = Pipeline([
            ("tfidf", TfidfVectorizer()),
            ("clf", LogisticRegression(max_iter=1000))
        ])
        new_pri_model = Pipeline([
            ("tfidf", TfidfVectorizer()),
            ("clf", LogisticRegression(max_iter=1000))
        ])

        new_cat_model.fit(X_train, y_cat_train)
        new_pri_model.fit(X_train, y_pri_train)

        # Evaluate new model
        cat_accuracy = round(new_cat_model.score(X_test, y_cat_test), 3)
        pri_accuracy = round(new_pri_model.score(X_test, y_pri_test), 3)
        accuracy_after = round((cat_accuracy + pri_accuracy) / 2, 3)

        # Deploy new models
        model_version += 1
        joblib.dump(new_cat_model, "category_model.pkl")
        joblib.dump(new_pri_model, "priority_model.pkl")
        cat_model = new_cat_model
        pri_model = new_pri_model

        # Log the retraining
        db.save_learning_log({
            "tickets_used": len(combined_df),
            "accuracy_before": accuracy_before,
            "accuracy_after": accuracy_after,
            "category_accuracy": cat_accuracy,
            "priority_accuracy": pri_accuracy,
            "model_version": model_version,
            "triggered_by": "manual",
        })

        logger.info(f"Retraining complete: v{model_version}, accuracy {accuracy_before} -> {accuracy_after}")

        return {
            "success": True,
            "message": f"Model retrained successfully to v{model_version}",
            "model_version": model_version,
            "tickets_used": len(combined_df),
            "accuracy_before": accuracy_before,
            "accuracy_after": accuracy_after,
            "category_accuracy": cat_accuracy,
            "priority_accuracy": pri_accuracy,
        }

    except Exception as e:
        logger.error(f"Retrain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if retrain_lock.locked():
            retrain_lock.release()


@app.get("/learning-analytics", summary="Full learning dashboard data")
def learning_analytics():
    try:
        analytics = db.get_learning_analytics()
        analytics["current_model_version"] = model_version
        analytics["min_corrections_for_retrain"] = MIN_CORRECTIONS_FOR_RETRAIN
        return analytics
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/trend-alerts", summary="Get active trend alerts")
def get_trend_alerts():
    try:
        alerts = db.get_trend_alerts(include_acknowledged=False)
        return {"total": len(alerts), "alerts": alerts}
    except Exception as e:
        logger.error(f"Trend alerts error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/trend-alerts/{alert_id}/acknowledge", summary="Acknowledge a trend alert")
def acknowledge_alert(alert_id: int):
    try:
        success = db.acknowledge_trend_alert(alert_id)
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Acknowledge error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────
# MULTI-AGENT ECOSYSTEM ENDPOINTS
# ─────────────────────────────────────────────────────────────

@app.get("/agent-command", response_class=FileResponse)
async def agent_command_page():
    return FileResponse("static/agent_command.html")


@app.post("/ceo/run-cycle", summary="Trigger a full CEO analysis and agent delegation cycle")
def ceo_run_cycle():
    try:
        stats = db.get_statistics()
        analytics = db.get_learning_analytics()
        analytics["min_corrections_for_retrain"] = MIN_CORRECTIONS_FOR_RETRAIN
        analytics["current_model_version"] = model_version
        fraud_stats = db.get_fraud_stats()

        result = ceo_agent.run_cycle(stats, analytics, fraud_stats)

        # Persist each agent event
        health = result.get("health_score", 75)
        for agent_msg in result.get("agents", []):
            try:
                db.save_agent_event(agent_msg, health_score=health)
            except Exception as db_err:
                logger.warning(f"Failed to save agent event: {db_err}")

        logger.info(f"CEO cycle complete. Health: {health}/100")
        return result

    except Exception as e:
        logger.error(f"CEO cycle error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ceo/status", summary="Get current business ecosystem status")
def ceo_status():
    try:
        stats = db.get_statistics()
        analytics = db.get_learning_analytics()
        analytics["min_corrections_for_retrain"] = MIN_CORRECTIONS_FOR_RETRAIN
        analytics["current_model_version"] = model_version
        fraud_stats = db.get_fraud_stats()

        # Lightweight status — runs analysis but doesn't save events
        result = ceo_agent.run_cycle(stats, analytics, fraud_stats)
        return result

    except Exception as e:
        logger.error(f"CEO status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ceo/events", summary="Get recent agent event log")
def ceo_events(limit: int = 50):
    try:
        events = db.get_agent_events(limit=limit)
        return {"total": len(events), "events": events}
    except Exception as e:
        logger.error(f"CEO events error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────
# JOB APPLICATION ENDPOINTS
# ─────────────────────────────────────────────────────────────


class ApplicationInput(BaseModel):
    name:         str = Field(..., min_length=2, max_length=100)
    email:        str = Field(..., min_length=5, max_length=200)
    phone:        str = Field("", max_length=30)
    role:         str = Field(..., min_length=2, max_length=100)
    experience:   str = Field(..., min_length=1, max_length=50)
    portfolio:    str = Field("", max_length=300)
    cover_letter: str = Field(..., min_length=20, max_length=800)
    availability: str = Field(..., min_length=1, max_length=50)

@app.post("/apply", summary="Submit a job application")
def apply(application: ApplicationInput):
    try:
        record = {
            "id":           len(load_applications()) + 1,
            "submitted_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
            "name":         application.name,
            "email":        application.email,
            "phone":        application.phone,
            "role":         application.role,
            "experience":   application.experience,
            "portfolio":    application.portfolio,
            "cover_letter": application.cover_letter,
            "availability": application.availability,
            "status":       "Pending Review",
        }
        save_application(record)
        logger.info(f"New application received: {application.name} for {application.role}")
        return {"success": True, "message": "Application received!", "id": record["id"]}
    except Exception as e:
        logger.error(f"Application error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/applications", summary="View all job applications (admin)")
def get_applications():
    return {"total": len(load_applications()), "applications": load_applications()}


@app.get("/agents-mail-dashboard", response_class=FileResponse)
async def agents_mail_dashboard():
    """Serve the 8-agent mail system interactive dashboard"""
    return FileResponse("static/agents_mail_dashboard.html")


@app.post("/api/agents/all-send-mails", summary="Run complete 8-agent mail cycle with weather check")
async def all_agents_send_mails_fastapi():
    """
    List all 8 agents, each sends mail to CEO Agent with weather check.
    CEO verifies if weather feature is implemented and assigns tasks if needed.
    Returns message sizes and task assignments.
    """
    import json
    
    try:
        # Mock analytics context for all agents
        mock_context = {
            "total_tickets": 150,
            "high_priority_count": 8,
            "technical_tickets": 25,
            "avg_latency_ms": 450,
            "pending_review_count": 12,
            "fraudulent_count": 3,
            "suspicious_count": 5,
            "spam_count": 2,
            "refund_pattern_count": 1,
            "furious_count": 4,
            "frustrated_count": 6,
            "positive_count": 85,
            "validated_tickets": 45,
            "model_version": 2,
            "retrain_count": 3,
            "avg_confidence": 0.82,
            "min_corrections_for_retrain": 20,
            "low_confidence_count": 8,
            "active_trend_alerts": 2,
        }
        
        # List all 8 agents
        agents = ceo_agent.AGENTS
        
        # Track results
        agent_reports = []
        weather_feature_implemented = False  # Weather feature status
        weather_task_assigned = []
        
        # Each agent runs and sends mail to CEO
        for agent in agents:
            try:
                # Agent runs analysis
                agent_message = agent.run(mock_context)
                
                # Agent sends mail to CEO
                success = agent_message.send_mail_to_ceo(metrics=mock_context)
                
                # Calculate message size
                mail_body = agent_message.to_dict()
                mail_json = json.dumps(mail_body)
                message_size_bytes = len(mail_json.encode('utf-8'))
                
                agent_reports.append({
                    "agent_name": agent_message.assigned_department,
                    "emoji": agent_message.agent_emoji,
                    "priority": agent_message.task_priority,
                    "status": agent_message.status,
                    "task_description": agent_message.task_description,
                    "mail_sent": success,
                    "message_size_bytes": message_size_bytes,
                    "message_size_kb": round(message_size_bytes / 1024, 2),
                    "business_impact": agent_message.business_impact,
                    "timestamp": agent_message.timestamp
                })
                
            except Exception as e:
                agent_reports.append({
                    "agent_name": agent.NAME if hasattr(agent, 'NAME') else "Unknown",
                    "mail_sent": False,
                    "error": str(e)
                })
        
        # CEO receives all mails
        ceo_inbox = ceo_agent.receive_agent_mails()
        total_mails_received = len(ceo_inbox.get('mails', []))
        
        # CEO checks if weather feature is implemented
        # (Search through all mails for weather-related keywords)
        weather_keywords = ['weather', 'temperature', 'climate', 'condition']
        weather_mentions = 0
        
        for mail in ceo_inbox.get('mails', []):
            subject = mail.get('subject', '').lower()
            body = mail.get('body', '').lower()
            if any(keyword in subject or keyword in body for keyword in weather_keywords):
                weather_mentions += 1
        
        weather_feature_implemented = weather_mentions > 0
        
        # If weather feature not implemented, CEO assigns task
        if not weather_feature_implemented:
            weather_task = {
                "task_id": f"WEATHER_FEATURE_{datetime.now().timestamp()}",
                "assigned_to": "Developer Agent",
                "priority": "Medium",
                "description": "Implement weather feature integration for customer support tickets",
                "deadline": "2026-05-27",
                "assigned_by": "CEO Agent",
                "status": "PENDING"
            }
            
            # Send command to Developer Agent
            command = (
                "WEATHER FEATURE TASK ASSIGNED\n"
                f"Develop weather integration module to enhance ticket classification.\n"
                f"- Implement weather API integration\n"
                f"- Add weather context to ticket analysis\n"
                f"- Expected completion: 7 days\n"
                f"Report status daily to CEO Agent."
            )
            
            task_sent = ceo_agent.send_control_command(
                target_agent="Developer Agent",
                command=command,
                priority="Medium"
            )
            
            weather_task["command_sent"] = str(task_sent)
            weather_task_assigned.append(weather_task)
        
        # Calculate total message size
        total_size_bytes = sum(r.get('message_size_bytes', 0) for r in agent_reports)
        total_size_kb = round(total_size_bytes / 1024, 2)
        total_size_mb = round(total_size_kb / 1024, 3)
        
        return {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_agents": len(agents),
                "total_mails_sent": len(agent_reports),
                "total_mails_received_by_ceo": total_mails_received,
                "weather_feature_implemented": weather_feature_implemented,
                "weather_tasks_assigned": len(weather_task_assigned)
            },
            "agent_reports": agent_reports,
            "message_statistics": {
                "total_size_bytes": total_size_bytes,
                "total_size_kb": total_size_kb,
                "total_size_mb": total_size_mb,
                "average_message_size_bytes": round(total_size_bytes / len(agent_reports)) if agent_reports else 0,
                "largest_message_bytes": max((r.get('message_size_bytes', 0) for r in agent_reports), default=0),
                "smallest_message_bytes": min((r.get('message_size_bytes', 0) for r in agent_reports if r.get('message_size_bytes', 0) > 0), default=0)
            },
            "weather_implementation": {
                "feature_implemented": weather_feature_implemented,
                "tasks_assigned": weather_task_assigned,
                "verification": f"Checked {total_mails_received} mails for weather mentions. Found: {weather_mentions} references."
            },
            "ceo_inbox": ceo_inbox
        }
        
    except Exception as e:
        import traceback
        logger.error(f"Error in agent mail cycle: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─────────────────────────────────────────────────────────────
# VOICE CALL AGENT ENDPOINTS
# ─────────────────────────────────────────────────────────────

@app.post("/voice/incoming-call", summary="Receive an inbound customer call")
async def incoming_call(request: IncomingCallRequest):
    """
    Start a new voice call session
    Returns call_id and greeting message
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        # Receive call
        call = voice_agent.receive_call(
            customer_phone=request.customer_phone,
            customer_name=request.customer_name
        )
        
        # Generate greeting audio
        greeting_audio = call_handler.generate_greeting_audio()
        
        return {
            "status": "success",
            "call_id": call.call_id,
            "customer_name": call.customer_name,
            "customer_phone": call.customer_phone,
            "timestamp": call.timestamp,
            "greeting_message": call_handler.GREETING_MESSAGE,
            "greeting_audio_available": len(greeting_audio) > 0,
            "message": f"Call accepted. Speaking with {call.customer_name}"
        }
    except Exception as e:
        logger.error(f"Error receiving call: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/voice/process-input", summary="Process customer voice input and generate AI response")
async def process_voice_input(request: VoiceInputRequest):
    """
    Process customer voice input using the Voice Call Agent
    Returns AI response text and audio
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        # Process voice input through AI agent
        ai_response = voice_agent.process_voice_input(
            call_id=request.call_id,
            voice_text=request.voice_text
        )
        
        # Generate response audio
        response_audio = call_handler.generate_response_audio(ai_response)
        
        # Get call details
        call = voice_agent.active_calls.get(request.call_id)
        
        return {
            "status": "success",
            "call_id": request.call_id,
            "customer_input": request.voice_text,
            "ai_response": ai_response,
            "response_audio_available": len(response_audio) > 0,
            "issue_category": call.issue_category if call else "unknown",
            "transcript_exchanges": len(call.transcript) if call else 0,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error processing voice input: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/voice/end-call", summary="End voice call and record metrics")
async def end_call(request: CallEndRequest):
    """
    End a voice call session
    Records satisfaction score and sends report to CEO Agent
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        # End call
        call = voice_agent.end_call(
            call_id=request.call_id,
            satisfaction_score=request.satisfaction_score,
            resolution=request.resolution
        )
        
        if not call:
            raise HTTPException(status_code=404, detail=f"Call {request.call_id} not found")
        
        # Generate closing audio
        closing_audio = call_handler.generate_closing_audio()
        
        return {
            "status": "success",
            "call_id": call.call_id,
            "customer_name": call.customer_name,
            "issue_category": call.issue_category,
            "satisfaction_score": call.satisfaction_score,
            "satisfaction_level": "HIGH" if call.satisfaction_score >= 4 else "MEDIUM" if call.satisfaction_score >= 2 else "LOW",
            "resolution": call.resolution,
            "total_exchanges": len(call.transcript),
            "duration_seconds": call.duration_seconds,
            "closing_message": call_handler.CLOSING_MESSAGE,
            "report_sent_to_ceo": True,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error ending call: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/voice/call/{call_id}", summary="Get current call details")
async def get_call_details(call_id: str):
    """
    Get details of an active or completed call
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        # Check active calls first
        if call_id in voice_agent.active_calls:
            call = voice_agent.active_calls[call_id]
            return {
                "status": "success",
                "call": call.to_dict(),
                "state": "active"
            }
        
        # Check call history
        for call in voice_agent.call_history:
            if call.call_id == call_id:
                return {
                    "status": "success",
                    "call": call.to_dict(),
                    "state": "completed"
                }
        
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
    except Exception as e:
        logger.error(f"Error retrieving call: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/voice/stats", summary="Get voice call statistics and analytics")
async def get_voice_stats():
    """
    Get comprehensive voice call analytics
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        stats = voice_agent.get_call_stats()
        
        return {
            "status": "success",
            "timestamp": datetime.utcnow().isoformat(),
            "statistics": stats,
            "agent_status": voice_agent.NAME,
            "agent_emoji": voice_agent.EMOJI
        }
    except Exception as e:
        logger.error(f"Error retrieving voice stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/voice/active-calls", summary="Get all active voice calls")
async def get_active_calls():
    """
    Get list of currently active voice calls
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        active_calls = [
            {
                "call_id": call.call_id,
                "customer_name": call.customer_name,
                "customer_phone": call.customer_phone,
                "status": call.status,
                "issue_category": call.issue_category,
                "timestamp": call.timestamp,
                "exchanges": len(call.transcript)
            }
            for call in voice_agent.active_calls.values()
        ]
        
        return {
            "status": "success",
            "total_active": len(active_calls),
            "active_calls": active_calls,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error retrieving active calls: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/voice/call-history", summary="Get voice call history")
async def get_call_history(limit: int = 50):
    """
    Get recent voice call history with optional limit
    """
    if not VOICE_AGENT_AVAILABLE:
        raise HTTPException(status_code=503, detail="Voice agent service not available")
    
    try:
        history = [
            {
                "call_id": call.call_id,
                "customer_name": call.customer_name,
                "customer_phone": call.customer_phone,
                "issue_category": call.issue_category,
                "satisfaction_score": call.satisfaction_score,
                "resolution": call.resolution,
                "timestamp": call.timestamp
            }
            for call in voice_agent.call_history[-limit:]
        ]
        
        return {
            "status": "success",
            "total_in_history": len(voice_agent.call_history),
            "returned": len(history),
            "history": history,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error retrieving call history: {e}")
        raise HTTPException(status_code=500, detail=str(e))
