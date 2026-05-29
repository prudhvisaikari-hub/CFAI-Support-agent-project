import requests
import json

# Test the API
base_url = "http://127.0.0.1:5000"

print("Testing Customer Support Ticket Classification API\n")
print("=" * 60)

# Test 1: Health check
print("\n1. Testing /health endpoint...")
try:
    response = requests.get(f"{base_url}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Error: {e}")

# Test 2: Home endpoint
print("\n2. Testing / endpoint...")
try:
    response = requests.get(f"{base_url}/")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")

# Test 3: Predict endpoint with sample tickets
print("\n3. Testing /predict endpoint...")
test_tickets = [
    "My password is not working",
    "The application keeps crashing",
    "I need an invoice for my payment",
    "Can you add a dark mode feature?"
]

for ticket in test_tickets:
    print(f"\n   Testing: '{ticket}'")
    try:
        response = requests.post(
            f"{base_url}/predict",
            json={"text": ticket},
            headers={"Content-Type": "application/json"}
        )
        print(f"   Status Code: {response.status_code}")
        result = response.json()
        print(f"   Category: {result['predictions']['category']}")
        print(f"   Priority: {result['predictions']['priority']}")
        print(f"   Category Confidence: {result['confidence']['category']}")
        print(f"   Priority Confidence: {result['confidence']['priority']}")
    except Exception as e:
        print(f"   Error: {e}")

# Test 4: Error handling - missing text field
print("\n4. Testing error handling (missing 'text' field)...")
try:
    response = requests.post(
        f"{base_url}/predict",
        json={"wrong_field": "test"},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("Testing completed!")