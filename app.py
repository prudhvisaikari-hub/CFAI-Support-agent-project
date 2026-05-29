from flask import Flask, request, jsonify
import joblib
import pandas as pd
from agents import ceo_agent
from mail_system import mail_db, MailStatus, MailType

app = Flask(__name__)

# Load the trained models
category_model = joblib.load("category_model.pkl")
priority_model = joblib.load("priority_model.pkl")

@app.route('/')
def home():
    return jsonify({
        "message": "Customer Support Ticket Classification API",
        "endpoints": {
            "/predict": "POST - Classify a ticket (requires 'text' in JSON body)",
            "/health": "GET - Check API health"
        }
    })

@app.route('/health')
def health():
    return jsonify({"status": "healthy"})

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({"error": "Please provide 'text' field in JSON body"}), 400
        
        ticket_text = data['text']
        
        # Predict category and priority
        category = category_model.predict([ticket_text])[0]
        priority = priority_model.predict([ticket_text])[0]
        
        # Get prediction probabilities
        category_proba = category_model.predict_proba([ticket_text])[0]
        priority_proba = priority_model.predict_proba([ticket_text])[0]
        
        # Get class labels
        category_classes = category_model.classes_
        priority_classes = priority_model.classes_
        
        return jsonify({
            "ticket_text": ticket_text,
            "predictions": {
                "category": category,
                "priority": priority
            },
            "confidence": {
                "category": {
                    class_name: float(prob) 
                    for class_name, prob in zip(category_classes, category_proba)
                },
                "priority": {
                    class_name: float(prob) 
                    for class_name, prob in zip(priority_classes, priority_proba)
                }
            }
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────────────────────
# MAIL SYSTEM ENDPOINTS - CEO AGENT COMMUNICATION
# ─────────────────────────────────────────────────────────────

@app.route('/api/mail/inbox', methods=['GET'])
def get_inbox():
    """Get CEO Agent inbox - all mails received from department agents"""
    try:
        inbox = ceo_agent.receive_agent_mails()
        return jsonify({
            "status": "success",
            "inbox": inbox,
            "message": f"CEO inbox contains {len(inbox.get('mails', []))} mails"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/mail/sent', methods=['GET'])
def get_sent_mails():
    """Get all mails sent by CEO Agent (control commands)"""
    try:
        limit = request.args.get('limit', default=50, type=int)
        sent_mails = mail_db.get_sent_mails("CEO Agent", limit)
        return jsonify({
            "status": "success",
            "sent_mails": sent_mails,
            "total": len(sent_mails)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/mail/<mail_id>/verify', methods=['POST'])
def verify_work(mail_id):
    """CEO verifies if agent work is completed"""
    try:
        data = request.get_json() or {}
        verification_notes = data.get('notes', 'Work verified by CEO')
        work_verified = data.get('verified', True)
        
        result = ceo_agent.verify_work_completion(
            mail_id=mail_id,
            verification_notes=verification_notes,
            work_verified=work_verified
        )
        
        return jsonify({
            "status": "success" if result else "error",
            "mail_id": mail_id,
            "verified": work_verified,
            "message": "Work verification completed" if result else "Verification failed"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/mail/send-command', methods=['POST'])
def send_control_command():
    """CEO sends control commands to agents"""
    try:
        data = request.get_json()
        
        if not data or 'command' not in data or 'target_agent' not in data:
            return jsonify({
                "status": "error",
                "message": "Missing required fields: 'command' and 'target_agent'"
            }), 400
        
        command = data.get('command')
        target_agent = data.get('target_agent')
        priority = data.get('priority', 'High')
        
        result = ceo_agent.send_control_command(
            target_agent=target_agent,
            command=command,
            priority=priority
        )
        
        return jsonify({
            "status": "success" if result else "error",
            "target_agent": target_agent,
            "command": command[:100] + "..." if len(command) > 100 else command,
            "priority": priority,
            "message": "Command sent successfully" if result else "Failed to send command"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/ceo/dashboard', methods=['GET'])
def get_ceo_dashboard():
    """Get CEO dashboard with all metrics and alerts"""
    try:
        dashboard = mail_db.get_ceo_dashboard()
        return jsonify({
            "status": "success",
            "dashboard": dashboard,
            "timestamp": __import__('datetime').datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/ceo/business-intelligence', methods=['GET'])
def get_business_intelligence():
    """CEO gathers business intelligence and insights"""
    try:
        intelligence = ceo_agent.gather_business_intelligence()
        return jsonify({
            "status": "success",
            "intelligence": intelligence,
            "action_items": intelligence.get('action_items', []),
            "risk_alerts": intelligence.get('risk_alerts', []),
            "business_opportunities": intelligence.get('business_opportunities', [])
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/ceo/review-work', methods=['POST'])
def review_work():
    """CEO reviews and approves/rejects all pending agent work"""
    try:
        result = ceo_agent.review_and_approve_work()
        return jsonify({
            "status": "success",
            "review_result": result,
            "message": result.get('summary', '')
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/ceo/take-control', methods=['POST'])
def take_laptop_control():
    """CEO takes control of laptop to gather information and improve business"""
    try:
        control_info = ceo_agent.get_laptop_control()
        return jsonify({
            "status": "success",
            "control_info": control_info,
            "message": "CEO has taken control of the system",
            "capabilities": control_info.get('ceo_capabilities', []),
            "data_collected": control_info.get('data_collected', {})
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/mail/search', methods=['GET'])
def search_mails():
    """Search mails by subject or body"""
    try:
        query = request.args.get('q', '')
        agent = request.args.get('agent')
        
        if not query:
            return jsonify({"status": "error", "message": "Search query required"}), 400
        
        results = mail_db.search_mails(query, agent)
        return jsonify({
            "status": "success",
            "query": query,
            "results": results,
            "count": len(results)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/mail/<mail_id>/history', methods=['GET'])
def get_mail_history(mail_id):
    """Get change history for a specific mail"""
    try:
        history = mail_db.get_mail_history(mail_id)
        return jsonify({
            "status": "success",
            "mail_id": mail_id,
            "history": history,
            "changes": len(history)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/agents/status', methods=['GET'])
def get_agents_status():
    """Get status of all agents from their latest mails"""
    try:
        inbox = mail_db.get_inbox("CEO Agent")
        agents_status = {}
        
        for mail in inbox.get('mails', []):
            agent_name = mail.get('sender', 'Unknown')
            if agent_name not in agents_status:
                agents_status[agent_name] = {
                    "name": agent_name,
                    "latest_mail": mail.get('mail_id'),
                    "status": mail.get('status'),
                    "priority": mail.get('priority'),
                    "work_completed": mail.get('work_completed'),
                    "work_verified": mail.get('work_verified'),
                    "timestamp": mail.get('timestamp')
                }
        
        return jsonify({
            "status": "success",
            "agents": agents_status,
            "total_agents": len(agents_status)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/agents/all-send-mails', methods=['POST'])
def all_agents_send_mails():
    """
    List all 8 agents, each sends mail to CEO Agent with weather check.
    CEO verifies if weather feature is implemented and assigns tasks if needed.
    Returns message sizes and task assignments.
    """
    import json
    from datetime import datetime
    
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
                "task_id": f"WEATHER_FEATURE_{datetime.utcnow().timestamp()}",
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
            
            weather_task["command_sent"] = task_sent
            weather_task_assigned.append(weather_task)
        
        # Calculate total message size
        total_size_bytes = sum(r.get('message_size_bytes', 0) for r in agent_reports)
        total_size_kb = round(total_size_bytes / 1024, 2)
        total_size_mb = round(total_size_kb / 1024, 3)
        
        return jsonify({
            "status": "success",
            "timestamp": datetime.utcnow().isoformat(),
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
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc()
        }), 500


@app.route('/agents-mail-dashboard')
def agents_mail_dashboard():
    """Serve the 8-agent mail system dashboard"""
    try:
        from flask import send_file
        return send_file("static/agents_mail_dashboard.html")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    # Serve the CEO dashboard
    @app.route('/dashboard')
    def dashboard():
        from flask import send_file
        return send_file("static/ceo_dashboard.html")
    
    @app.route('/static/<path:filename>')
    def serve_static(filename):
        from flask import send_file
        return send_file(f"static/{filename}")
    
    print("Starting Support Agent System with CEO Control Panel...")
    print("Mail System initialized: agent_mails.db")
    print("CEO Dashboard: http://127.0.0.1:5000/dashboard")
    print("Agents Mail Dashboard: http://127.0.0.1:5000/agents-mail-dashboard")
    print("API Base: http://127.0.0.1:5000/api")
    app.run(debug=True, host='0.0.0.0', port=5000)

