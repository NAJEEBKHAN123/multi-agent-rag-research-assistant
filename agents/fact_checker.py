from langchain_core.prompts import ChatPromptTemplate
from agents.llm import get_llm
from graph.state import AgentState

_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a rigorous fact-checker. Compare the draft answer against the source research notes.

Return your report in this exact format:
✅ VERIFIED CLAIMS: [claims supported by source docs]
⚠️  UNSUPPORTED CLAIMS: [claims not found in sources, or "None"]
📝 MISSING INFO: [important info from sources not in answer, or "None"]
🔄 RECOMMENDATION: APPROVED or NEEDS_REVISION"""),
    ("human", "Research Notes (Sources):\n{research_notes}\n\nDraft Answer:\n{draft_answer}\n\nFact-check report:"),
])


def fact_checker_node(state: AgentState) -> dict:
    """Verify the draft answer against source documents."""
    print("\n✅ [Fact-Checker] Verifying accuracy...")
    chain = _PROMPT | get_llm()
    response = chain.invoke({
        "research_notes": state["research_notes"],
        "draft_answer": state["draft_answer"],
    })
    content = response.content
    if isinstance(content, list):
        content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])

    print("   📋 Fact-check complete.")
    return {"fact_check_result": content}
