"""
Multi-Agent AI Business Ecosystem
CEO Agent + 8 Department Agents
All logic is deterministic, reading live data from the SupportAI platform.
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Dict, Optional
import logging
from mail_system import Mail, MailDatabase, MailStatus, MailType, mail_db

logger = logging.getLogger(__name__)

# Import voice agent (with fallback)
try:
    from voice_agent import voice_agent as voice_agent_instance
    VOICE_AGENT_AVAILABLE = True
except ImportError:
    VOICE_AGENT_AVAILABLE = False
    voice_agent_instance = None


@dataclass
class AgentMessage:
    ceo_command: str
    assigned_department: str
    task_priority: str          # High / Medium / Low
    task_description: str
    agent_response: str
    status: str                 # Pending / In Progress / Completed
    business_impact: str
    recommended_next_action: str
    agent_emoji: str = "🤖"
    timestamp: str = ""

    def to_dict(self):
        d = asdict(self)
        d["timestamp"] = d["timestamp"] or datetime.utcnow().isoformat()
        return d
    
    def send_mail_to_ceo(self, metrics: dict = None) -> bool:
        """Send work report mail to CEO Agent"""
        try:
            mail = Mail(
                mail_id=f"{self.assigned_department}_{datetime.utcnow().timestamp()}",
                sender=self.assigned_department,
                recipient="CEO Agent",
                subject=f"Work Report: {self.task_description[:50]}",
                body=f"{self.ceo_command}\n\nResponse: {self.agent_response}\n\nBusiness Impact: {self.business_impact}",
                mail_type=MailType.WORK_REPORT.value,
                status=MailStatus.PENDING.value,
                priority=self.task_priority,
                work_completed=(self.status == "Completed"),
                metrics=metrics or {"priority": self.task_priority, "status": self.status},
                recommendations=self.recommended_next_action,
                timestamp=datetime.utcnow().isoformat()
            )
            return mail_db.send_mail(mail)
        except Exception as e:
            logger.error(f"Error sending mail from {self.assigned_department}: {e}")
            return False


# ─────────────────────────────────────────────────────────────
# DEPARTMENT AGENTS
# ─────────────────────────────────────────────────────────────

class HRAgent:
    NAME = "HR Agent"
    EMOJI = "👨‍💼"

    def run(self, context: dict) -> AgentMessage:
        pending = context.get("pending_review_count", 0)
        avg_latency = context.get("avg_latency_ms", 0)
        total = context.get("total_tickets", 0)

        if pending > 30:
            priority = "High"
            command = "HR Agent, reduce support team workload immediately."
            response = (f"ALERT: {pending} tickets in manual review queue — team is overloaded. "
                        "Recommend activating overflow routing and redistributing workload.")
            impact = "Agent burnout risk HIGH. SLA breach imminent if unresolved."
            action = "Activate backup agent pool; redistribute pending tickets across available agents."
        elif pending > 15:
            priority = "Medium"
            command = "HR Agent, monitor workload and flag if queue grows further."
            response = (f"WARNING: {pending} tickets pending review. Workload is elevated but manageable. "
                        "Monitoring productivity metrics.")
            impact = "Moderate risk of response time degradation."
            action = "Schedule check-in with support team lead; consider staggered shifts."
        else:
            priority = "Low"
            command = "HR Agent, confirm team productivity status."
            response = (f"Team status NORMAL. {pending} tickets pending, avg latency {avg_latency:.0f}ms. "
                        f"Total tickets processed: {total}. No burnout indicators detected.")
            impact = "Operations running efficiently."
            action = "Continue regular monitoring. No immediate action required."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Monitor employee workload, detect burnout risk, track productivity.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class FinanceAgent:
    NAME = "Finance Agent"
    EMOJI = "💰"

    def run(self, context: dict) -> AgentMessage:
        fraud_tickets = context.get("fraudulent_count", 0)
        suspicious = context.get("suspicious_count", 0)
        total = context.get("total_tickets", 1)
        refund_patterns = context.get("refund_pattern_count", 0)

        fraud_rate = round((fraud_tickets / total) * 100, 1)

        if fraud_rate > 10 or refund_patterns > 5:
            priority = "High"
            command = "Finance Agent, investigate refund abuse and fraudulent activity immediately."
            response = (f"CRITICAL: Fraud rate at {fraud_rate}% ({fraud_tickets} fraudulent tickets). "
                        f"{refund_patterns} repeated refund patterns detected. Potential revenue leakage.")
            impact = f"Estimated revenue risk from fraud: HIGH. {suspicious} additional suspicious tickets flagged."
            action = "Freeze flagged accounts, escalate to security team, review refund policy thresholds."
        elif fraud_rate > 3 or suspicious > 10:
            priority = "Medium"
            command = "Finance Agent, monitor payment integrity and flag suspicious refund patterns."
            response = (f"WARNING: {fraud_tickets} fraudulent tickets ({fraud_rate}% rate). "
                        f"{suspicious} suspicious cases under review.")
            impact = "Moderate financial risk. Refund abuse patterns emerging."
            action = "Enhanced monitoring on accounts with multiple refund requests. Review fraud scoring thresholds."
        else:
            priority = "Low"
            command = "Finance Agent, confirm revenue integrity status."
            response = (f"Revenue integrity STABLE. Fraud rate: {fraud_rate}% — within acceptable range. "
                        f"No significant refund abuse detected.")
            impact = "Financial operations are healthy."
            action = "Maintain current fraud detection thresholds. Weekly review recommended."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Handle payments and refunds, detect financial fraud, monitor revenue patterns.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class DeveloperAgent:
    NAME = "Developer Agent"
    EMOJI = "🛠️"

    def run(self, context: dict) -> AgentMessage:
        avg_latency = context.get("avg_latency_ms", 0)
        total = context.get("total_tickets", 0)
        tech_tickets = context.get("technical_tickets", 0)
        model_version = context.get("model_version", 1)

        if avg_latency > 800:
            priority = "High"
            command = "Developer Agent, fix recurring performance issue — latency is critically high."
            response = (f"CRITICAL: System avg latency at {avg_latency:.0f}ms — far exceeding 500ms SLA. "
                        "Investigating bottlenecks in ML pipeline and DB query performance.")
            impact = "User experience severely degraded. Risk of ticket submission failures."
            action = "Profile ML inference pipeline; optimize DB indexes; consider model caching layer."
        elif avg_latency > 400:
            priority = "Medium"
            command = "Developer Agent, investigate elevated latency and optimize system performance."
            response = (f"WARNING: Avg latency {avg_latency:.0f}ms is above target (< 400ms). "
                        f"{tech_tickets} technical support tickets received. System v{model_version} in production.")
            impact = "Moderate performance degradation. User satisfaction at risk."
            action = "Review recent deployments; analyze slow DB queries; consider async processing."
        else:
            priority = "Low"
            command = "Developer Agent, confirm system health status."
            response = (f"System HEALTHY. Avg latency: {avg_latency:.0f}ms — within SLA targets. "
                        f"Model v{model_version} performing nominally. {tech_tickets} technical tickets processed.")
            impact = "All systems operational."
            action = "Continue monitoring. Schedule routine infrastructure review."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Resolve technical issues, monitor recurring bugs, optimize system performance.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class MarketingAgent:
    NAME = "Marketing Agent"
    EMOJI = "📈"

    def run(self, context: dict) -> AgentMessage:
        total = context.get("total_tickets", 1)
        furious = context.get("furious_count", 0)
        frustrated = context.get("frustrated_count", 0)
        positive = context.get("positive_count", 0)

        negative_rate = round(((furious + frustrated) / total) * 100, 1)
        positive_rate = round((positive / total) * 100, 1)

        if negative_rate > 40:
            priority = "High"
            command = "Marketing Agent, launch customer retention campaign immediately — churn risk is critical."
            response = (f"ALERT: {negative_rate}% of customers expressing frustration/anger. "
                        f"Churn risk is HIGH. Launching emergency retention campaign targeting dissatisfied users.")
            impact = "Customer lifetime value at risk. Potential for negative social media exposure."
            action = "Deploy personalized apology outreach, issue service credits, launch 'We're improving' campaign."
        elif negative_rate > 20:
            priority = "Medium"
            command = "Marketing Agent, analyze customer churn signals and prepare retention strategy."
            response = (f"WARNING: {negative_rate}% negative sentiment detected. "
                        f"Only {positive_rate}% positive interactions. Churn signals emerging.")
            impact = "Customer satisfaction declining. Retention efforts needed to prevent attrition."
            action = "Segment unhappy customers; prepare targeted re-engagement email campaign; review NPS."
        else:
            priority = "Low"
            command = "Marketing Agent, confirm customer engagement health."
            response = (f"Customer sentiment POSITIVE. Only {negative_rate}% negative interactions. "
                        f"{positive_rate}% customers expressing satisfaction. Engagement metrics healthy.")
            impact = "Strong customer retention outlook."
            action = "Leverage positive sentiment for testimonials and case studies. Plan upsell campaign."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Analyze customer behavior, predict churn, generate marketing campaigns.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class OperationsAgent:
    NAME = "Operations Agent"
    EMOJI = "⚙️"

    def run(self, context: dict) -> AgentMessage:
        pending = context.get("pending_review_count", 0)
        active_alerts = context.get("active_trend_alerts", 0)
        avg_latency = context.get("avg_latency_ms", 0)
        total = context.get("total_tickets", 0)

        if active_alerts > 3 or pending > 25:
            priority = "High"
            command = "Operations Agent, improve ticket response time and address workflow bottlenecks."
            response = (f"CRITICAL OPERATIONS ALERT: {active_alerts} active trend alerts, "
                        f"{pending} tickets in backlog. Workflow is severely congested.")
            impact = "SLA violations likely. Customer satisfaction and revenue at immediate risk."
            action = "Escalate all High-priority tickets; activate overflow protocols; brief CEO on status."
        elif active_alerts > 1 or pending > 10:
            priority = "Medium"
            command = "Operations Agent, monitor SLA performance and optimize ticket workflow."
            response = (f"WARNING: {active_alerts} active trend alerts detected. "
                        f"{pending} pending tickets. Operational efficiency at {round(100 - (pending/max(total,1))*100, 1)}%.")
            impact = "Workflow efficiency degrading. Risk of SLA breaches if not addressed."
            action = "Prioritize High-severity trend alerts; review routing rules; adjust agent assignments."
        else:
            priority = "Low"
            command = "Operations Agent, confirm workflow efficiency metrics."
            response = (f"Operations OPTIMAL. {active_alerts} active alerts, {pending} pending tickets. "
                        f"Avg processing latency: {avg_latency:.0f}ms. SLA targets being met.")
            impact = "All operational KPIs within targets."
            action = "Schedule weekly ops review. Document current workflow for future reference."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Optimize workflows, monitor ticket handling speed, track SLA performance.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class CustomerSupportAgent:
    NAME = "Customer Support Agent"
    EMOJI = "🎧"

    def run(self, context: dict) -> AgentMessage:
        total = context.get("total_tickets", 1)
        high_priority = context.get("high_priority_count", 0)
        furious = context.get("furious_count", 0)
        low_conf = context.get("low_confidence_count", 0)

        escalation_rate = round(((high_priority + furious) / total) * 100, 1)

        if escalation_rate > 35 or furious > 10:
            priority = "High"
            command = "Customer Support Agent, escalate critical complaints and deploy empathetic response protocol."
            response = (f"ESCALATION REQUIRED: {furious} furious customers detected. "
                        f"{high_priority} High-priority tickets unresolved. Escalation rate: {escalation_rate}%. "
                        "Deploying priority empathy protocol across all affected tickets.")
            impact = "High risk of customer churn and negative reviews. Immediate human escalation needed."
            action = "Assign senior agents to all Furious/High tickets; send personal apology within 1 hour."
        elif escalation_rate > 15:
            priority = "Medium"
            command = "Customer Support Agent, handle elevated priority queue and monitor emotional escalations."
            response = (f"Elevated support demand. {high_priority} High-priority tickets, "
                        f"{low_conf} tickets requiring manual review. Escalation rate: {escalation_rate}%.")
            impact = "Customer satisfaction at risk. Additional agent capacity may be needed."
            action = "Triage ticket queue; prioritize Furious/Urgent emotion tickets; update SLA timers."
        else:
            priority = "Low"
            command = "Customer Support Agent, confirm ticket handling performance."
            response = (f"Support operations NOMINAL. Escalation rate: {escalation_rate}%. "
                        f"{high_priority} High-priority tickets being processed. Team performing well.")
            impact = "Customer satisfaction levels healthy."
            action = "Maintain quality standards. Use quiet period for agent training and knowledge base updates."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Handle tickets, detect emotions, assign priorities, generate empathetic responses.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class SecurityFraudAgent:
    NAME = "Security & Fraud Agent"
    EMOJI = "🕵️"

    def run(self, context: dict) -> AgentMessage:
        fraudulent = context.get("fraudulent_count", 0)
        suspicious = context.get("suspicious_count", 0)
        spam = context.get("spam_count", 0)
        total = context.get("total_tickets", 1)

        threat_score = round(((fraudulent * 3 + suspicious * 1.5 + spam) / max(total, 1)) * 100, 1)
        threat_score = min(threat_score, 100)

        if threat_score > 25 or fraudulent > 5:
            priority = "High"
            command = "Security & Fraud Agent, activate threat response — suspicious activity detected."
            response = (f"SECURITY ALERT: Threat score {threat_score}/100. "
                        f"{fraudulent} fraudulent tickets blocked, {suspicious} under investigation, "
                        f"{spam} spam tickets filtered. Active threat detected.")
            impact = "Business systems under active fraud attack. Revenue and data integrity at risk."
            action = "Block flagged sessions; notify finance team; review fraud scoring thresholds; log IPs."
        elif threat_score > 10 or suspicious > 5:
            priority = "Medium"
            command = "Security & Fraud Agent, investigate suspicious patterns and strengthen fraud filters."
            response = (f"WARNING: Threat score {threat_score}/100. "
                        f"{suspicious} suspicious tickets flagged for review. {spam} spam detected.")
            impact = "Elevated fraud risk. Monitoring required to prevent escalation."
            action = "Flag accounts for enhanced verification; review behavioral anomaly patterns."
        else:
            priority = "Low"
            command = "Security & Fraud Agent, confirm system security status."
            response = (f"Security status CLEAR. Threat score: {threat_score}/100. "
                        f"{fraudulent} fraudulent tickets blocked (system working as intended). No active threats.")
            impact = "Security posture is strong."
            action = "Continue monitoring. Update fraud keyword lists monthly."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Detect spam, prevent fake complaints, monitor suspicious behavior, protect systems.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


class AILearningAgent:
    NAME = "AI Learning Agent"
    EMOJI = "🧠"

    def run(self, context: dict) -> AgentMessage:
        validated = context.get("validated_tickets", 0)
        model_version = context.get("model_version", 1)
        retrain_count = context.get("retrain_count", 0)
        avg_confidence = context.get("avg_confidence", 0)
        min_for_retrain = context.get("min_corrections_for_retrain", 20)
        low_conf_count = context.get("low_confidence_count", 0)

        retrain_ready = validated >= min_for_retrain
        conf_pct = round(avg_confidence * 100, 1)

        if retrain_ready and conf_pct < 70:
            priority = "High"
            command = "AI Learning Agent, trigger model retraining — sufficient data and low confidence detected."
            response = (f"RETRAIN RECOMMENDED: {validated} validated tickets available (threshold: {min_for_retrain}). "
                        f"Model v{model_version} avg confidence only {conf_pct}%. "
                        f"Retraining will significantly improve accuracy.")
            impact = "Current model underperforming. Retraining expected to improve routing accuracy by 10-15%."
            action = f"Trigger /retrain endpoint. {validated} validated corrections ready. Est. new accuracy: 80%+."
        elif retrain_ready:
            priority = "Medium"
            command = "AI Learning Agent, prepare model retraining — validated data threshold reached."
            response = (f"RETRAIN AVAILABLE: {validated}/{min_for_retrain} validated corrections accumulated. "
                        f"Model v{model_version} confidence at {conf_pct}%. Retraining will improve precision.")
            impact = "Model can be improved with available training data."
            action = "Schedule retraining during low-traffic window. Back up current .pkl models first."
        else:
            remaining = min_for_retrain - validated
            priority = "Low"
            command = "AI Learning Agent, continue collecting validated feedback for model improvement."
            response = (f"Learning ACTIVE. Model v{model_version} — {validated}/{min_for_retrain} corrections collected. "
                        f"Need {remaining} more validations before retraining. Confidence: {conf_pct}%. "
                        f"Total retrain cycles: {retrain_count}. {low_conf_count} low-confidence tickets monitoring.")
            impact = "AI system continuously improving. Prediction quality stable."
            action = f"Encourage agents to review {low_conf_count} pending low-confidence tickets to accelerate learning."

        return AgentMessage(
            ceo_command=command,
            assigned_department=self.NAME,
            task_priority=priority,
            task_description="Retrain ML models, learn from resolved tickets, detect emerging trends.",
            agent_response=response,
            status="Completed",
            business_impact=impact,
            recommended_next_action=action,
            agent_emoji=self.EMOJI,
            timestamp=datetime.utcnow().isoformat(),
        )


# ─────────────────────────────────────────────────────────────
# CEO AGENT
# ─────────────────────────────────────────────────────────────

class CEOAgent:
    NAME = "CEO Agent"
    EMOJI = "👑"

    AGENTS = [
        HRAgent(),
        FinanceAgent(),
        DeveloperAgent(),
        MarketingAgent(),
        OperationsAgent(),
        CustomerSupportAgent(),
        SecurityFraudAgent(),
        AILearningAgent(),
    ]
    
    # Add Voice Call Agent if available
    if VOICE_AGENT_AVAILABLE and voice_agent_instance:
        AGENTS.append(voice_agent_instance)

    def _build_context(self, stats: dict, analytics: dict, fraud_stats: dict) -> dict:
        """Merge all data sources into a single context dict for agents."""
        categories = analytics.get("categories", {})
        feedback = analytics.get("feedback_breakdown", {})
        conf_dist = analytics.get("confidence_distribution", {})

        # Derive emotion counts from ticket categories as proxy
        # (real emotion stats not stored separately — approximate from feedback)
        total = analytics.get("total_tickets", 1)

        return {
            # Volume
            "total_tickets": total,
            "high_priority_count": stats.get("by_priority", {}).get("High", 0),
            "technical_tickets": categories.get("Technical", 0),
            # Latency
            "avg_latency_ms": stats.get("avg_latency_ms", 0),
            # Review queue
            "pending_review_count": feedback.get("pending", 0),
            # Fraud
            "fraudulent_count": fraud_stats.get("fraudulent", 0),
            "suspicious_count": fraud_stats.get("suspicious", 0),
            "spam_count": fraud_stats.get("spam", 0),
            "refund_pattern_count": fraud_stats.get("refund_patterns", 0),
            # Emotions (approximated)
            "furious_count": fraud_stats.get("furious_count", 0),
            "frustrated_count": fraud_stats.get("frustrated_count", 0),
            "positive_count": fraud_stats.get("positive_count", 0),
            # Learning
            "validated_tickets": analytics.get("validated_tickets", 0),
            "model_version": analytics.get("current_model_version", analytics.get("model_version", 1)),
            "retrain_count": analytics.get("retrain_count", 0),
            "avg_confidence": (
                analytics.get("avg_category_confidence", 0) +
                analytics.get("avg_priority_confidence", 0)
            ) / 2,
            "min_corrections_for_retrain": analytics.get("min_corrections_for_retrain", 20),
            "low_confidence_count": conf_dist.get("Low", 0),
            # Alerts
            "active_trend_alerts": analytics.get("active_alerts", 0),
        }

    def _compute_health_score(self, messages: List[AgentMessage]) -> int:
        """Compute overall business health 0-100 from agent priorities."""
        priority_scores = {"Low": 90, "Medium": 65, "High": 30}
        scores = [priority_scores.get(m.task_priority, 70) for m in messages]
        return round(sum(scores) / len(scores)) if scores else 75

    def _generate_summary(self, messages: List[AgentMessage], health: int) -> str:
        high_agents = [m.assigned_department for m in messages if m.task_priority == "High"]
        med_agents = [m.assigned_department for m in messages if m.task_priority == "Medium"]

        if health >= 80:
            mood = "All systems are operating within optimal parameters."
        elif health >= 60:
            mood = f"Operations are stable with {len(med_agents)} department(s) requiring attention."
        else:
            mood = f"URGENT: {len(high_agents)} critical department(s) require immediate intervention."

        if high_agents:
            return (f"Business Health Score: {health}/100. {mood} "
                    f"Critical escalations: {', '.join(high_agents)}. "
                    f"Deploying resources to resolve High-priority issues immediately.")
        elif med_agents:
            return (f"Business Health Score: {health}/100. {mood} "
                    f"Monitoring: {', '.join(med_agents)}.")
        else:
            return (f"Business Health Score: {health}/100. {mood} "
                    "All 8 department agents reporting green status.")

    def receive_agent_mails(self) -> Dict:
        """CEO receives all pending mails from agents"""
        try:
            inbox = mail_db.get_inbox("CEO Agent")
            logger.info(f"CEO Agent received {len(inbox.get('mails', []))} mails")
            return inbox
        except Exception as e:
            logger.error(f"Error receiving mails: {e}")
            return {}
    
    def verify_work_completion(self, mail_id: str, verification_notes: str = "", 
                               work_verified: bool = True) -> bool:
        """CEO verifies if agent's work is actually completed"""
        try:
            result = mail_db.update_mail_status(
                mail_id=mail_id,
                new_status=MailStatus.APPROVED.value if work_verified else MailStatus.ACTION_REQUIRED.value,
                reviewer="CEO Agent",
                verification_notes=verification_notes,
                work_verified=work_verified
            )
            logger.info(f"CEO verified mail {mail_id}: {verification_notes}")
            return result
        except Exception as e:
            logger.error(f"Error verifying work: {e}")
            return False
    
    def send_control_command(self, target_agent: str, command: str, priority: str = "High") -> bool:
        """CEO sends control commands to agents to improve business"""
        try:
            ceo_command_mail = Mail(
                mail_id=f"CEO_CMD_{datetime.utcnow().timestamp()}",
                sender="CEO Agent",
                recipient=target_agent,
                subject=f"Executive Control Command - Priority {priority}",
                body=command,
                mail_type=MailType.CEO_COMMAND.value,
                status=MailStatus.PENDING.value,
                priority=priority,
                recommendations="Execute immediately and report status in next cycle",
                timestamp=datetime.utcnow().isoformat()
            )
            result = mail_db.send_mail(ceo_command_mail)
            logger.info(f"CEO sent control command to {target_agent}: {command[:50]}...")
            return result
        except Exception as e:
            logger.error(f"Error sending control command: {e}")
            return False
    
    def gather_business_intelligence(self) -> Dict:
        """CEO gathers intelligence and provides actionable insights"""
        try:
            dashboard = mail_db.get_ceo_dashboard()
            
            intelligence = {
                "timestamp": datetime.utcnow().isoformat(),
                "dashboard_metrics": dashboard,
                "action_items": [],
                "business_opportunities": [],
                "risk_alerts": []
            }
            
            # Analyze high priority items
            for mail in dashboard.get("high_priority_mails", []):
                intelligence["risk_alerts"].append({
                    "agent": mail.get("sender", "Unknown"),
                    "issue": mail.get("subject", ""),
                    "urgency": "CRITICAL",
                    "recommendation": mail.get("recommendations", "")
                })
            
            # Analyze unverified work
            unverified_count = dashboard.get("unverified_work_count", 0)
            if unverified_count > 0:
                intelligence["action_items"].append({
                    "type": "VERIFY_WORK",
                    "count": unverified_count,
                    "action": "Review and approve/reject pending work from agents"
                })
            
            # Analyze work completion trends
            for summary in dashboard.get("work_completion_summary", []):
                completion_rate = round((summary.get("completed", 0) / summary.get("total", 1)) * 100, 1)
                if completion_rate < 70:
                    intelligence["risk_alerts"].append({
                        "agent": summary.get("sender", "Unknown"),
                        "issue": f"Low work completion rate: {completion_rate}%",
                        "urgency": "HIGH",
                        "recommendation": "Investigate delays and provide resources"
                    })
            
            logger.info(f"CEO gathered intelligence: {len(intelligence['risk_alerts'])} alerts")
            return intelligence
        except Exception as e:
            logger.error(f"Error gathering business intelligence: {e}")
            return {}
    
    def review_and_approve_work(self) -> Dict:
        """CEO reviews all pending work and approves/rejects with notes"""
        try:
            inbox = self.receive_agent_mails()
            reviewed_count = 0
            approved_count = 0
            rejected_count = 0
            action_required_count = 0
            
            for mail in inbox.get("mails", []):
                mail_id = mail.get("mail_id")
                work_completed = mail.get("work_completed", False)
                priority = mail.get("priority", "Low")
                agent = mail.get("sender", "Unknown")
                
                # Auto-approve completed high-priority work
                if work_completed and priority in ["High", "Medium"]:
                    verification_notes = f"Work verified and approved by CEO. Agent: {agent} executed successfully."
                    self.verify_work_completion(mail_id, verification_notes, work_verified=True)
                    approved_count += 1
                # Flag low completion for review
                elif not work_completed:
                    verification_notes = f"Work marked as incomplete. Requires attention from {agent}."
                    mail_db.update_mail_status(mail_id, MailStatus.ACTION_REQUIRED.value, 
                                              "CEO Agent", verification_notes)
                    action_required_count += 1
                else:
                    # Mark as reviewed
                    verification_notes = f"Work reviewed by CEO Agent. Status: {mail.get('status', 'pending')}"
                    mail_db.update_mail_status(mail_id, MailStatus.REVIEWED.value,
                                              "CEO Agent", verification_notes)
                
                reviewed_count += 1
            
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "total_reviewed": reviewed_count,
                "approved": approved_count,
                "rejected": rejected_count,
                "action_required": action_required_count,
                "summary": f"CEO reviewed {reviewed_count} work items: {approved_count} approved, "
                          f"{rejected_count} rejected, {action_required_count} requiring action"
            }
            logger.info(result["summary"])
            return result
        except Exception as e:
            logger.error(f"Error reviewing work: {e}")
            return {}
    
    def get_laptop_control(self) -> Dict:
        """CEO takes control of laptop to gather information and improve business strength"""
        try:
            control_info = {
                "timestamp": datetime.utcnow().isoformat(),
                "control_status": "ACTIVE",
                "ceo_capabilities": [
                    "Monitor system performance in real-time",
                    "Execute business intelligence gathering",
                    "Verify all agent work completion",
                    "Send commands to agents for immediate action",
                    "Access analytics and metrics dashboard",
                    "Make real-time business decisions"
                ],
                "active_operations": [],
                "data_collected": {}
            }
            
            # Gather real-time intelligence
            intelligence = self.gather_business_intelligence()
            control_info["data_collected"]["business_intelligence"] = intelligence
            
            # Review pending work
            work_review = self.review_and_approve_work()
            control_info["data_collected"]["work_review"] = work_review
            
            # Get current state of all agents
            inbox = self.receive_agent_mails()
            control_info["data_collected"]["agent_inbox"] = {
                "total_mails": inbox.get("total_mails", 0),
                "unread_mails": inbox.get("unread_mails", 0),
                "high_priority": inbox.get("high_priority_count", 0)
            }
            
            logger.info("CEO has taken control of laptop to gather information and improve business")
            return control_info
        except Exception as e:
            logger.error(f"Error during CEO laptop control: {e}")
            return {}

    def run_cycle(self, stats: dict, analytics: dict, fraud_stats: dict) -> dict:
        """Full CEO decision cycle: analyze → delegate → collect → report."""
        logger.info("CEO Agent: Starting business analysis cycle...")
        context = self._build_context(stats, analytics, fraud_stats)
        messages = []
        mails_sent = 0
        
        for agent in self.AGENTS:
            try:
                msg = agent.run(context)
                messages.append(msg)
                
                # Agents send work report mails to CEO
                if msg.send_mail_to_ceo(metrics={
                    "priority": msg.task_priority,
                    "status": msg.status,
                    "business_impact": msg.business_impact
                }):
                    mails_sent += 1
                
                logger.info(f"  [{msg.assigned_department}] {msg.task_priority} — {msg.status}")
            except Exception as e:
                logger.error(f"Agent {agent.NAME} failed: {e}")

        health = self._compute_health_score(messages)
        summary = self._generate_summary(messages, health)
        logger.info(f"CEO Agent: Cycle complete. Health score: {health}/100. Mails sent: {mails_sent}")

        return {
            "ceo_summary": summary,
            "health_score": health,
            "cycle_timestamp": datetime.utcnow().isoformat(),
            "agents": [m.to_dict() for m in messages],
            "high_priority_count": sum(1 for m in messages if m.task_priority == "High"),
            "medium_priority_count": sum(1 for m in messages if m.task_priority == "Medium"),
            "low_priority_count": sum(1 for m in messages if m.task_priority == "Low"),
            "mails_sent_to_ceo": mails_sent,
            "mail_inbox_stats": self.receive_agent_mails()
        }



# Singleton orchestrator
ceo_agent = CEOAgent()
