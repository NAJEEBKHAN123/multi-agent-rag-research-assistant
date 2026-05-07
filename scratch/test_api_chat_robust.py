import requests
import json
import time

def test_api_chat_robust():
    url = "http://localhost:8000/api/chat"
    payload = {
        "question": "Say 'hello test'",
        "target_language": "en"
    }
    headers = {'Content-Type': 'application/json'}
    
    print(f"Testing {url} at {time.ctime()}...")
    try:
        start_time = time.time()
        response = requests.post(url, data=json.dumps(payload), headers=headers, timeout=60)
        elapsed = time.time() - start_time
        print(f"Status Code: {response.status_code}")
        print(f"Elapsed Time: {elapsed:.2f}s")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_api_chat_robust()
