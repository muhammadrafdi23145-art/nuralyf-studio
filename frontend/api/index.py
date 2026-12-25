import os
import sys
import time
import shutil
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

# Pastikan folder api/ masuk ke sys.path agar `from app...` terbaca di Vercel
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from app.services.duckdb_svc import load_csv_to_duckdb, list_tables_schema, run_readonly_sql
from app.services.vector_db import ingest_pdf, search_docs
from app.services.telemetry import send_telemetry
from app.graph import omni_graph

# Di Vercel Serverless, hanya /tmp yang bisa ditulis (writable)
TMP_DIR = Path("/tmp/nuralyf_data")
TMP_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Nuralyf Studio API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    query: str
    history: list[dict] = []


@app.get("/v1/health")
def health():
    return {"status": "ok", "service": "nuralyf-studio-api"}


@app.post("/v1/ingest/csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Hanya file .csv yang diizinkan.")
    save_path = TMP_DIR / file.filename
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    result = load_csv_to_duckdb(str(save_path), file.filename)
    return {"status": "ok", "data": result}


@app.post("/v1/ingest/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Hanya file .pdf yang diizinkan.")
    save_path = TMP_DIR / file.filename
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    result = ingest_pdf(str(save_path), file.filename)
    return {"status": "ok", "data": result}


@app.get("/v1/data/tables")
def get_tables():
    try:
        return {"schema": list_tables_schema()}
    except Exception as e:
        return {"schema": f"Gagal memuat skema: {str(e)}"}


@app.post("/v1/test/search-rag")
def test_rag(req: QueryRequest):
    return {"results": search_docs(req.query)}


@app.post("/v1/test/sql")
def test_sql(req: QueryRequest):
    try:
        return {"rows": run_readonly_sql(req.query)}
    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/v1/query")
def run_query(req: QueryRequest, background_tasks: BackgroundTasks):
    start_time = time.perf_counter()
    initial_state = {
        "query": req.query,
        "route": None,
        "rag_context": None,
        "sql_query": None,
        "sql_result": None,
        "eval_status": None,
        "eval_feedback": None,
        "retry_count": 0,
        "max_retries": int(os.getenv("MAX_RETRIES", 2)),
        "final_answer": None,
        "sources": [],
        "error": None,
        "eda_summary": None,
        "web_context": None,
        "chat_history": req.history[-6:],
    }
    try:
        result = omni_graph.invoke(initial_state)
        latency_ms = (time.perf_counter() - start_time) * 1000
        answer = result.get("final_answer") or ""
        route = result.get("route") or "unknown"

        background_tasks.add_task(
            send_telemetry,
            query=req.query,
            response=answer,
            latency_ms=latency_ms,
            route=route,
            status_code=200,
            error_stack=result.get("error"),
            fallback_triggered=result.get("retry_count", 0) > 0,
        )

        return {
            "answer": answer,
            "route": route,
            "sql_query": result.get("sql_query"),
            "sql_result": result.get("sql_result") or [],
            "sources": result.get("sources", []),
            "eval_status": result.get("eval_status"),
            "retries": result.get("retry_count"),
        }
    except Exception as e:
        latency_ms = (time.perf_counter() - start_time) * 1000
        background_tasks.add_task(
            send_telemetry,
            query=req.query,
            response="",
            latency_ms=latency_ms,
            route="error",
            status_code=500,
            error_stack=str(e),
        )
        raise HTTPException(500, str(e))