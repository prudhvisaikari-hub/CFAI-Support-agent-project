"""
Inter-Agent Mail System
Agents send work reports to CEO Agent
CEO Agent validates completion and sends control commands
"""
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import List, Dict, Optional
from enum import Enum
import json
import sqlite3
import logging

logger = logging.getLogger(__name__)


class MailStatus(Enum):
    PENDING = "pending"
    RECEIVED = "received"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    REJECTED = "rejected"
    ACTION_REQUIRED = "action_required"


class MailType(Enum):
    WORK_REPORT = "work_report"
    CEO_COMMAND = "ceo_command"
    WORK_VERIFICATION = "work_verification"
    CONTROL_REQUEST = "control_request"
    STATUS_UPDATE = "status_update"


@dataclass
class Mail:
    """Represents a message between agents"""
    mail_id: str
    sender: str  # Agent name (e.g., "HR Agent", "CEO Agent")
    recipient: str  # Agent name
    subject: str
    body: str
    mail_type: str  # MailType enum value
    status: str  # MailStatus enum value
    priority: str  # High, Medium, Low
    work_completed: bool = False
    work_verified: bool = False
    verification_notes: str = ""
    metrics: Dict = field(default_factory=dict)
    recommendations: str = ""
    timestamp: str = ""
    received_timestamp: str = ""
    reviewed_timestamp: str = ""
    attachments: List[str] = field(default_factory=list)

    def to_dict(self):
        d = asdict(self)
        d["timestamp"] = d["timestamp"] or datetime.utcnow().isoformat()
        return d


class MailDatabase:
    """SQLite database to store all agent mails"""
    
    def __init__(self, db_path: str = "agent_mails.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize mail database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mails (
                mail_id TEXT PRIMARY KEY,
                sender TEXT NOT NULL,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                mail_type TEXT NOT NULL,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                work_completed INTEGER NOT NULL DEFAULT 0,
                work_verified INTEGER NOT NULL DEFAULT 0,
                verification_notes TEXT,
                metrics TEXT,
                recommendations TEXT,
                timestamp TEXT NOT NULL,
                received_timestamp TEXT,
                reviewed_timestamp TEXT,
                attachments TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mail_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mail_id TEXT NOT NULL,
                old_status TEXT NOT NULL,
                new_status TEXT NOT NULL,
                changed_by TEXT NOT NULL,
                change_reason TEXT,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (mail_id) REFERENCES mails(mail_id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS agent_inbox (
                inbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL UNIQUE,
                total_mails INTEGER DEFAULT 0,
                unread_mails INTEGER DEFAULT 0,
                high_priority_count INTEGER DEFAULT 0,
                last_mail_timestamp TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def send_mail(self, mail: Mail) -> bool:
        """Store a mail in the database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            mail.timestamp = mail.timestamp or datetime.utcnow().isoformat()
            mail.mail_id = mail.mail_id or f"MAIL_{datetime.utcnow().timestamp()}"
            
            cursor.execute('''
                INSERT INTO mails 
                (mail_id, sender, recipient, subject, body, mail_type, status, priority,
                 work_completed, work_verified, verification_notes, metrics, recommendations,
                 timestamp, received_timestamp, reviewed_timestamp, attachments)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                mail.mail_id, mail.sender, mail.recipient, mail.subject, mail.body,
                mail.mail_type, mail.status, mail.priority, int(mail.work_completed),
                int(mail.work_verified), mail.verification_notes, json.dumps(mail.metrics),
                mail.recommendations, mail.timestamp, mail.received_timestamp,
                mail.reviewed_timestamp, json.dumps(mail.attachments)
            ))
            
            # Update inbox
            cursor.execute('''
                INSERT INTO agent_inbox (agent_name, total_mails, unread_mails, high_priority_count, last_mail_timestamp)
                VALUES (?, 1, 1, ?, ?)
                ON CONFLICT(agent_name) DO UPDATE SET 
                    total_mails = total_mails + 1,
                    unread_mails = unread_mails + 1,
                    high_priority_count = high_priority_count + (CASE WHEN ? = 'High' THEN 1 ELSE 0 END),
                    last_mail_timestamp = ?
            ''', (mail.recipient, 1 if mail.priority == 'High' else 0, mail.timestamp, mail.priority, mail.timestamp))
            
            # Add to history
            cursor.execute('''
                INSERT INTO mail_history (mail_id, old_status, new_status, changed_by, change_reason, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (mail.mail_id, "new", mail.status, mail.sender, "Mail sent", datetime.utcnow().isoformat()))
            
            conn.commit()
            conn.close()
            logger.info(f"Mail {mail.mail_id} from {mail.sender} to {mail.recipient} sent successfully")
            return True
        except Exception as e:
            logger.error(f"Error sending mail: {e}")
            return False
    
    def get_inbox(self, agent_name: str) -> Dict:
        """Get all mails for an agent"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM mails WHERE recipient = ? ORDER BY timestamp DESC
            ''', (agent_name,))
            
            mails = [dict(row) for row in cursor.fetchall()]
            
            # Parse JSON fields
            for mail in mails:
                if mail['metrics']:
                    mail['metrics'] = json.loads(mail['metrics'])
                if mail['attachments']:
                    mail['attachments'] = json.loads(mail['attachments'])
                mail['work_completed'] = bool(mail['work_completed'])
                mail['work_verified'] = bool(mail['work_verified'])
            
            # Get inbox stats
            cursor.execute('''
                SELECT * FROM agent_inbox WHERE agent_name = ?
            ''', (agent_name,))
            
            inbox_stats = dict(cursor.fetchone() or {})
            inbox_stats['mails'] = mails
            
            conn.close()
            return inbox_stats
        except Exception as e:
            logger.error(f"Error retrieving inbox for {agent_name}: {e}")
            return {}
    
    def get_sent_mails(self, agent_name: str, limit: int = 50) -> List[Dict]:
        """Get all mails sent by an agent"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM mails WHERE sender = ? ORDER BY timestamp DESC LIMIT ?
            ''', (agent_name, limit))
            
            mails = [dict(row) for row in cursor.fetchall()]
            
            for mail in mails:
                if mail['metrics']:
                    mail['metrics'] = json.loads(mail['metrics'])
                if mail['attachments']:
                    mail['attachments'] = json.loads(mail['attachments'])
                mail['work_completed'] = bool(mail['work_completed'])
                mail['work_verified'] = bool(mail['work_verified'])
            
            conn.close()
            return mails
        except Exception as e:
            logger.error(f"Error retrieving sent mails for {agent_name}: {e}")
            return []
    
    def update_mail_status(self, mail_id: str, new_status: str, reviewer: str = "CEO Agent", 
                          verification_notes: str = "", work_verified: bool = False) -> bool:
        """Update mail status and mark as reviewed/verified"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get current status for history
            cursor.execute('SELECT status FROM mails WHERE mail_id = ?', (mail_id,))
            result = cursor.fetchone()
            old_status = result[0] if result else "unknown"
            
            # Update mail
            cursor.execute('''
                UPDATE mails 
                SET status = ?, reviewed_timestamp = ?, verification_notes = ?,
                    work_verified = ?
                WHERE mail_id = ?
            ''', (new_status, datetime.utcnow().isoformat(), verification_notes, 
                  int(work_verified), mail_id))
            
            # Add to history
            cursor.execute('''
                INSERT INTO mail_history (mail_id, old_status, new_status, changed_by, change_reason, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (mail_id, old_status, new_status, reviewer, "Status updated by CEO", 
                  datetime.utcnow().isoformat()))
            
            conn.commit()
            conn.close()
            logger.info(f"Mail {mail_id} status updated from {old_status} to {new_status}")
            return True
        except Exception as e:
            logger.error(f"Error updating mail status: {e}")
            return False
    
    def get_ceo_dashboard(self) -> Dict:
        """Get CEO dashboard with all important metrics"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # High priority mails
            cursor.execute('''
                SELECT * FROM mails WHERE recipient = 'CEO Agent' AND priority = 'High'
                ORDER BY timestamp DESC LIMIT 10
            ''')
            high_priority = [dict(row) for row in cursor.fetchall()]
            
            # Unverified work
            cursor.execute('''
                SELECT * FROM mails WHERE recipient = 'CEO Agent' AND work_verified = 0
                AND mail_type = 'work_report'
                ORDER BY timestamp DESC LIMIT 10
            ''')
            unverified_work = [dict(row) for row in cursor.fetchall()]
            
            # Work completion summary
            cursor.execute('''
                SELECT sender, COUNT(*) as total, 
                SUM(CASE WHEN work_completed = 1 THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN work_verified = 1 THEN 1 ELSE 0 END) as verified
                FROM mails WHERE mail_type = 'work_report'
                GROUP BY sender
            ''')
            work_summary = [dict(row) for row in cursor.fetchall()]
            
            # Status distribution
            cursor.execute('''
                SELECT status, COUNT(*) as count FROM mails 
                WHERE recipient = 'CEO Agent'
                GROUP BY status
            ''')
            status_dist = {row[0]: row[1] for row in cursor.fetchall()}
            
            conn.close()
            
            return {
                "total_high_priority": len(high_priority),
                "high_priority_mails": high_priority,
                "unverified_work_count": len(unverified_work),
                "unverified_work": unverified_work,
                "work_completion_summary": work_summary,
                "status_distribution": status_dist
            }
        except Exception as e:
            logger.error(f"Error getting CEO dashboard: {e}")
            return {}
    
    def get_mail_history(self, mail_id: str) -> List[Dict]:
        """Get change history for a mail"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM mail_history WHERE mail_id = ?
                ORDER BY timestamp ASC
            ''', (mail_id,))
            
            history = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return history
        except Exception as e:
            logger.error(f"Error retrieving mail history: {e}")
            return []
    
    def search_mails(self, query: str, agent_name: str = None) -> List[Dict]:
        """Search mails by subject or body"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if agent_name:
                cursor.execute('''
                    SELECT * FROM mails 
                    WHERE (recipient = ? OR sender = ?)
                    AND (subject LIKE ? OR body LIKE ?)
                    ORDER BY timestamp DESC
                ''', (agent_name, agent_name, f"%{query}%", f"%{query}%"))
            else:
                cursor.execute('''
                    SELECT * FROM mails 
                    WHERE subject LIKE ? OR body LIKE ?
                    ORDER BY timestamp DESC
                ''', (f"%{query}%", f"%{query}%"))
            
            mails = [dict(row) for row in cursor.fetchall()]
            
            for mail in mails:
                if mail['metrics']:
                    mail['metrics'] = json.loads(mail['metrics'])
                if mail['attachments']:
                    mail['attachments'] = json.loads(mail['attachments'])
                mail['work_completed'] = bool(mail['work_completed'])
                mail['work_verified'] = bool(mail['work_verified'])
            
            conn.close()
            return mails
        except Exception as e:
            logger.error(f"Error searching mails: {e}")
            return []


# Initialize global mail system
mail_db = MailDatabase()
