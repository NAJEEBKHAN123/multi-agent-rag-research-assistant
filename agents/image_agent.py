import urllib.parse
from graph.state import AgentState

def image_agent_node(state: AgentState) -> dict:
    """Dedicated node for generating images based on the research plan."""
    print("\n🎨 [Image Agent] Generating visual representation...")
    
    question = state.get("question", "")
    # Try to find a detailed description in the plan or use the question
    image_prompt = state["plan"][0] if state.get("plan") else question
    
    encoded_prompt = urllib.parse.quote(image_prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true"
    
    # We inject the image into the research notes so the writer can include it
    image_md = f"\n![Generated Image]({image_url})\n"
    
    return {
        "research_notes": state.get("research_notes", "") + image_md,
        "final_answer": f"I have generated an image based on your request:\n\n{image_md}"
    }
