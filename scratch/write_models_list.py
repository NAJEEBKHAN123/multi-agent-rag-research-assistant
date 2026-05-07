import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

def list_models():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("No GOOGLE_API_KEY found in .env")
        return
    
    client = genai.Client(api_key=api_key)
    with open("scratch/models_list.txt", "w") as f:
        try:
            for m in client.models.list():
                f.write(f"- {m.name}\n")
            print("Successfully wrote models to scratch/models_list.txt")
        except Exception as e:
            f.write(f"Error: {e}")
            print(f"Error: {e}")

if __name__ == "__main__":
    list_models()
