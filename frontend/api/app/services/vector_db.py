import os
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict
from pypdf import PdfReader
from langchain_google_genai import GoogleGenerativeAIEmbeddings

DATABASE_URL = os.getenv("DATABASE_URL")


def get_conn():
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL belum dikonfigurasi.")
    return psycopg2.connect(DATABASE_URL)


def ensure_table():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS document_chunks (
                    id TEXT PRIMARY KEY,
                    source TEXT,
                    page INT,
                    content TEXT,
                    embedding vector(3072)
                );
                """
            )
        conn.commit()


def get_embedder():
    api_key = os.getenv("GEMINI_API_KEY")
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=api_key,
    )


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> List[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return [c.strip() for c in chunks if c.strip()]


def ingest_pdf(file_path: str, filename: str) -> Dict:
    ensure_table()
    reader = PdfReader(file_path)
    embedder = get_embedder()

    all_chunks = []
    metadatas = []
    ids = []

    for page_idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for c_idx, chunk in enumerate(chunk_text(text)):
            all_chunks.append(chunk)
            metadatas.append((filename, page_idx))
            ids.append(f"{filename}_p{page_idx}_c{c_idx}")

    if not all_chunks:
        return {"filename": filename, "chunks": 0}

    embeddings = embedder.embed_documents(all_chunks)

    with get_conn() as conn:
        with conn.cursor() as cur:
            for cid, (src, page), content, emb in zip(ids, metadatas, all_chunks, embeddings):
                emb_str = "[" + ",".join(map(str, emb)) + "]"
                cur.execute(
                    """
                    INSERT INTO document_chunks (id, source, page, content, embedding)
                    VALUES (%s, %s, %s, %s, %s::vector)
                    ON CONFLICT (id) DO UPDATE SET
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding;
                    """,
                    (cid, src, page, content, emb_str),
                )
        conn.commit()

    return {"filename": filename, "pages": len(reader.pages), "chunks": len(all_chunks)}


def search_docs(query: str, top_k: int = 4) -> List[Dict]:
    if not DATABASE_URL:
        return []
    try:
        ensure_table()
        embedder = get_embedder()
        q_emb = embedder.embed_query(query)
        emb_str = "[" + ",".join(map(str, q_emb)) + "]"

        with get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT content, source, page
                    FROM document_chunks
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (emb_str, top_k),
                )
                rows = cur.fetchall()
        return [dict(r) for r in rows]
    except Exception:
        return []