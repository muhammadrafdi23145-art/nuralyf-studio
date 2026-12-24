import os
import re
from langchain_google_genai import ChatGoogleGenerativeAI
from app.state import AgentState
from app.services.duckdb_svc import list_tables_schema, run_readonly_sql


def _get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )


def _clean_sql(raw) -> str:
    if isinstance(raw, list):
        parts = []
        for item in raw:
            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
        text = " ".join(parts).strip()
    else:
        text = str(raw).strip()

    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1).strip()
    return text.rstrip(";")


def run_sql_agent(state: AgentState) -> dict:
    schema = list_tables_schema()
    if "Belum ada tabel" in schema:
        return {"sql_query": None, "sql_result": [], "error": schema}

    feedback_note = ""
    if state.get("eval_feedback"):
        feedback_note = f"\nCatatan perbaikan sebelumnya: {state['eval_feedback']}"

    prompt = f"""Kamu adalah ahli SQL DuckDB.
Skema tabel yang tersedia:
{schema}

Pertanyaan pengguna: {state['query']}{feedback_note}

Buat SATU query SQL DuckDB yang valid dan bersifat read-only (hanya SELECT atau WITH).
Kembalikan HANYA query SQL tanpa penjelasan tambahan."""

    try:
        llm = _get_llm()
        resp = llm.invoke(prompt)
        sql_query = _clean_sql(resp.content)
        rows = run_readonly_sql(sql_query)

        sources = list(state.get("sources", []))
        if "DuckDB (CSV Internal)" not in sources:
            sources.append("DuckDB (CSV Internal)")

        return {
            "sql_query": sql_query,
            "sql_result": rows[:50],
            "sources": sources,
            "error": None,
        }
    except Exception as e:
        return {
            "sql_query": None,
            "sql_result": [],
            "error": f"SQL Agent Error: {str(e)}",
        }