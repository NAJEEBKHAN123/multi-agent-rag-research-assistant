import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

load_dotenv()

def test_flash_latest():
    api_key = os.getenv("GOOGLE_API_KEY")
    print("Testing gemini-flash-latest...")
    try:
        llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)
        res = llm.invoke([HumanMessage(content="Hi")])
        print(f"Response: {res.content}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_flash_latest()
