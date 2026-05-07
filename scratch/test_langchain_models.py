import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

def test_langchain_models():
    api_key = os.getenv("GOOGLE_API_KEY")
    # There is no direct "list models" in ChatGoogleGenerativeAI, 
    # but we can try to initialize with different names.
    
    models_to_try = [
        "gemini-1.5-flash",
        "gemini-1.5-flash-latest",
        "gemini-1.5-flash-001",
        "gemini-2.0-flash-exp",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
    ]
    
    for model_name in models_to_try:
        try:
            print(f"Testing {model_name}...")
            llm = ChatGoogleGenerativeAI(model=model_name, temperature=0)
            res = llm.invoke("Hi")
            print(f"  [OK] Response: {res.content[:20]}...")
        except Exception as e:
            print(f"  [FAIL] {e}")

if __name__ == "__main__":
    test_langchain_models()
