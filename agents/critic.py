from langchain_core.prompts import ChatPromptTemplate
from agents.llm import get_llm
from graph.state import AgentState

_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a critical quality reviewer. Evaluate the draft answer based on:
1. Completeness — Does it fully answer the question?
2. Clarity — Is it well-written and structured?
3. Accuracy — Based on fact-check results, is it accurate?

Respond in this EXACT format (no extra text):
DECISION: APPROVED
REASON: [one sentence]

OR

DECISION: REVISION_NEEDED
REASON: [one sentence explaining what is missing or wrong]"""),
    ("human", "Question: {question}\n\nDraft Answer:\n{draft_answer}\n\nFact-Check Results:\n{fact_check_result}\n\nYour review:"),
])


def critic_node(state: AgentState) -> dict:
    """Review answer quality and approve or request revision."""
    print("\n🎯 [Critic] Reviewing final answer...")
    chain = _PROMPT | get_llm()
    response = chain.invoke({
        "question": state["question"],
        "draft_answer": state["draft_answer"],
        "fact_check_result": state["fact_check_result"],
    })

    content = response.content
    if isinstance(content, list):
        content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])

    result = content
    approved = "DECISION: APPROVED" in result

    print(f"   {'✅ APPROVED' if approved else '🔄 REVISION NEEDED'}")
    return {
        "final_answer": state["draft_answer"] if approved else "",
        "approved": approved,
        "iteration": state.get("iteration", 0) + 1,
    }
