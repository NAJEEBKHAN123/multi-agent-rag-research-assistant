from langgraph.graph import StateGraph, END, START
from graph.state import AgentState
from agents.planner import planner_node
from agents.query_reformulator import query_reformulator_node
from agents.researcher import researcher_node
from agents.writer import writer_node
from agents.fact_checker import fact_checker_node
from agents.critic import critic_node

from agents.image_agent import image_agent_node

MAX_ITERATIONS = 3


def _should_continue(state: AgentState) -> str:
    """Route: approve the answer or loop back for revision."""
    if state.get("approved", False):
        return "end"
    if state.get("iteration", 0) >= MAX_ITERATIONS:
        print(f"\n⚠️  Max iterations ({MAX_ITERATIONS}) reached. Returning best answer.")
        return "end"
    return "revise"


def _route_planner(state: AgentState) -> str:
    """Route to image agent or research pipeline."""
    q = state.get("question", "").lower()
    if any(word in q for word in ["image", "draw", "create", "generate", "picture", "visualize"]):
        return "image"
    return "research"


def build_workflow():
    """Build and compile the multi-agent LangGraph workflow."""
    workflow = StateGraph(AgentState)

    # Register all agent nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("image_agent", image_agent_node)
    workflow.add_node("query_reformulator", query_reformulator_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node("fact_checker", fact_checker_node)
    workflow.add_node("critic", critic_node)

    # Entry point
    workflow.add_edge(START, "planner")

    # Routing from planner
    workflow.add_conditional_edges(
        "planner",
        _route_planner,
        {
            "image": "image_agent",
            "research": "query_reformulator"
        }
    )

    # Image agent finishes immediately
    workflow.add_edge("image_agent", END)

    # Standard research flow
    workflow.add_edge("query_reformulator", "researcher")
    workflow.add_edge("researcher", "writer")
    workflow.add_edge("writer", "fact_checker")
    workflow.add_edge("fact_checker", "critic")

    # Loop or finish
    workflow.add_conditional_edges(
        "critic",
        _should_continue,
        {"end": END, "revise": "query_reformulator"},
    )

    return workflow.compile()
