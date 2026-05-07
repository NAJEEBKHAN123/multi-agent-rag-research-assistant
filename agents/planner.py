from langchain_core.prompts import ChatPromptTemplate
from agents.llm import get_llm
from graph.state import AgentState

_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert research planner. 
If the user's question is a request to generate, create, or draw an image, your plan should be:
1. Describe the requested image in detail for generation.
Otherwise, break the user's question into 2-4 specific, focused research sub-tasks.
Return ONLY a numbered list."""),
    ("human", "Question: {question}\n\nBreak this into tasks:"),
])


def planner_node(state: AgentState) -> dict:
    """Break the question into a research plan."""
    print("\n🧠 [Planner] Creating research plan...")
    chain = _PROMPT | get_llm()
    response = chain.invoke({"question": state["question"]})

    content = response.content
    if isinstance(content, list):
        content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])
    
    plan = []
    for line in content.strip().split("\n"):
        line = line.strip()
        if line:
            task = line.lstrip("0123456789.-) ").strip()
            if task:
                plan.append(task)

    print(f"   📋 {len(plan)} tasks planned.")
    return {"plan": plan, "iteration": state.get("iteration", 0)}
