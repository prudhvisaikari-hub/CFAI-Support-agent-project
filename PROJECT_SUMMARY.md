# 🚀 SupportAI — Intelligent Ticket Routing Platform

## Project Summary

**SupportAI** is an AI-powered customer support platform that automatically classifies, prioritizes, routes, and fraud-checks incoming support tickets using Machine Learning. The system features a self-learning intelligence loop where agent feedback continuously improves prediction accuracy, plus real-time trend detection for emerging issues.

---

## 🏗️ Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                     FRONTEND (HTML/CSS/JS)                   │
│                                                              │
│  ┌──────────┐ ┌────────────┐ ┌──────────┐ ┌──────────────┐  │
│  │  Classify │ │ How It     │ │ Metrics  │ │  Learning    │  │
│  │  Page     │ │ Works      │ │ View     │ │  Dashboard   │  │
│  └──────────┘ └────────────┘ └──────────┘ └──────────────┘  │
│  ┌──────────┐ ┌────────────┐                                 │
│  │  Login   │ │  Careers   │                                 │
│  │  Page    │ │  Page      │                                 │
│  └──────────┘ └────────────┘                                 │
└──────────────────────┬───────────────────────────────────────┘
                       │ REST API
┌──────────────────────▼───────────────────────────────────────┐
│                   BACKEND (FastAPI + Uvicorn)                 │
│                                                              │
│  ┌───────────────┐  ┌────────────────┐  ┌────────────────┐  │
│  │ ML Pipeline   │  │ Fraud Engine   │  │ Learning Engine│  │
│  │ (scikit-learn) │  │ (Heuristic)    │  │ (Auto-Retrain) │  │
│  └───────────────┘  └────────────────┘  └────────────────┘  │
│  ┌───────────────┐  ┌────────────────┐  ┌────────────────┐  │
│  │ Emotion       │  │ Trend          │  │ Agent Feedback │  │
│  │ Detection     │  │ Detection      │  │ Loop           │  │
│  └───────────────┘  └────────────────┘  └────────────────┘  │
└──────────────────────┬───────────────────────────────────────┘
                       │
┌──────────────────────▼───────────────────────────────────────┐
│                   DATA LAYER                                  │
│                                                              │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ tickets.db  │  │ tickets.csv  │  │ *.pkl models     │    │
│  │ (SQLite)    │  │ (Training)   │  │ (Serialized ML)  │    │
│  └─────────────┘  └──────────────┘  └──────────────────┘    │
└──────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
Customer Support Ticket/
│
├── main.py                 # FastAPI application — all endpoints & business logic
├── database.py             # SQLite ORM — tickets, learning_log, trend_alerts
├── routing.py              # Category-to-team routing rules
├── Train.py                # Initial ML model training script
├── app.py                  # Legacy Flask API (basic /predict endpoint)
│
├── category_model.pkl      # Trained category classification model
├── priority_model.pkl      # Trained priority classification model
├── tickets.csv             # Original training dataset
├── tickets.db              # SQLite database (runtime)
├── applications.json       # Job applications storage
│
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker container configuration
├── docker-compose.yml      # Docker Compose orchestration
│
├── static/
│   ├── index.html          # Main classify page
│   ├── script.js           # Classify page JavaScript
│   ├── style.css           # Global styles (dark glassmorphism)
│   │
│   ├── learning.html       # Learning Analytics Dashboard
│   ├── learning.js         # Dashboard data fetching & rendering
│   ├── learning.css        # Dashboard-specific styles
│   │
│   ├── how-it-works.html   # How It Works explainer page
│   ├── metrics.html        # Metrics dashboard page
│   ├── careers.html        # Careers / job application page
│   │
│   ├── login.html          # Authenticated login page
│   ├── login.js            # Login page interactions
│   ├── login.css           # Login page styles
│   │
│   ├── hero_banner.png     # Hero section banner image
│   ├── ai_routing.png      # AI routing illustration
│   ├── team_photo.png      # Careers page team photo
│   └── login_illustration.png  # Login page mascot
│
├── test_api.py             # API integration tests
├── test_main.py            # Main endpoint tests
├── test_model.py           # Model validation tests
├── test_unit.py            # Unit tests
│
├── .github/                # GitHub Actions CI/CD
├── .gitignore              # Git ignore rules
├── README.md               # Project readme
└── PROJECT_SUMMARY.md      # This file
```

---

## ⚙️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend** | FastAPI + Uvicorn | REST API framework with async support |
| **ML** | scikit-learn (TfidfVectorizer + LogisticRegression) | Text classification pipeline |
| **Database** | SQLite | Ticket storage, feedback, learning logs |
| **Serialization** | joblib | Model persistence (.pkl files) |
| **Frontend** | HTML5 + Vanilla CSS + Vanilla JS | Premium dark glassmorphism UI |
| **Fonts** | Google Fonts (Inter, Sora) | Modern typography |
| **Containerization** | Docker + Docker Compose | Deployment packaging |
| **Testing** | pytest | API and unit tests |

---

## 🔌 API Endpoints

### Core Classification

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/home` | Serve main classification page |
| `POST` | `/classify` | Classify, route, fraud-check & intelligence-score a ticket |
| `POST` | `/analyze` | Detect emotion and generate AI suggestions |
| `GET` | `/metrics` | Runtime metrics (tickets processed, latency) |

### Fraud Detection

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/fraud-check` | Standalone fraud analysis for a ticket |

### Auto-Learning System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/learning-dashboard` | Serve Learning Analytics Dashboard |
| `POST` | `/feedback` | Agent submits approve/reject/correct on a ticket |
| `GET` | `/pending-review` | List tickets needing manual review |
| `POST` | `/retrain` | Trigger incremental model retraining |
| `GET` | `/learning-analytics` | Full learning dashboard statistics |
| `GET` | `/trend-alerts` | Active trend anomaly alerts |
| `POST` | `/trend-alerts/{id}/acknowledge` | Acknowledge a trend alert |

### Job Applications

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/apply` | Submit a job application |
| `GET` | `/applications` | View all applications (admin) |

### Pages

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/how-it-works` | How It Works page |
| `GET` | `/metrics-view` | Metrics dashboard page |
| `GET` | `/careers` | Careers page |
| `GET` | `/login` | Login page |

---

## 🧠 Core Features

### 1. ML Ticket Classification

- **Models**: TfidfVectorizer → LogisticRegression pipeline (scikit-learn)
- **Categories**: Technical, Billing, Account, Sales, Medical, Feature Request
- **Priority**: High, Medium, Low
- **Training data**: `tickets.csv` (initial), extended via agent corrections
- **Business rules**: Time-based priority escalation (years/months/weeks = High)

### 2. Confidence Gating

Every ticket receives a confidence level based on average model probability:

| Confidence | Threshold | Behavior |
|-----------|-----------|----------|
| **High** 🟢 | `≥ 0.80` | Auto-route to assigned team |
| **Medium** 🟡 | `0.55 – 0.79` | Route with review flag |
| **Low** 🔴 | `< 0.55` | Queue for manual agent review |

### 3. Fraud Detection Engine

Zero-dependency heuristic engine analyzing 5 dimensions:

| Dimension | What It Checks |
|-----------|---------------|
| **Toxicity** | Abusive keywords, threats, caps ratio, punctuation abuse |
| **Duplicates** | Jaccard + SequenceMatcher against historical tickets |
| **Behavioral** | Submission velocity, repeated content, bot patterns |
| **Urgency Manipulation** | Lawsuit threats, fake urgency, aggressive demands |
| **Scam/Spam** | Phishing links, social engineering keywords |

**Composite scoring** → Genuine / Suspicious / Fraudulent / Spam classification.

### 4. Emotion Detection

Keyword-based sentiment analysis detecting:
- Angry, Frustrated, Disappointed, Worried, Confused, Happy, Grateful, Neutral

### 5. Agent Feedback Loop

After every classification, agents can:
- ✅ **Approve** — confirms prediction was correct (stores as validated training data)
- ❌ **Reject** — marks prediction as wrong
- ✏️ **Correct** — provides the correct category/priority/emotion (inline form)

All feedback is persisted in `tickets.db` with status tracking:
`pending` → `approved` / `rejected` / `corrected`

### 6. Incremental Model Retraining

When ≥ 20 validated corrections accumulate:
1. Load original `tickets.csv` + all corrections from database
2. Merge datasets (corrections override originals)
3. Split 80/20 train/test
4. Train new TfidfVectorizer + LogisticRegression pipelines
5. Evaluate accuracy against holdout set
6. Deploy new models and update `.pkl` files
7. Log retraining event with before/after accuracy

**Thread-safe** via `threading.Lock` — prevents concurrent retraining.

### 7. Trend Detection

Every 10th classified ticket triggers trend analysis:
1. Compare category distribution in last **6 hours** vs **7-day baseline**
2. Normalize baseline to 6-hour equivalent rate
3. If any category spikes **≥ 200%** above baseline → create alert
4. Severity: `high` (≥ 300%) or `medium` (≥ 200%)

---

## 🎨 Frontend Pages

### Classify Page (`/home`)

The main interface featuring:
- **Glassmorphism design** — dark theme with blur effects and gradient accents
- **Ticket input form** — with real-time character counter and quick-fill example chips
- **AI Classification Result** panel:
  - Category, Priority, Assigned Team badges
  - Confidence score progress bars
  - Confidence level badge (High/Medium/Low with glow)
  - Manual review warning (pulsing red banner for low confidence)
  - Learning status chip ("🧠 Learned" / "✨ New Pattern Detected")
  - Trend alert banner (if category spike detected)
- **Agent Feedback Section** — Approve/Reject/Correct buttons with inline correction form
- **Fraud Analysis Panel** — risk gauge, toxicity bars, detected patterns, recommended action
- **Emotion Detection** — sentiment chip with emoji indicator
- **Fraud Test Chips** — quick scam/spam/abuse test scenarios

### Learning Dashboard (`/learning-dashboard`)

Full-page analytics dashboard:
- **6 KPI Cards** — Total Tickets, Validated, Avg Confidence, Retrain Count, Model Version, Active Alerts
- **Category Distribution** — animated bar chart
- **Confidence Levels** — High/Medium/Low distribution bars
- **Feedback Breakdown** — pending/approved/corrected/rejected counts
- **Retraining Control** — progress bar (validated/20), model status badge, retrain button
- **Pending Review Queue** — low-confidence tickets with inline approve/reject
- **Trend Alerts** — severity-colored alert cards with acknowledge buttons
- **Retraining History** — table with version, samples, accuracy before→after
- **Top Recurring Complaints** — ranked list with category badges

### Other Pages

- **How It Works** — step-by-step AI pipeline explainer
- **Metrics** — runtime performance dashboard
- **Careers** — job listings with application form
- **Login** — animated glassmorphism authentication page with mascot

---

## 🗃️ Database Schema

### `tickets` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER (PK) | Auto-increment ticket ID |
| `text` | TEXT | Original ticket text |
| `category` | TEXT | ML-predicted category |
| `priority` | TEXT | ML-predicted priority |
| `assigned_team` | TEXT | Routed team name |
| `category_confidence` | REAL | Category prediction confidence |
| `priority_confidence` | REAL | Priority prediction confidence |
| `latency_ms` | REAL | Processing latency in milliseconds |
| `emotion` | TEXT | Detected emotion label |
| `confidence_level` | TEXT | High / Medium / Low |
| `feedback_status` | TEXT | pending / approved / rejected / corrected |
| `agent_corrected_category` | TEXT | Agent's corrected category |
| `agent_corrected_priority` | TEXT | Agent's corrected priority |
| `agent_corrected_emotion` | TEXT | Agent's corrected emotion |
| `resolved_at` | TIMESTAMP | When feedback was submitted |
| `created_at` | TIMESTAMP | Ticket creation time |
| `status` | TEXT | open / closed |

### `learning_log` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER (PK) | Log entry ID |
| `retrained_at` | TIMESTAMP | When retraining occurred |
| `tickets_used` | INTEGER | Total training samples used |
| `accuracy_before` | REAL | Model accuracy before retrain |
| `accuracy_after` | REAL | Model accuracy after retrain |
| `category_accuracy` | REAL | New category model accuracy |
| `priority_accuracy` | REAL | New priority model accuracy |
| `model_version` | INTEGER | Incremented model version |
| `triggered_by` | TEXT | manual / automatic |

### `trend_alerts` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER (PK) | Alert ID |
| `detected_at` | TIMESTAMP | When spike was detected |
| `alert_type` | TEXT | Type of alert (e.g. category_spike) |
| `description` | TEXT | Human-readable alert description |
| `category` | TEXT | Affected category |
| `count` | INTEGER | Recent ticket count |
| `time_window_hours` | INTEGER | Analysis time window |
| `is_acknowledged` | INTEGER | 0 = active, 1 = acknowledged |
| `severity` | TEXT | medium / high |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- pip

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd "Customer Support Ticket"

# Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### Train Models (first time only)

```bash
python Train.py
```

### Run the Application

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/home` in your browser.

### Docker

```bash
docker-compose up --build
```

---

## 🔄 Learning Loop Workflow

```
User submits ticket
        │
        ▼
    /classify
        │
    ┌───┴───┐
    │ ML    │── category, priority, confidence
    │ Models│
    └───┬───┘
        │
   Confidence ≥ 0.80? ──Yes──▶ Auto-route ──▶ Agent reviews
        │ No                                       │
        ▼                                          │
   Queue for manual review                         │
        │                                          │
        ◄──────────────────────────────────────────┘
        │
   Agent action: Approve ✅ / Reject ❌ / Correct ✏️
        │
        ▼
   Save feedback to DB
        │
   Validated ≥ 20? ──Yes──▶ Retrain enabled
        │                         │
        │                    /retrain
        │                         │
        │                  Train new models
        │                         │
        │                 accuracy ≥ old?
        │                    Yes ──▶ Deploy ✅
        │                    No  ──▶ Keep old ⚠️
        │
   Every 10 tickets ──▶ Trend detection
                              │
                      Spike ≥ 200%?
                         Yes ──▶ Create alert 🔔
```

---

## 📋 Dependencies

```
pandas==2.2.0
scikit-learn==1.4.0
joblib==1.3.2
flask==3.1.2
fastapi==0.128.0
uvicorn==0.40.0
requests==2.31.0
pydantic==2.12.5
python-multipart==0.0.9
```

---

## 🧪 Testing

```bash
# Run all tests
python -m pytest

# Run specific test files
python -m pytest test_api.py
python -m pytest test_unit.py
```

---

## 📊 Key Design Decisions

1. **Heuristic fraud detection** — No external AI dependency; runs entirely locally
2. **Manual retrain trigger** — Prevents model instability from automatic retraining
3. **20-correction threshold** — Minimum validated samples before retrain is allowed
4. **Thread-safe retraining** — Lock prevents concurrent model updates
5. **Confidence gating** — Low-confidence predictions routed to humans, not auto-assigned
6. **Zero new dependencies** — Auto-learning uses existing scikit-learn + pandas
7. **SQLite persistence** — Lightweight, zero-config database for all ticket/feedback data
8. **Glassmorphism UI** — Premium dark theme with consistent design system across all pages

---

*Last updated: May 2026*