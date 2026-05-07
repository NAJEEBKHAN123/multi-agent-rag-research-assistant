import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

load_dotenv()

def test_chat():
    try:
        # Test with gemini-3-flash-preview as now set in the project
        llm = ChatGoogleGenerativeAI(model="gemini-3-flash-preview", temperature=0)
        messages = [
            SystemMessage(content="You are a helpful assistant."),
            HumanMessage(content="Hello, how are you?")
        ]
        print("Testing gemini-3-flash-preview...")
        response = llm.invoke(messages)
        print(f"Response: {response.content}")
    except Exception as e:
        print(f"Error with gemini-3-flash-preview: {e}")
        
    try:
        # Test with gemini-1.5-flash as a fallback
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0)
        messages = [
            SystemMessage(content="You are a helpful assistant."),
            HumanMessage(content="Hello, how are you?")
        ]
        print("\nTesting gemini-1.5-flash...")
        response = llm.invoke(messages)
        print(f"Response: {response.content}")
    except Exception as e:
        print(f"Error with gemini-1.5-flash: {e}")

if __name__ == "__main__":
    test_chat()
