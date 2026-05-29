"""
AI Voice Call Agent - Handles inbound customer calls with speech recognition and synthesis
Integrates with the multi-agent ecosystem to provide real-time customer support
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Optional
import logging
import json
import re
from enum import Enum
from mail_system import Mail, MailDatabase, MailStatus, MailType, mail_db
from agents import AgentMessage

logger = logging.getLogger(__name__)


class CallStatus(Enum):
    INCOMING = "incoming"
    RINGING = "ringing"
    CONNECTED = "connected"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    FAILED = "failed"
    DISCONNECTED = "disconnected"


class IssueCategory(Enum):
    BILLING = "billing"
    TECHNICAL = "technical"
    ACCOUNT = "account"
    REFUND = "refund"
    GENERAL = "general"
    COMPLAINT = "complaint"
    OTHER = "other"


@dataclass
class CallRecord:
    """Represents a customer call session"""
    call_id: str
    customer_phone: str
    customer_name: str
    timestamp: str
    status: str = CallStatus.INCOMING.value
    duration_seconds: int = 0
    issue_category: str = IssueCategory.GENERAL.value
    issue_description: str = ""
    agent_response: str = ""
    resolution: str = ""
    satisfaction_score: int = 0  # 1-5 scale
    transcript: List[Dict] = field(default_factory=list)  # [{"role": "customer", "text": "..."}, ...]
    metadata: Dict = field(default_factory=dict)
    
    def to_dict(self):
        d = asdict(self)
        d["status"] = self.status
        d["issue_category"] = self.issue_category
        return d


class VoiceCallAgent:
    """
    AI Voice Call Agent - Main handler for customer calls
    Responsibilities:
    - Receive and analyze voice input
    - Route to appropriate support category
    - Generate AI-powered responses
    - Use text-to-speech for customer communication
    - Track call metrics and satisfaction
    """
    
    NAME = "Voice Call Agent"
    EMOJI = "📞"
    
    def __init__(self):
        self.active_calls: Dict[str, CallRecord] = {}
        self.call_history: List[CallRecord] = []
        self.issue_keywords = {
            IssueCategory.BILLING.value: ["invoice", "billing", "charge", "payment", "transaction", "bill"],
            IssueCategory.TECHNICAL.value: ["error", "bug", "crash", "slow", "not working", "broken", "technical", "issue"],
            IssueCategory.ACCOUNT.value: ["login", "password", "account", "access", "profile", "username"],
            IssueCategory.REFUND.value: ["refund", "money back", "return", "cancel", "reimburse", "revert"],
            IssueCategory.COMPLAINT.value: ["terrible", "awful", "horrible", "disappointing", "angry", "frustrated", "complaint"],
        }
    
    def categorize_issue(self, text: str) -> str:
        """Analyze customer text to determine issue category"""
        text_lower = text.lower()
        
        for category, keywords in self.issue_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                return category
        
        return IssueCategory.GENERAL.value
    
    def receive_call(self, customer_phone: str, customer_name: str) -> CallRecord:
        """Initialize incoming call"""
        call_id = f"CALL_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{customer_phone[-4:]}"
        
        call = CallRecord(
            call_id=call_id,
            customer_phone=customer_phone,
            customer_name=customer_name,
            timestamp=datetime.utcnow().isoformat(),
            status=CallStatus.INCOMING.value,
        )
        
        self.active_calls[call_id] = call
        logger.info(f"Incoming call: {call_id} from {customer_name} ({customer_phone})")
        
        return call
    
    def process_voice_input(self, call_id: str, voice_text: str) -> str:
        """
        Process customer voice input and generate AI response
        Steps:
        1. Transcribe voice to text
        2. Categorize the issue
        3. Generate empathetic response
        4. Route to appropriate specialist agent if needed
        """
        if call_id not in self.active_calls:
            logger.error(f"Call {call_id} not found")
            return "Call session expired. Please call back."
        
        call = self.active_calls[call_id]
        
        # Add to transcript
        call.transcript.append({
            "role": "customer",
            "text": voice_text,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Update call status if first message
        if call.status == CallStatus.INCOMING.value:
            call.status = CallStatus.CONNECTED.value
        
        # Categorize issue
        issue_category = self.categorize_issue(voice_text)
        call.issue_category = issue_category
        call.issue_description = voice_text
        
        # Generate AI response based on category
        ai_response = self._generate_response(voice_text, issue_category)
        
        # Add agent response to transcript
        call.transcript.append({
            "role": "agent",
            "text": ai_response,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        call.agent_response = ai_response
        
        logger.info(f"Call {call_id}: Category={issue_category}, Response generated")
        
        return ai_response
    
    def _generate_response(self, customer_text: str, issue_category: str) -> str:
        """Generate empathetic, helpful AI response based on issue category"""
        
        # Start with empathy
        empathy = f"Thank you for reaching out, I understand your concern about {issue_category}. "
        
        responses = {
            IssueCategory.BILLING.value: (
                empathy + 
                "Let me help you review your charges. Can you tell me the transaction date or amount? "
                "I can check your account details and explain the charges. If there's an error, "
                "I'll process a correction immediately. How can I best assist you?"
            ),
            IssueCategory.TECHNICAL.value: (
                empathy +
                "I'm sorry you're experiencing a technical issue. Let me help troubleshoot. "
                "Can you describe exactly what error you're seeing? "
                "Have you tried clearing your browser cache or restarting your device? "
                "I can guide you through basic troubleshooting steps."
            ),
            IssueCategory.ACCOUNT.value: (
                empathy +
                "I'll help you regain access to your account. For security purposes, I'll need to verify your identity. "
                "Can you confirm the email address associated with your account? "
                "Once verified, I can assist with password resets or access issues."
            ),
            IssueCategory.REFUND.value: (
                empathy +
                "I understand you want to discuss a refund. I can help you with that. "
                "Can you provide the order number or transaction ID? "
                "I'll check the order status and explain our refund policy. "
                "If you're eligible, I can process the refund right now."
            ),
            IssueCategory.COMPLAINT.value: (
                empathy +
                "I sincerely apologize that you've had this negative experience. Your feedback is important to us. "
                "I want to make this right. Can you tell me specifically what went wrong? "
                "I'm authorized to offer solutions, which may include compensation or service credits. "
                "Let's work together to resolve this."
            ),
            IssueCategory.GENERAL.value: (
                empathy +
                "I'm here to help! Could you provide more details about what you need? "
                "This will help me better assist you or connect you with the right specialist. "
                "I'm committed to resolving your issue today."
            ),
        }
        
        return responses.get(issue_category, responses[IssueCategory.GENERAL.value])
    
    def end_call(self, call_id: str, satisfaction_score: int = 0, resolution: str = "") -> Optional[CallRecord]:
        """
        End call session and record metrics
        Send report to CEO Agent
        """
        if call_id not in self.active_calls:
            logger.error(f"Call {call_id} not found")
            return None
        
        call = self.active_calls[call_id]
        call.status = CallStatus.RESOLVED.value if satisfaction_score > 0 else CallStatus.DISCONNECTED.value
        call.satisfaction_score = satisfaction_score
        call.resolution = resolution or "Call ended"
        
        # Move to history
        self.call_history.append(call)
        del self.active_calls[call_id]
        
        logger.info(f"Call {call_id} ended: Score={satisfaction_score}, Status={call.status}")
        
        # Send report to CEO
        self._send_call_report_to_ceo(call)
        
        return call
    
    def _send_call_report_to_ceo(self, call: CallRecord) -> bool:
        """Send voice call report to CEO Agent"""
        try:
            satisfaction_level = "HIGH" if call.satisfaction_score >= 4 else "MEDIUM" if call.satisfaction_score >= 2 else "LOW"
            
            mail = Mail(
                mail_id=f"CALL_{call.call_id}",
                sender=self.NAME,
                recipient="CEO Agent",
                subject=f"Voice Call Report: {call.issue_category} - {call.customer_name}",
                body=(
                    f"Customer: {call.customer_name} ({call.customer_phone})\n"
                    f"Issue Category: {call.issue_category}\n"
                    f"Call Duration: {call.duration_seconds}s\n"
                    f"Satisfaction: {call.satisfaction_score}/5\n"
                    f"Issue: {call.issue_description}\n"
                    f"Resolution: {call.resolution}\n"
                    f"Transcript: {len(call.transcript)} exchanges"
                ),
                mail_type=MailType.WORK_REPORT.value,
                status=MailStatus.PENDING.value,
                priority="High" if call.satisfaction_score <= 2 else "Medium" if call.satisfaction_score <= 3 else "Low",
                work_completed=(call.status == CallStatus.RESOLVED.value),
                metrics={
                    "call_id": call.call_id,
                    "satisfaction_score": call.satisfaction_score,
                    "issue_category": call.issue_category,
                    "resolution": call.resolution,
                    "satisfaction_level": satisfaction_level,
                },
                recommendations=f"If satisfaction low, escalate to specialist. Customer: {call.customer_name}",
                timestamp=datetime.utcnow().isoformat()
            )
            
            result = mail_db.send_mail(mail)
            logger.info(f"Call report sent to CEO: {call.call_id}")
            return result
        except Exception as e:
            logger.error(f"Error sending call report: {e}")
            return False
    
    def get_call_stats(self) -> Dict:
        """Generate voice call statistics"""
        if not self.call_history:
            return {
                "total_calls": 0,
                "avg_satisfaction": 0,
                "resolved_calls": 0,
                "active_calls": len(self.active_calls),
            }
        
        total = len(self.call_history)
        avg_satisfaction = sum(c.satisfaction_score for c in self.call_history) / total if total > 0 else 0
        resolved = sum(1 for c in self.call_history if c.status == CallStatus.RESOLVED.value)
        
        category_breakdown = {}
        for call in self.call_history:
            cat = call.issue_category
            category_breakdown[cat] = category_breakdown.get(cat, 0) + 1
        
        return {
            "total_calls": total,
            "active_calls": len(self.active_calls),
            "avg_satisfaction": round(avg_satisfaction, 2),
            "resolved_calls": resolved,
            "resolution_rate": round((resolved / total * 100), 1) if total > 0 else 0,
            "category_breakdown": category_breakdown,
            "high_satisfaction_calls": sum(1 for c in self.call_history if c.satisfaction_score >= 4),
        }
    
    def run(self, context: dict) -> AgentMessage:
        """CEO Agent integration - Generate status report"""
        stats = self.get_call_stats()
        active = stats.get("active_calls", 0)
        total = stats.get("total_calls", 0)
        avg_satisfaction = stats.get("avg_satisfaction", 0)
        resolution_rate = stats.get("resolution_rate", 0)
        
        if active > 5:
            priority = "High"
            command = "Voice Call Agent, handle increasing call volume efficiently."
            response = (f"BUSY: {active} active calls in queue. {total} calls processed today. "
                       f"Avg satisfaction: {avg_satisfaction}/5. Resolution rate: {resolution_rate}%.")
            impact = "High call volume may impact response time."
            action = "Route overflow calls to specialist agents. Maintain quality standards."
        elif active > 2:
            priority = "Medium"
            command = "Voice Call Agent, monitor call queue and satisfaction metrics."
            response = (f"ACTIVE: {active} calls in progress. {total} total calls today. "
                       f"Satisfaction: {avg_satisfaction}/5. {resolution_rate}% resolved on first call.")
            impact = "Normal operations with moderate load."
            action = "Continue monitoring. Alert if satisfaction drops below 3.5."
        else:
            priority = "Low"
            command = "Voice Call Agent, ready to assist."
            response = (f"READY: {active} active calls. {total} calls processed. "
                       f"Satisfaction: {avg_satisfaction}/5. Systems operational.")
            impact = "Voice channel ready for customer calls."
            action = "Maintain service quality. Monitor for call surges."
        
        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Handle inbound customer calls, resolve issues via voice, track satisfaction.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


# Global instance
voice_agent = VoiceCallAgent()
