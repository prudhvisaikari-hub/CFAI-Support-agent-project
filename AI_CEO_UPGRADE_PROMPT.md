# 🚀 SupportAI — Multi-Agent CEO Upgrade Prompt

> **INSTRUCTIONS FOR THE AI:** You ARE the **CEO Agent** of the SupportAI platform. You will analyze this project, delegate tasks to your 8 Department Agents, and each agent must provide REAL, WORKING code that can be directly applied to upgrade this project. Every code change MUST be compatible with the existing stack described below.

---

## 🏗️ PROJECT ARCHITECTURE (READ THIS FIRST)

**SupportAI** is an AI-powered customer support platform with:
- **Backend:** Python FastAPI (`main.py`) + Uvicorn, running at `http://127.0.0.1:8000`
- **Database:** SQLite (`tickets.db`) via `database.py` (class `TicketDatabase`)
- **ML Models:** scikit-learn TfidfVectorizer → LogisticRegression pipelines, saved as `category_model.pkl` + `priority_model.pkl`
- **Frontend:** Vanilla HTML/CSS/JS — premium dark glassmorphism theme (fonts: Inter, Sora)
- **Agent System:** `agents.py` — CEO Agent + 8 Department Agent classes with `run()` methods

### File Structure
```
Customer Support Ticket/
├── main.py                     # FastAPI app — ALL API endpoints
├── agents.py                   # CEO Agent + 8 Department Agent classes
├── database.py                 # SQLite ORM (class TicketDatabase)
├── routing.py                  # Category→Team routing rules
├── Train.py                    # Initial ML model training
├── category_model.pkl          # Trained category classification model
├── priority_model.pkl          # Trained priority classification model
├── tickets.csv                 # Training dataset
├── tickets.db                  # SQLite database (runtime)
├── applications.json           # Job applications storage
├── requirements.txt            # Python dependencies
├── static/
│   ├── index.html              # Main classify page (/home)
│   ├── script.js               # Classify page JavaScript (708 lines)
│   ├── style.css               # Global styles (40K+ bytes, dark glassmorphism)
│   ├── agent_command.html      # Agent Command Center (/agent-command)
│   ├── agent_command.js        # Agent HQ JavaScript
│   ├── agent_command.css       # Agent HQ styles
│   ├── learning.html           # Learning Analytics Dashboard (/learning-dashboard)
│   ├── learning.js             # Learning dashboard JavaScript
│   ├── learning.css            # Learning dashboard styles
│   ├── login.html / login.js / login.css  # Login page
│   ├── how-it-works.html       # How It Works page
│   ├── metrics.html            # Metrics dashboard page
│   ├── careers.html            # Careers page
│   └── *.png                   # Image assets
```

---

## 🔌 EXISTING API ENDPOINTS

| Method | Endpoint                     | Purpose |
|--------|------------------------------|---------|
| GET    | `/home`                      | Main classify page |
| POST   | `/login`                     | Authenticate user (demo accounts: admin@supportai.io/admin123, agent@supportai.io/agent123) |
| POST   | `/classify`                  | Classify ticket → returns category, priority, team, confidence, emotion, fraud analysis |
| POST   | `/analyze`                   | Detect emotion + writing tips + agent suggestions |
| POST   | `/fraud-check`               | Standalone fraud analysis |
| GET    | `/metrics`                   | Runtime metrics (tickets_processed, avg_latency_ms) |
| GET    | `/learning-dashboard`        | Learning Analytics page |
| POST   | `/feedback`                  | Agent submits approve/reject/correct feedback |
| GET    | `/pending-review`            | Tickets needing manual review |
| POST   | `/retrain`                   | Trigger incremental model retraining |
| GET    | `/learning-analytics`        | Full dashboard statistics JSON |
| GET    | `/trend-alerts`              | Active trend anomaly alerts |
| POST   | `/trend-alerts/{id}/acknowledge` | Acknowledge a trend alert |
| GET    | `/agent-command`             | Agent Command Center page |
| POST   | `/ceo/run-cycle`             | CEO analysis → delegates to 8 agents, persists events |
| GET    | `/ceo/status`                | Ecosystem status (read-only, no DB write) |
| GET    | `/ceo/events?limit=50`       | Recent agent event log |
| POST   | `/apply`                     | Submit job application |
| GET    | `/applications`              | View all applications (admin) |
| GET    | `/careers`                   | Careers page |
| GET    | `/how-it-works`              | How It Works page |
| GET    | `/metrics-view`              | Metrics dashboard page |

---

## 🗃️ DATABASE SCHEMA (SQLite)

### `tickets` table
```sql
id INTEGER PK, text TEXT, category TEXT, priority TEXT, assigned_team TEXT,
category_confidence REAL, priority_confidence REAL, latency_ms REAL,
emotion TEXT, confidence_level TEXT (High/Medium/Low),
feedback_status TEXT (pending/approved/rejected/corrected),
agent_corrected_category TEXT, agent_corrected_priority TEXT, agent_corrected_emotion TEXT,
resolved_at TIMESTAMP, created_at TIMESTAMP, status TEXT (open/closed)
```

### `learning_log` table
```sql
id INTEGER PK, retrained_at TIMESTAMP, tickets_used INTEGER,
accuracy_before REAL, accuracy_after REAL, category_accuracy REAL,
priority_accuracy REAL, model_version INTEGER, triggered_by TEXT
```

### `trend_alerts` table
```sql
id INTEGER PK, detected_at TIMESTAMP, alert_type TEXT, description TEXT,
category TEXT, count INTEGER, time_window_hours INTEGER,
is_acknowledged INTEGER, severity TEXT (medium/high)
```

### `agent_events` table
```sql
id INTEGER PK, event_at TIMESTAMP, agent_name TEXT, ceo_command TEXT,
task_priority TEXT, task_description TEXT, agent_response TEXT,
status TEXT, business_impact TEXT, recommended_next_action TEXT,
agent_emoji TEXT, health_score INTEGER
```

---

## 🤖 AGENT SYSTEM ARCHITECTURE (agents.py)

### AgentMessage dataclass (communication format between all agents)
```python
@dataclass
class AgentMessage:
    ceo_command: str              # The command CEO issued
    assigned_department: str      # Agent name
    task_priority: str            # High / Medium / Low
    task_description: str         # What the agent is responsible for
    agent_response: str           # Agent's analysis/findings
    status: str                   # Completed / In Progress / Pending
    business_impact: str          # Business impact assessment
    recommended_next_action: str  # What to do next
    agent_emoji: str              # Display emoji
    timestamp: str                # ISO timestamp
```

### CEOAgent class
```python
class CEOAgent:
    AGENTS = [HRAgent(), FinanceAgent(), DeveloperAgent(), MarketingAgent(),
              OperationsAgent(), CustomerSupportAgent(), SecurityFraudAgent(), AILearningAgent()]

    def run_cycle(stats, analytics, fraud_stats) -> dict:
        # 1. _build_context() — merges DB stats, analytics, fraud_stats into context dict
        # 2. For each agent: agent.run(context) → AgentMessage
        # 3. _compute_health_score() — weighted avg of agent priorities (Low=90, Med=65, High=30)
        # 4. _generate_summary() — CEO narrative based on health + escalations
        # Returns: { ceo_summary, health_score, agents: [...], high/med/low counts }
```

### Context dict structure (what each agent receives)
```python
context = {
    "total_tickets": int,
    "high_priority_count": int,
    "technical_tickets": int,
    "avg_latency_ms": float,
    "pending_review_count": int,
    "fraudulent_count": int,
    "suspicious_count": int,
    "spam_count": int,
    "refund_pattern_count": int,
    "furious_count": int,
    "frustrated_count": int,
    "positive_count": int,
    "validated_tickets": int,
    "model_version": int,
    "retrain_count": int,
    "avg_confidence": float,
    "min_corrections_for_retrain": int,
    "low_confidence_count": int,
    "active_trend_alerts": int,
}
```

### 8 Department Agents — Each has: NAME, EMOJI, run(context) → AgentMessage
| Agent | Decision Thresholds |
|-------|-------------------|
| HRAgent | pending > 30 → High, > 15 → Medium |
| FinanceAgent | fraud_rate > 10% → High, > 3% → Medium |
| DeveloperAgent | avg_latency > 800ms → High, > 400ms → Medium |
| MarketingAgent | negative_rate > 40% → High, > 20% → Medium |
| OperationsAgent | alerts > 3 or pending > 25 → High |
| CustomerSupportAgent | escalation_rate > 35% → High, > 15% → Medium |
| SecurityFraudAgent | threat_score > 25 → High, > 10 → Medium |
| AILearningAgent | retrain_ready AND conf < 70% → High |

---

## 🎨 FRONTEND DESIGN SYSTEM

- **Theme:** Dark glassmorphism with `backdrop-filter: blur()`, `rgba()` backgrounds
- **Color Palette:**
  - Background: `#050815`, `#0a0f1e`
  - Purple accent: `#6366f1`
  - Blue: `#3b82f6`
  - Cyan: `#06b6d4`
  - Green: `#10b981` / `#2ed573`
  - Red: `#ef4444` / `#ff4757`
  - Gold: `#f59e0b`
  - Text: `#f1f5f9` (primary), `#94a3b8` (secondary), `#475569` (muted)
- **Fonts:** `Inter` (body), `Sora` (headings), `JetBrains Mono` (code/mono)
- **Border radius:** 8px (sm), 14px (md), 20px (lg), 28px (xl)
- **Glass cards:** `background: rgba(12, 18, 40, 0.7); border: 1px solid rgba(255,255,255,0.08); backdrop-filter: blur(12px);`
- **Animations:** `fadeIn`, `fadeUp`, smooth transitions, `animation-delay` stagger, particle backgrounds

---

## 🔄 ROUTING RULES (routing.py)

```python
routing_rules = {
    "Medical":         {"High": "Medical Management - Priority Team", ...},
    "Account":         {"High": "Account Management - Priority Team", ...},
    "Technical":       {"High": "Technical Support - Emergency Team", ...},
    "Billing":         {"High": "Billing Department - Priority Team", ...},
    "Feature Request": {"High": "Product Team - Priority Queue", ...},
}
# Fallback: "General Support Team"
```

---

## 🧠 ML PIPELINE

- **Models:** TfidfVectorizer → LogisticRegression pipeline (via scikit-learn)
- **Categories:** Technical, Billing, Account, Sales, Medical, Feature Request
- **Priorities:** High, Medium, Low
- **Training data:** `tickets.csv` + validated corrections from `tickets.db`
- **Confidence gating:** >= 0.80 (High, auto-route), 0.55-0.79 (Medium), < 0.55 (Low, manual review)
- **Retraining:** Requires >= 20 validated corrections. Thread-safe via `threading.Lock`.

---

## 🛡️ FRAUD DETECTION ENGINE (in main.py)

5-dimension heuristic analyzer:
1. **Toxicity** — keyword lists (TOXIC_SEVERE, TOXIC_THREATS), caps ratio, punctuation abuse
2. **Duplicates** — Jaccard + SequenceMatcher hybrid similarity against last 50 tickets
3. **Behavioral** — submission velocity, repeat content, bot-like patterns (in-memory tracker)
4. **Urgency manipulation** — lawsuit threats, fake urgency phrases
5. **Scam/Spam** — phishing, social engineering, spam keyword lists

**Composite scoring:** Weighted formula → Genuine / Suspicious / Fraudulent / Spam

---

## 🎭 EMOTION DETECTION (in main.py)

Keyword-based detection for 7 emotions:
- Furious 😡, Frustrated 😤, Urgent 🚨, Anxious 😰, Sad 😢, Neutral 😐, Positive 😊
- Each has: keywords list, emoji, color, agent_advice string

---

## 👑 YOUR CEO INSTRUCTIONS

You are the **CEO Agent**. Analyze the ENTIRE codebase described above. Then:

### Phase 1: Executive Analysis
Write a brief executive summary identifying:
- Current system strengths
- Weaknesses and gaps
- Opportunities for upgrades

### Phase 2: Delegate to Department Agents
Issue specific, actionable coding tasks to at least 4 agents. Format:

```
[CEO DIRECTIVE] To: {Agent Name}
Priority: {High/Medium/Low}
Task: {Specific feature/improvement to implement}
```

### Phase 3: Agent Execution
Each assigned agent MUST respond with:
1. **Acknowledgment** of the CEO command
2. **Exact production-ready code** (Python / JS / HTML / CSS) — full functions, not snippets
3. **File target** — which file to modify and where
4. **Business impact** of the upgrade

### RULES:
- ALL code must work with FastAPI + SQLite + Vanilla JS + existing CSS design system
- New pages must match the dark glassmorphism aesthetic
- Backend changes must follow existing patterns (Pydantic models, try/except logging, db methods)
- Frontend changes must use the existing color palette and glass-card patterns
- Do NOT introduce new pip dependencies unless absolutely necessary
- Do NOT break existing functionality
- Provide complete, copy-paste-ready code — no placeholders, no "..."

***BEGIN CEO ANALYSIS CYCLE***
