import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

def list_all_models():
    api_key = os.getenv("GOOGLE_API_KEY")
    genai.configure(api_key=api_key)
    print("All models:")
    try:
        for m in genai.list_models():
            print(f"  - {m.name} ({m.supported_generation_methods})")
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    list_all_models()
