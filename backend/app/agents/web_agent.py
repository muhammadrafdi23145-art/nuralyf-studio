from ddgs import DDGS
from app.state import AgentState


def run_web_agent(state: AgentState) -> dict:
    query = state["query"]
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, region="id-id", max_results=5):
                title = r.get("title", "")
                body = r.get("body", "")
                href = r.get("href", "")
                results.append(f"- **{title}**\n  {body}\n  Sumber: {href}")

        if not results:
            return {"web_context": "Tidak ditemukan hasil pencarian web yang relevan.", "error": None}

        sources = list(state.get("sources", []))
        if "Web Search (DDGS)" not in sources:
            sources.append("Web Search (DDGS)")

        return {
            "web_context": "\n\n".join(results),
            "sources": sources,
            "error": None,
        }
    except Exception as e:
        return {"web_context": None, "error": f"Web Agent Error: {str(e)}"}