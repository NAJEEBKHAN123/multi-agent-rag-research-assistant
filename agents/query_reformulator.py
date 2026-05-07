from langchain_core.prompts import ChatPromptTemplate
from agents.llm import get_llm
from graph.state import AgentState

_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a search query optimization expert. Convert research tasks into concise, keyword-focused queries for a vector database.
- Each query: 5-15 words, specific, no filler words.
- Return ONE query per line, no numbering."""),
    ("human", "Question: {question}\n\nTasks:\n{plan}\n\nGenerate optimized search queries:"),
])


def query_reformulator_node(state: AgentState) -> dict:
    """Optimize the plan tasks into effective vector search queries."""
    print("\n🔄 [Query Reformulator] Optimizing search queries...")
    chain = _PROMPT | get_llm()
    plan_text = "\n".join(f"- {t}" for t in state["plan"])
    response = chain.invoke({"question": state["question"], "plan": plan_text})

    content = response.content
    if isinstance(content, list):
        content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])

    queries = [q.strip() for q in content.strip().split("\n") if q.strip()]
    print(f"   🔍 {len(queries)} queries generated.")
    return {"search_queries": queries}
