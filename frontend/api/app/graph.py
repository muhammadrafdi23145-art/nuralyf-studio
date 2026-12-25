import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from app.state import AgentState
from app.agents.rag_agent import run_rag_agent
from app.agents.sql_agent import run_sql_agent
from app.agents.evaluator import run_evaluator
from app.agents.eda_agent import run_eda_agent
from app.agents.web_agent import run_web_agent


def _get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )


def _extract_text(content) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
        return " ".join(parts).strip()
    return str(content).strip()


def _format_history(history: list[dict] | None) -> str:
    if not history:
        return "Tidak ada riwayat percakapan."
    lines = []
    for msg in history[-6:]:
        role = "User" if msg.get("role") == "user" else "Assistant"
        content = str(msg.get("content", ""))[:400]
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def router_node(state: AgentState) -> dict:
    history_text = _format_history(state.get("chat_history"))
    prompt = f"""Tentukan sumber data yang dibutuhkan untuk pertanyaan ini berdasarkan konteks percakapan sebelumnya:

Riwayat Percakapan:
{history_text}

Pertanyaan Terbaru:
"{state['query']}"

Pilihan rute (jawab SATU kata saja):
- rag   (jika hanya butuh dokumen PDF/teks internal)
- sql   (jika hanya butuh query angka/filter spesifik dari CSV)
- eda   (jika butuh analisis statistik menyeluruh, ringkasan data, missing values, distribusi, atau profil tabel CSV)
- web   (jika butuh informasi terbaru/eksternal dari internet yang tidak ada di dokumen internal)
- both  (jika butuh gabungan dokumen PDF dan data CSV)"""
    resp = _get_llm().invoke(prompt)
    route = _extract_text(resp.content).lower()
    if route not in ("rag", "sql", "eda", "web", "both"):
        route = "both"
    return {"route": route}


def execute_agents_node(state: AgentState) -> dict:
    route = state.get("route", "both")
    updates = {}
    if route in ("rag", "both"):
        updates.update(run_rag_agent(state))
    if route in ("sql", "both"):
        updates.update(run_sql_agent({**state, **updates}))
    if route == "eda":
        updates.update(run_eda_agent({**state, **updates}))
    if route == "web":
        updates.update(run_web_agent({**state, **updates}))
    return updates


def synthesize_node(state: AgentState) -> dict:
    history_text = _format_history(state.get("chat_history"))
    prompt = f"""Kamu adalah asisten analis bisnis Omni-Intelligence Hub.
Susun jawaban yang jelas, ringkas, dan berbasis fakta dari data berikut.

Riwayat Percakapan Sebelumnya:
{history_text}

Pertanyaan: {state['query']}

Konteks Dokumen (RAG):
{state.get('rag_context') or 'Tidak ada'}

Query SQL: {state.get('sql_query') or 'Tidak ada'}
Hasil SQL:
{state.get('sql_result') or 'Tidak ada'}

Hasil Python EDA:
{state.get('eda_summary') or 'Tidak ada'}

Konteks Web:
{state.get('web_context') or 'Tidak ada'}

Sumber: {', '.join(state.get('sources', []))}

Sertakan angka akurat dan sebutkan sumber datanya."""
    resp = _get_llm().invoke(prompt)
    return {"final_answer": _extract_text(resp.content)}


def should_retry(state: AgentState) -> str:
    if state.get("eval_status") == "RETRY" and state.get("retry_count", 0) <= state.get("max_retries", 2):
        return "execute"
    return "synthesize"


def build_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("router", router_node)
    workflow.add_node("execute", execute_agents_node)
    workflow.add_node("evaluator", run_evaluator)
    workflow.add_node("synthesize", synthesize_node)

    workflow.set_entry_point("router")
    workflow.add_edge("router", "execute")
    workflow.add_edge("execute", "evaluator")
    workflow.add_conditional_edges(
        "evaluator",
        should_retry,
        {"execute": "execute", "synthesize": "synthesize"},
    )
    workflow.add_edge("synthesize", END)
    return workflow.compile()


omni_graph = build_graph()