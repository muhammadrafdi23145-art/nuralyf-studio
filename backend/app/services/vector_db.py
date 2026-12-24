import os
from pathlib import Path
from typing import List, Dict
from pypdf import PdfReader
import chromadb
from langchain_google_genai import GoogleGenerativeAIEmbeddings

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
CHROMA_DIR = str(DATA_DIR / "chroma_db")

def get_collection():
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    return client.get_or_create_collection(name="omni_internal_docs")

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
    reader = PdfReader(file_path)
    embedder = get_embedder()
    col = get_collection()

    all_chunks = []
    metadatas = []
    ids = []

    for page_idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for c_idx, chunk in enumerate(chunk_text(text)):
            all_chunks.append(chunk)
            metadatas.append({"source": filename, "page": page_idx})
            ids.append(f"{filename}_p{page_idx}_c{c_idx}")

    if not all_chunks:
        return {"filename": filename, "chunks": 0}

    embeddings = embedder.embed_documents(all_chunks)
    col.upsert(ids=ids, documents=all_chunks, embeddings=embeddings, metadatas=metadatas)
    return {"filename": filename, "pages": len(reader.pages), "chunks": len(all_chunks)}

def search_docs(query: str, top_k: int = 4) -> List[Dict]:
    col = get_collection()
    if col.count() == 0:
        return []
    embedder = get_embedder()
    q_emb = embedder.embed_query(query)
    res = col.query(query_embeddings=[q_emb], n_results=top_k)

    results = []
    for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
        results.append({
            "content": doc,
            "source": meta.get("source"),
            "page": meta.get("page"),
        })
    return results