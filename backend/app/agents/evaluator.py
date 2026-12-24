import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from app.state import AgentState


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


def run_evaluator(state: AgentState) -> dict:
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", int(os.getenv("MAX_RETRIES", 2)))

    if retry_count >= max_retries:
        return {"eval_status": "PASS", "eval_feedback": "Batas retry tercapai."}

    prompt = f"""Kamu adalah Evaluator Agent untuk sistem riset enterprise.
Nilai apakah data yang terkumpul sudah cukup untuk menjawab pertanyaan pengguna.

Pertanyaan: {state['query']}
Rute yang dijalankan: {state.get('route')}
Konteks RAG: {state.get('rag_context') or 'Tidak ada'}
SQL Query: {state.get('sql_query') or 'Tidak ada'}
Hasil SQL (ringkas): {str(state.get('sql_result'))[:1000] if state.get('sql_result') else 'Kosong'}
Hasil Python EDA: {str(state.get('eda_summary'))[:1000] if state.get('eda_summary') else 'Tidak ada'}
Hasil Web Search: {str(state.get('web_context'))[:1000] if state.get('web_context') else 'Tidak ada'}
Error: {state.get('error') or 'Tidak ada'}

Catatan evaluasi:
- Untuk rute 'web': Jika hasil pencarian web sudah relevan dan menampilkan sumber/tautan yang sesuai, jawab "PASS" meskipun angka real-time tidak tertulis secara eksplisit di dalam snippet.
- Untuk rute 'eda': Jika hasil Python EDA sudah berisi statistik/ringkasan tabel yang relevan, jawab "PASS".

Jawab HANYA dalam format JSON valid:
{{"status": "PASS" atau "RETRY", "feedback": "alasan singkat atau saran perbaikan query"}}"""

    try:
        llm = _get_llm()
        resp = llm.invoke(prompt)
        raw = (
            _extract_text(resp.content)
            .removeprefix("```json")
            .removeprefix("```")
            .removesuffix("```")
            .strip()
        )
        parsed = json.loads(raw)
        status = parsed.get("status", "PASS").upper()
        feedback = parsed.get("feedback", "")
        if status not in ("PASS", "RETRY"):
            status = "PASS"
        return {
            "eval_status": status,
            "eval_feedback": feedback,
            "retry_count": retry_count + (1 if status == "RETRY" else 0),
        }
    except Exception:
        return {"eval_status": "PASS", "eval_feedback": "Evaluasi otomatis dilewati."}