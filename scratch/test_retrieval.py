import os
from dotenv import load_dotenv
from rag.retriever import retrieve_documents

load_dotenv()

def test_retrieval():
    query = "What is AI?"
    print(f"Testing retrieval for: {query}")
    try:
        context = retrieve_documents(query)
        print(f"Retrieved context length: {len(context)}")
        print(f"Context snippet: {context[:200]}...")
    except Exception as e:
        print(f"Retrieval failed: {e}")

if __name__ == "__main__":
    test_retrieval()
