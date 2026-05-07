from agents.llm import get_llm

try:
    llm = get_llm()
    res = llm.invoke("Hello, are you there?")
    print(f"Success: {res.content}")
except Exception as e:
    print(f"Error: {e}")
