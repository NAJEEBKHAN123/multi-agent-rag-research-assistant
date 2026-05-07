import requests
import json

def test_api_chat():
    url = "http://localhost:8000/api/chat"
    payload = {
        "question": "What is AI?",
        "target_language": "en"
    }
    headers = {'Content-Type': 'application/json'}
    
    print(f"Testing {url}...")
    try:
        response = requests.post(url, data=json.dumps(payload), headers=headers, timeout=30)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_api_chat()
