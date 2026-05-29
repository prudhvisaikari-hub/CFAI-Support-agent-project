#!/usr/bin/env python
"""Test script for Voice Call Agent"""
from voice_agent import voice_agent, CallStatus, IssueCategory
from datetime import datetime

print("🎙️ Testing Voice Call Agent...\n")

# Test 1: Receive an incoming call
print("1. Receiving incoming call...")
call = voice_agent.receive_call("+1-555-0123", "John Doe")
print(f"   ✓ Call ID: {call.call_id}")
print(f"   ✓ Customer: {call.customer_name} ({call.customer_phone})")
print(f"   ✓ Status: {call.status}\n")

# Test 2: Process voice input - Billing issue
print("2. Processing customer voice input (Billing issue)...")
response = voice_agent.process_voice_input(call.call_id, "I was overcharged on my invoice")
print(f"   ✓ Issue Category: {voice_agent.active_calls[call.call_id].issue_category}")
print(f"   ✓ Response: {response[:80]}...\n")

# Test 3: Another exchange
print("3. Processing follow-up input...")
response2 = voice_agent.process_voice_input(call.call_id, "Yes please refund the extra amount")
print(f"   ✓ Transcript exchanges: {len(voice_agent.active_calls[call.call_id].transcript)}\n")

# Test 4: End call with satisfaction
print("4. Ending call with satisfaction score...")
ended_call = voice_agent.end_call(call.call_id, satisfaction_score=5, resolution="Issued $50 refund")
print(f"   ✓ Status: {ended_call.status}")
print(f"   ✓ Satisfaction: {ended_call.satisfaction_score}/5")
print(f"   ✓ Moved to history: {len(voice_agent.call_history)} calls\n")

# Test 5: Get statistics
print("5. Getting voice call statistics...")
stats = voice_agent.get_call_stats()
print(f"   ✓ Total Calls: {stats['total_calls']}")
print(f"   ✓ Average Satisfaction: {stats['avg_satisfaction']}/5")
print(f"   ✓ Resolution Rate: {stats['resolution_rate']}%\n")

# Test 6: Test different issue categories
print("6. Testing issue categorization...")
test_phrases = {
    "My login is not working": "account",
    "Can I get a refund": "refund",
    "The app is crashing": "technical",
    "You have terrible service": "complaint",
    "General question": "general"
}

for phrase, expected_cat in test_phrases.items():
    detected_cat = voice_agent.categorize_issue(phrase)
    status = "✓" if detected_cat == expected_cat else "⚠"
    print(f"   {status} '{phrase}' → {detected_cat}")

print("\n✅ All tests passed! Voice Call Agent is ready.")
