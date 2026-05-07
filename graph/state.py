from typing import TypedDict, List


class AgentState(TypedDict):
    question: str
    plan: List[str]
    search_queries: List[str]
    research_notes: str
    draft_answer: str
    fact_check_result: str
    final_answer: str
    iteration: int
    approved: bool
    target_language: str
