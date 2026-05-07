from rag.ingest import load_vectorstore

_vs = None

def retrieve_documents(query: str, k: int = 3):
    """Search the vector store for relevant document chunks."""
    global _vs
    try:
        if _vs is None:
            _vs = load_vectorstore()
        
        docs = _vs.similarity_search(query, k=k)
        if not docs:
            return "No relevant documents found."
        
        return "\n\n".join([doc.page_content for doc in docs])
    except Exception as e:
        print(f"[ERROR] RAG Retrieval failed: {e}")
        return ""
