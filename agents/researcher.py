from graph.state import AgentState
from rag.retriever import retrieve_documents
from rag.web_search import web_search


def researcher_node(state: AgentState) -> dict:
    """Search ChromaDB and fallback to Web if needed."""
    print("\n[Researcher] Searching knowledge base...")
    all_notes = []
    seen = set()

    for query in state["search_queries"]:
        print(f"   Query: '{query}'")
        
        # 1. Try Local RAG
        rag_result = retrieve_documents(query, k=4)
        
        # 2. Check if RAG result is actually relevant
        keywords = [w.lower() for w in query.split() if len(w) > 3]
        is_relevant = any(k in rag_result.lower() for k in keywords) if rag_result else False
        
        is_rag_insufficient = not rag_result or "No relevant documents found" in rag_result or len(rag_result.strip()) < 50 or not is_relevant
        
        if is_rag_insufficient:
            print(f"   [Web Fallback] Local results for '{query}' seem insufficient or irrelevant. Searching web...")
            web_result = web_search(query, max_results=5)
            if not is_relevant and rag_result and "No relevant" not in rag_result:
                result = f"--- LOCAL RAG (Potentially Irrelevant) ---\n{rag_result[:200]}...\n\n--- WEB SEARCH RESULTS ---\n{web_result}"
            else:
                result = f"--- WEB SEARCH RESULTS ---\n{web_result}"
        else:
            result = rag_result

        if result not in seen:
            seen.add(result)
            all_notes.append(f"=== Results for: '{query}' ===\n{result}")

    research_notes = "\n\n".join(all_notes) if all_notes else "No relevant information found anywhere."
    print(f"   Research notes compiled ({len(research_notes)} chars).")
    return {"research_notes": research_notes}
