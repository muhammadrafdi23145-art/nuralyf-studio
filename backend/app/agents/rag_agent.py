from app.state import AgentState
from app.services.vector_db import search_docs

def run_rag_agent(state: AgentState) -> dict:
    query = state["query"]
    if state.get("eval_feedback"):
        query = f"{query} {state['eval_feedback']}"

    docs = search_docs(query, top_k=4)
    if not docs:
        return {"rag_context": "Tidak ditemukan dokumen internal yang relevan."}

    formatted = []
    sources = list(state.get("sources", []))
    for d in docs:
        src_label = f"{d['source']} (hal. {d['page']})"
        formatted.append(f"[Sumber: {src_label}]\n{d['content']}")
        if src_label not in sources:
            sources.append(src_label)

    return {
        "rag_context": "\n\n---\n\n".join(formatted),
        "sources": sources,
    }