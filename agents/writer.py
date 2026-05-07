from langchain_core.prompts import ChatPromptTemplate
from agents.llm import get_llm
from graph.state import AgentState

_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert research writer. Synthesize research notes into a clear, well-structured markdown answer.
IMPORTANT: You MUST write the entire response in the following language: {target_language}.

Rules:
- Only use information from the research notes.
- Use headers, bullet points where appropriate.
- Cite sources in the format (Source: filename, Page X).
- If information is missing, clearly state it.
- **IMAGE GENERATION**: If the user asked for an image, include a markdown image tag in your response: 
  `![Description](https://image.pollinations.ai/prompt/{{url_encoded_prompt}}?width=1024&height=1024&nologo=true)`
  Replace `{{url_encoded_prompt}}` with a highly detailed, URL-encoded prompt for the image.
"""),
    ("human", "Question: {question}\n\nResearch Notes:\n{research_notes}\n\nTarget Language: {target_language}\n\nWrite a comprehensive answer:"),
])


def writer_node(state: AgentState) -> dict:
    """Draft a comprehensive answer from research notes."""
    print("\n✍️  [Writer] Drafting answer...")
    chain = _PROMPT | get_llm()
    response = chain.invoke({
        "question": state["question"],
        "research_notes": state["research_notes"],
        "target_language": state.get("target_language", "English"),
    })
    content = response.content
    if isinstance(content, list):
        content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])

    print(f"   ✅ Draft written ({len(content)} chars).")
    return {"draft_answer": content}
