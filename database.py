import sqlite3
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class TicketDatabase:
    """Database handler for storing and retrieving tickets"""
    
    def __init__(self, db_path: str = "tickets.db"):
        """Initialize database connection"""
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Create tables if they don't exist"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create tickets table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    assigned_team TEXT NOT NULL,
                    category_confidence REAL,
                    priority_confidence REAL,
                    latency_ms REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'open'
                )
            ''')
            
            # Create index for faster queries
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_category 
                ON tickets(category)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_priority 
                ON tickets(priority)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_status 
                ON tickets(status)
            ''')

            # ── AUTO-LEARNING: extend tickets table ──
            new_columns = [
                ("agent_corrected_category", "TEXT DEFAULT NULL"),
                ("agent_corrected_priority", "TEXT DEFAULT NULL"),
                ("agent_corrected_emotion", "TEXT DEFAULT NULL"),
                ("feedback_status", "TEXT DEFAULT 'pending'"),
                ("emotion", "TEXT DEFAULT NULL"),
                ("confidence_level", "TEXT DEFAULT NULL"),
                ("resolved_at", "TIMESTAMP DEFAULT NULL"),
            ]
            existing = {row[1] for row in cursor.execute("PRAGMA table_info(tickets)").fetchall()}
            for col_name, col_def in new_columns:
                if col_name not in existing:
                    cursor.execute(f"ALTER TABLE tickets ADD COLUMN {col_name} {col_def}")

            # ── Learning log table ──
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS learning_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    retrained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    tickets_used INTEGER DEFAULT 0,
                    accuracy_before REAL DEFAULT 0,
                    accuracy_after REAL DEFAULT 0,
                    category_accuracy REAL DEFAULT 0,
                    priority_accuracy REAL DEFAULT 0,
                    model_version INTEGER DEFAULT 1,
                    triggered_by TEXT DEFAULT 'manual'
                )
            ''')

            # ── Trend alerts table ──
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trend_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    alert_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT DEFAULT NULL,
                    count INTEGER DEFAULT 0,
                    time_window_hours INTEGER DEFAULT 6,
                    is_acknowledged INTEGER DEFAULT 0,
                    severity TEXT DEFAULT 'medium'
                )
            ''')
            
            # ── Agent events table ──
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS agent_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    agent_name TEXT,
                    ceo_command TEXT,
                    task_priority TEXT,
                    task_description TEXT,
                    agent_response TEXT,
                    status TEXT,
                    business_impact TEXT,
                    recommended_next_action TEXT,
                    agent_emoji TEXT,
                    health_score INTEGER DEFAULT 0
                )
            ''')

            conn.commit()
            conn.close()
            logger.info("Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def save_ticket(self, ticket_data: Dict) -> int:
        """
        Save a classified ticket to the database
        
        Args:
            ticket_data: Dictionary containing ticket information
            
        Returns:
            The ID of the inserted ticket
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO tickets (
                    text, category, priority, assigned_team,
                    category_confidence, priority_confidence, latency_ms,
                    emotion, confidence_level, feedback_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
            ''', (
                ticket_data.get('text'),
                ticket_data.get('category'),
                ticket_data.get('priority'),
                ticket_data.get('assigned_team'),
                ticket_data.get('category_confidence'),
                ticket_data.get('priority_confidence'),
                ticket_data.get('latency_ms'),
                ticket_data.get('emotion'),
                ticket_data.get('confidence_level'),
            ))
            
            ticket_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"Ticket saved with ID: {ticket_id}")
            return ticket_id
            
        except Exception as e:
            logger.error(f"Error saving ticket: {e}")
            raise
    
    def get_ticket(self, ticket_id: int) -> Optional[Dict]:
        """Get a ticket by ID"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return dict(row)
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving ticket: {e}")
            raise
    
    def get_all_tickets(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """Get all tickets with pagination"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM tickets 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            ''', (limit, offset))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error retrieving tickets: {e}")
            raise
    
    def get_tickets_by_category(self, category: str) -> List[Dict]:
        """Get all tickets for a specific category"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM tickets 
                WHERE category = ? 
                ORDER BY created_at DESC
            ''', (category,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error retrieving tickets by category: {e}")
            raise
    
    def get_tickets_by_priority(self, priority: str) -> List[Dict]:
        """Get all tickets for a specific priority"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM tickets 
                WHERE priority = ? 
                ORDER BY created_at DESC
            ''', (priority,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error retrieving tickets by priority: {e}")
            raise
    
    def update_ticket_status(self, ticket_id: int, status: str) -> bool:
        """Update the status of a ticket"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE tickets 
                SET status = ? 
                WHERE id = ?
            ''', (status, ticket_id))
            
            conn.commit()
            affected = cursor.rowcount
            conn.close()
            
            return affected > 0
            
        except Exception as e:
            logger.error(f"Error updating ticket status: {e}")
            raise
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total tickets
            cursor.execute('SELECT COUNT(*) FROM tickets')
            total_tickets = cursor.fetchone()[0]
            
            # Tickets by category
            cursor.execute('''
                SELECT category, COUNT(*) as count 
                FROM tickets 
                GROUP BY category
            ''')
            by_category = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Tickets by priority
            cursor.execute('''
                SELECT priority, COUNT(*) as count 
                FROM tickets 
                GROUP BY priority
            ''')
            by_priority = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Tickets by status
            cursor.execute('''
                SELECT status, COUNT(*) as count 
                FROM tickets 
                GROUP BY status
            ''')
            by_status = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Average latency
            cursor.execute('SELECT AVG(latency_ms) FROM tickets')
            avg_latency = cursor.fetchone()[0] or 0
            
            conn.close()
            
            return {
                'total_tickets': total_tickets,
                'by_category': by_category,
                'by_priority': by_priority,
                'by_status': by_status,
                'avg_latency_ms': round(avg_latency, 2)
            }
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            raise

    # ─────────────────────────────────────────────────────────────
    # AUTO-LEARNING: FEEDBACK & CORRECTION METHODS
    # ─────────────────────────────────────────────────────────────

    def save_feedback(self, ticket_id: int, feedback_status: str,
                      corrected_category: str = None,
                      corrected_priority: str = None,
                      corrected_emotion: str = None) -> bool:
        """Save agent feedback/correction for a ticket."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE tickets SET
                    feedback_status = ?,
                    agent_corrected_category = ?,
                    agent_corrected_priority = ?,
                    agent_corrected_emotion = ?,
                    resolved_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (feedback_status, corrected_category, corrected_priority,
                  corrected_emotion, ticket_id))

            conn.commit()
            affected = cursor.rowcount
            conn.close()
            return affected > 0

        except Exception as e:
            logger.error(f"Error saving feedback: {e}")
            raise

    def get_validated_tickets(self) -> List[Dict]:
        """Get all tickets with approved or corrected feedback for training."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute('''
                SELECT * FROM tickets
                WHERE feedback_status IN ('approved', 'corrected')
                ORDER BY resolved_at DESC
            ''')
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching validated tickets: {e}")
            raise

    def get_pending_review_tickets(self, limit: int = 50) -> List[Dict]:
        """Get tickets needing manual review (low confidence or pending)."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute('''
                SELECT * FROM tickets
                WHERE feedback_status = 'pending'
                ORDER BY
                    CASE confidence_level
                        WHEN 'Low' THEN 1
                        WHEN 'Medium' THEN 2
                        WHEN 'High' THEN 3
                        ELSE 4
                    END,
                    created_at DESC
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Error fetching pending review tickets: {e}")
            raise

    def get_feedback_counts(self) -> Dict:
        """Get counts by feedback status."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                SELECT feedback_status, COUNT(*) FROM tickets
                GROUP BY feedback_status
            ''')
            result = {row[0]: row[1] for row in cursor.fetchall()}
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Error getting feedback counts: {e}")
            raise

    # ─────────────────────────────────────────────────────────────
    # LEARNING LOG
    # ─────────────────────────────────────────────────────────────

    def save_learning_log(self, log_data: Dict) -> int:
        """Record a retraining event."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO learning_log (
                    tickets_used, accuracy_before, accuracy_after,
                    category_accuracy, priority_accuracy, model_version, triggered_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                log_data.get('tickets_used', 0),
                log_data.get('accuracy_before', 0),
                log_data.get('accuracy_after', 0),
                log_data.get('category_accuracy', 0),
                log_data.get('priority_accuracy', 0),
                log_data.get('model_version', 1),
                log_data.get('triggered_by', 'manual'),
            ))
            log_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return log_id
        except Exception as e:
            logger.error(f"Error saving learning log: {e}")
            raise

    def get_learning_logs(self, limit: int = 20) -> List[Dict]:
        """Get recent retraining history."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM learning_log
                ORDER BY retrained_at DESC LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting learning logs: {e}")
            raise

    def get_latest_model_version(self) -> int:
        """Get the latest model version number."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT MAX(model_version) FROM learning_log')
            result = cursor.fetchone()[0]
            conn.close()
            return result or 1
        except Exception:
            return 1

    # ─────────────────────────────────────────────────────────────
    # TREND ALERTS
    # ─────────────────────────────────────────────────────────────

    def save_trend_alert(self, alert_data: Dict) -> int:
        """Save a new trend alert."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO trend_alerts (
                    alert_type, description, category, count,
                    time_window_hours, severity
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                alert_data.get('alert_type', 'category_spike'),
                alert_data.get('description', ''),
                alert_data.get('category'),
                alert_data.get('count', 0),
                alert_data.get('time_window_hours', 6),
                alert_data.get('severity', 'medium'),
            ))
            alert_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return alert_id
        except Exception as e:
            logger.error(f"Error saving trend alert: {e}")
            raise

    def get_trend_alerts(self, include_acknowledged: bool = False) -> List[Dict]:
        """Get active trend alerts."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            if include_acknowledged:
                cursor.execute('SELECT * FROM trend_alerts ORDER BY detected_at DESC LIMIT 50')
            else:
                cursor.execute('SELECT * FROM trend_alerts WHERE is_acknowledged = 0 ORDER BY detected_at DESC LIMIT 50')
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting trend alerts: {e}")
            raise

    def acknowledge_trend_alert(self, alert_id: int) -> bool:
        """Mark a trend alert as acknowledged."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('UPDATE trend_alerts SET is_acknowledged = 1 WHERE id = ?', (alert_id,))
            conn.commit()
            affected = cursor.rowcount
            conn.close()
            return affected > 0
        except Exception as e:
            logger.error(f"Error acknowledging trend alert: {e}")
            raise

    def get_category_distribution(self, hours: int = 6) -> Dict:
        """Get category ticket counts within a time window."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cutoff = (datetime.utcnow() - timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S')
            cursor.execute('''
                SELECT category, COUNT(*) as cnt
                FROM tickets WHERE created_at >= ?
                GROUP BY category
            ''', (cutoff,))
            result = {row[0]: row[1] for row in cursor.fetchall()}
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Error getting category distribution: {e}")
            raise

    def get_learning_analytics(self) -> Dict:
        """Comprehensive analytics for the learning dashboard."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Total tickets
            cursor.execute('SELECT COUNT(*) FROM tickets')
            total = cursor.fetchone()[0]

            # Feedback breakdown
            cursor.execute('''
                SELECT feedback_status, COUNT(*) FROM tickets GROUP BY feedback_status
            ''')
            feedback = {row[0]: row[1] for row in cursor.fetchall()}

            # Validated (approved + corrected)
            validated = feedback.get('approved', 0) + feedback.get('corrected', 0)

            # Category distribution
            cursor.execute('SELECT category, COUNT(*) FROM tickets GROUP BY category')
            categories = {row[0]: row[1] for row in cursor.fetchall()}

            # Priority distribution
            cursor.execute('SELECT priority, COUNT(*) FROM tickets GROUP BY priority')
            priorities = {row[0]: row[1] for row in cursor.fetchall()}

            # Confidence level distribution
            cursor.execute('SELECT confidence_level, COUNT(*) FROM tickets GROUP BY confidence_level')
            confidence_dist = {row[0]: row[1] for row in cursor.fetchall()}

            # Average confidence
            cursor.execute('SELECT AVG(category_confidence) FROM tickets')
            avg_cat_conf = cursor.fetchone()[0] or 0
            cursor.execute('SELECT AVG(priority_confidence) FROM tickets')
            avg_pri_conf = cursor.fetchone()[0] or 0

            # Retrain count
            cursor.execute('SELECT COUNT(*) FROM learning_log')
            retrain_count = cursor.fetchone()[0]

            # Latest model version
            cursor.execute('SELECT MAX(model_version) FROM learning_log')
            model_version = cursor.fetchone()[0] or 1

            # Learning logs (recent 10)
            conn.row_factory = sqlite3.Row
            cursor2 = conn.cursor()
            cursor2.execute('SELECT * FROM learning_log ORDER BY retrained_at DESC LIMIT 10')
            logs = [dict(row) for row in cursor2.fetchall()]

            # Active trend alerts count
            cursor.execute('SELECT COUNT(*) FROM trend_alerts WHERE is_acknowledged = 0')
            active_alerts = cursor.fetchone()[0]

            # Top recurring texts (simplified: group by category+first 50 chars)
            cursor.execute('''
                SELECT SUBSTR(text, 1, 80) as snippet, category, COUNT(*) as cnt
                FROM tickets GROUP BY snippet ORDER BY cnt DESC LIMIT 10
            ''')
            top_complaints = [
                {"text": row[0], "category": row[1], "count": row[2]}
                for row in cursor.fetchall()
            ]

            # Accuracy over time (from learning logs)
            accuracy_history = []
            for log in logs:
                accuracy_history.append({
                    "date": log.get("retrained_at", ""),
                    "category_accuracy": log.get("category_accuracy", 0),
                    "priority_accuracy": log.get("priority_accuracy", 0),
                    "overall": log.get("accuracy_after", 0),
                    "version": log.get("model_version", 1),
                })

            conn.close()

            return {
                "total_tickets": total,
                "validated_tickets": validated,
                "feedback_breakdown": feedback,
                "categories": categories,
                "priorities": priorities,
                "confidence_distribution": confidence_dist,
                "avg_category_confidence": round(avg_cat_conf, 3),
                "avg_priority_confidence": round(avg_pri_conf, 3),
                "retrain_count": retrain_count,
                "model_version": model_version,
                "learning_logs": logs,
                "accuracy_history": accuracy_history,
                "active_alerts": active_alerts,
                "top_complaints": top_complaints,
            }

        except Exception as e:
            logger.error(f"Error getting learning analytics: {e}")
            raise

    # ─────────────────────────────────────────────────────────────
    # AGENT EVENTS
    # ─────────────────────────────────────────────────────────────

    def save_agent_event(self, event: dict, health_score: int = 0) -> int:
        """Persist a single agent message from a CEO cycle."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO agent_events (
                    agent_name, ceo_command, task_priority, task_description,
                    agent_response, status, business_impact,
                    recommended_next_action, agent_emoji, health_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                event.get('assigned_department'),
                event.get('ceo_command'),
                event.get('task_priority'),
                event.get('task_description'),
                event.get('agent_response'),
                event.get('status'),
                event.get('business_impact'),
                event.get('recommended_next_action'),
                event.get('agent_emoji', '🤖'),
                health_score,
            ))
            eid = cursor.lastrowid
            conn.commit()
            conn.close()
            return eid
        except Exception as e:
            logger.error(f"Error saving agent event: {e}")
            raise

    def get_agent_events(self, limit: int = 50) -> List[Dict]:
        """Get recent agent events ordered newest first."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM agent_events ORDER BY event_at DESC LIMIT ?', (limit,)
            )
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Error getting agent events: {e}")
            raise

    def get_fraud_stats(self) -> dict:
        """Summarise fraud-related ticket counts for agent context."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            # We don't store ticket_status in DB; approximate from feedback + emotion columns
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE feedback_status = 'rejected'")
            fraudulent = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE confidence_level = 'Low' AND feedback_status = 'pending'")
            suspicious = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE category = 'Spam' OR LOWER(text) LIKE '%buy now%' OR LOWER(text) LIKE '%click here%'")
            spam = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE LOWER(text) LIKE '%refund%'")
            refund_patterns = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE emotion IN ('Furious')")
            furious = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE emotion IN ('Frustrated')")
            frustrated = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM tickets WHERE emotion IN ('Positive')")
            positive = cursor.fetchone()[0]
            conn.close()
            return {
                'fraudulent': fraudulent,
                'suspicious': suspicious,
                'spam': spam,
                'refund_patterns': refund_patterns,
                'furious_count': furious,
                'frustrated_count': frustrated,
                'positive_count': positive,
            }
        except Exception as e:
            logger.error(f"Error getting fraud stats: {e}")
            return {}
