import requests
import json

# Test the FastAPI main.py
base_url = "http://127.0.0.1:8000"

print("Testing AI Ticket Routing Service (FastAPI)\n")
print("=" * 60)

# Test 1: Classify endpoint
print("\n1. Testing /classify endpoint...")
test_tickets = [
    {"text": "My password is not working"},
    {"text": "The application keeps crashing"},
    {"text": "I need an invoice for my payment"},
    {"text": "Can you add a dark mode feature?"}
]

for ticket in test_tickets:
    print(f"\n   Testing: '{ticket['text']}'")
    try:
        response = requests.post(
            f"{base_url}/classify",
            json=ticket,
            headers={"Content-Type": "application/json"}
        )
        print(f"   Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"   Category: {result['category']}")
            print(f"   Priority: {result['priority']}")
            print(f"   Assigned Team: {result['assigned_team']}")
            print(f"   Confidence - Category: {result['confidence']['category']}, Priority: {result['confidence']['priority']}")
            print(f"   Latency: {result['latency_ms']} ms")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Error: {e}")

# Test 2: Metrics endpoint
print("\n2. Testing /metrics endpoint...")
try:
    response = requests.get(f"{base_url}/metrics")
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Response: {json.dumps(result, indent=2)}")
    else:
        print(f"Error: {response.text}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("Testing completed!")