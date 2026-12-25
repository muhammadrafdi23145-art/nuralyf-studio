import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

app = FastAPI(title="Nuralyf Studio API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Nanti bisa diperketat ke domain Vercel kamu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL")


def get_db():
    if not DATABASE_URL:
        raise HTTPException(
            status_code=500, detail="DATABASE_URL belum dikonfigurasi di environment."
        )
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


class ChatMessage(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    query: str
    history: Optional[List[ChatMessage]] = []


@app.get("/v1/health")
def health_check():
    """Cek status API dan koneksi ke Neon Postgres."""
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 AS ok;")
                cur.fetchone()
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@app.get("/v1/data/tables")
def get_tables():
    """Mengambil daftar skema dataset yang terdaftar di Neon Postgres."""
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT table_name, columns_schema, row_count
                    FROM uploaded_datasets
                    ORDER BY created_at DESC;
                    """
                )
                rows = cur.fetchall()
        if not rows:
            return {"schema": "Belum ada tabel CSV yang diunggah."}

        lines = []
        for r in rows:
            cols = r["columns_schema"]
            col_str = json.dumps(cols) if isinstance(cols, (dict, list)) else str(cols)
            lines.append(
                f"- {r['table_name']} ({r['row_count']} baris): {col_str}"
            )
        return {"schema": "\n".join(lines)}
    except Exception as e:
        return {"schema": f"Gagal memuat skema: {str(e)}"}


@app.post("/v1/ingest/pdf")
async def ingest_pdf(file: UploadFile = File(...)):
    """Endpoint unggah PDF (siap dihubungkan ke embedding + pgvector)."""
    # TODO: Ekstrak teks PDF dengan pypdf, buat embedding Gemini, simpan ke document_chunks
    return {
        "status": "ok",
        "data": {
            "filename": file.filename,
            "chunks": 0,
        },
    }


@app.post("/v1/ingest/csv")
async def ingest_csv(file: UploadFile = File(...)):
    """Endpoint unggah CSV (siap dihubungkan ke tabel Postgres)."""
    # TODO: Parse CSV, buat tabel/simpan ke Neon, lalu catat di uploaded_datasets
    return {
        "status": "ok",
        "data": {
            "table_name": file.filename.replace(".csv", ""),
            "rows": 0,
        },
    }


@app.post("/v1/query")
async def query_agent(req: QueryRequest):
    """Endpoint utama chat yang dipanggil oleh frontend."""
    # TODO: Hubungkan ke graph LangGraph kamu di sini
    return {
        "answer": f"API Nuralyf Studio sudah terhubung di Vercel! Pertanyaanmu: {req.query}",
        "route": "rag",
        "sql_query": None,
        "sql_result": [],
        "sources": [],
        "eval_status": "verified",
        "retries": 0,
    }