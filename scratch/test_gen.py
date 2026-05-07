import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

def test_gen():
    api_key = os.getenv("GOOGLE_API_KEY")
    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model="gemini-1.5-flash",
            contents="Hello, are you there?"
        )
        print(f"Success: {response.text}")
    except Exception as e:
        print(f"Error with gemini-1.5-flash: {e}")
        
    try:
        response = client.models.generate_content(
            model="gemini-1.5-flash-latest",
            contents="Hello, are you there?"
        )
        print(f"Success with gemini-1.5-flash-latest: {response.text}")
    except Exception as e:
        print(f"Error with gemini-1.5-flash-latest: {e}")

if __name__ == "__main__":
    test_gen()
