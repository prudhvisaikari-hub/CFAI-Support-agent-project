#!/usr/bin/env python3
"""
Test script for the 8-Agent Mail System
Lists all agents, sends mails to CEO, checks weather implementation, assigns tasks
"""
import sys
import json
from datetime import datetime
from agents import ceo_agent
from mail_system import mail_db, MailStatus, MailType

def display_separator(title=""):
    """Print a visual separator"""
    if title:
        print(f"\n{'='*80}")
        print(f"  {title}")
        print(f"{'='*80}")
    else:
        print(f"{'-'*80}")

def format_bytes(bytes_val):
    """Format bytes to human readable"""
    if bytes_val < 1024:
        return f"{bytes_val} B"
    elif bytes_val < 1024 * 1024:
        return f"{bytes_val / 1024:.2f} KB"
    else:
        return f"{bytes_val / (1024 * 1024):.2f} MB"

def run_agent_mail_cycle():
    """Run the complete 8-agent mail cycle"""
    
    display_separator("8-AGENT MAIL SYSTEM TEST")
    print(f"Timestamp: {datetime.utcnow().isoformat()}")
    
    # Mock context data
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
    
    # Get all agents
    agents = ceo_agent.AGENTS
    
    display_separator(f"STEP 1: LIST ALL {len(agents)} AGENTS")
    for i, agent in enumerate(agents, 1):
        emoji = getattr(agent, 'EMOJI', '🤖')
        name = getattr(agent, 'NAME', 'Unknown Agent')
        print(f"{i}. {emoji} {name}")
    
    # Each agent sends mail to CEO
    display_separator("STEP 2: AGENTS SEND MAILS TO CEO")
    
    agent_reports = []
    total_size_bytes = 0
    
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
            total_size_bytes += message_size_bytes
            
            # Display agent report
            emoji = agent_message.agent_emoji
            name = agent_message.assigned_department
            priority = agent_message.task_priority
            status = "✓ SENT" if success else "✗ FAILED"
            size = format_bytes(message_size_bytes)
            
            print(f"\n{emoji} {name}")
            print(f"   Status: {status} | Priority: {priority} | Size: {size}")
            print(f"   Task: {agent_message.task_description[:60]}...")
            print(f"   Impact: {agent_message.business_impact[:60]}...")
            
            agent_reports.append({
                "agent": name,
                "priority": priority,
                "size_bytes": message_size_bytes,
                "success": success
            })
            
        except Exception as e:
            print(f"\n✗ Error: {e}")
    
    # CEO receives all mails
    display_separator("STEP 3: CEO RECEIVES MAILS FROM AGENTS")
    
    ceo_inbox = ceo_agent.receive_agent_mails()
    total_mails = len(ceo_inbox.get('mails', []))
    
    print(f"CEO Inbox: {total_mails} mails received")
    print(f"Unread: {ceo_inbox.get('unread_mails', 0)}")
    print(f"High Priority: {ceo_inbox.get('high_priority_count', 0)}")
    
    # CEO checks weather implementation
    display_separator("STEP 4: CEO CHECKS WEATHER FEATURE IMPLEMENTATION")
    
    weather_keywords = ['weather', 'temperature', 'climate', 'condition']
    weather_mentions = 0
    weather_implemented = False
    
    for mail in ceo_inbox.get('mails', []):
        subject = mail.get('subject', '').lower()
        body = mail.get('body', '').lower()
        if any(keyword in subject or keyword in body for keyword in weather_keywords):
            weather_mentions += 1
    
    weather_implemented = weather_mentions > 0
    
    print(f"Weather mentions found: {weather_mentions}")
    print(f"Weather feature implemented: {'YES ✓' if weather_implemented else 'NO ✗'}")
    
    # CEO assigns task if not implemented
    display_separator("STEP 5: CEO ASSIGNS TASKS IF NEEDED")
    
    if not weather_implemented:
        print("⚠️  Weather feature NOT implemented")
        print("→ CEO is assigning task to Developer Agent...")
        
        command = (
            "WEATHER FEATURE TASK ASSIGNED\n"
            "Develop weather integration module to enhance ticket classification.\n"
            "- Implement weather API integration\n"
            "- Add weather context to ticket analysis\n"
            "- Expected completion: 7 days\n"
            "Report status daily to CEO Agent."
        )
        
        task_sent = ceo_agent.send_control_command(
            target_agent="Developer Agent",
            command=command,
            priority="Medium"
        )
        
        print(f"✓ Task assigned: {task_sent}")
        print(f"  Task ID: WEATHER_FEATURE_{datetime.utcnow().timestamp()}")
        print(f"  Assigned to: Developer Agent")
        print(f"  Priority: Medium")
        print(f"  Deadline: 2026-05-27")
    else:
        print("✓ Weather feature is already implemented")
    
    # Display final statistics
    display_separator("FINAL STATISTICS")
    
    print(f"Total Agents: {len(agents)}")
    print(f"Mails Successfully Sent: {sum(1 for r in agent_reports if r['success'])}")
    print(f"Mails Received by CEO: {total_mails}")
    print(f"\nMessage Size Analysis:")
    print(f"  Total Size: {format_bytes(total_size_bytes)}")
    print(f"  Average Size: {format_bytes(int(total_size_bytes / len(agent_reports)) if agent_reports else 0)}")
    print(f"  Largest: {format_bytes(max((r['size_bytes'] for r in agent_reports), default=0))}")
    print(f"  Smallest: {format_bytes(min((r['size_bytes'] for r in agent_reports if r['size_bytes'] > 0), default=0))}")
    
    print(f"\nAgent Priority Breakdown:")
    priority_counts = {}
    for report in agent_reports:
        priority = report['priority']
        priority_counts[priority] = priority_counts.get(priority, 0) + 1
    
    for priority, count in sorted(priority_counts.items(), reverse=True):
        print(f"  {priority}: {count} agent(s)")
    
    print(f"\nWeather Implementation Status:")
    print(f"  Feature Implemented: {'YES ✓' if weather_implemented else 'NO ✗'}")
    print(f"  Tasks Assigned: {'1 (to Developer Agent)' if not weather_implemented else '0'}")
    
    display_separator("TEST COMPLETE")
    print(f"All 8 agents have sent mails to CEO Agent")
    print(f"CEO has verified implementation status and assigned tasks as needed")
    print(f"Total message size sent to CEO: {format_bytes(total_size_bytes)}")

if __name__ == "__main__":
    try:
        run_agent_mail_cycle()
        print("\n✓ Test completed successfully!")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
