import logging
from duckduckgo_search import DDGS

logger = logging.getLogger("web-search")

def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web using DuckDuckGo and return a summary of results.
    """
    logger.info(f"🌐 [WebSearch] Searching for: '{query}'")
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            
        if not results:
            return "No web results found."
        
        formatted_results = []
        for i, res in enumerate(results):
            title = res.get('title', 'No Title')
            body = res.get('body', 'No Description')
            href = res.get('href', '#')
            formatted_results.append(f"Source {i+1}: {title}\nURL: {href}\nContent: {body}")
            
        return "\n\n".join(formatted_results)
    except Exception as e:
        logger.error(f"❌ [WebSearch] Error: {e}")
        return f"Error performing web search: {str(e)}"
