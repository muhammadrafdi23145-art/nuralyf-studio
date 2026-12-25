import duckdb
import os
import re
from pathlib import Path
from typing import List, Dict, Any

# Di Vercel Serverless, hanya /tmp yang bisa ditulis (writable)
if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
    DATA_DIR = Path("/tmp/nuralyf_data")
else:
    DATA_DIR = Path(__file__).resolve().parents[2] / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = str(DATA_DIR / "omni_data.duckdb")


def get_conn():
    return duckdb.connect(DB_PATH)


def sanitize_table_name(filename: str) -> str:
    name = Path(filename).stem.lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    return f"tbl_{name}" if name and name[0].isdigit() else (name or "uploaded_data")


def load_csv_to_duckdb(file_path: str, filename: str) -> Dict[str, Any]:
    table_name = sanitize_table_name(filename)
    con = get_conn()
    try:
        con.execute(
            f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_csv_auto(?)",
            [file_path],
        )
        row_count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        columns = con.execute(f"DESCRIBE {table_name}").fetchall()
        schema = [{"column": c[0], "type": c[1]} for c in columns]
        return {"table_name": table_name, "rows": row_count, "schema": schema}
    finally:
        con.close()


def list_tables_schema() -> str:
    con = get_conn()
    try:
        tables = con.execute("SHOW TABLES").fetchall()
        if not tables:
            return "Belum ada tabel CSV yang diunggah."
        info = []
        for (tname,) in tables:
            cols = con.execute(f"DESCRIBE {tname}").fetchall()
            col_str = ", ".join([f"{c[0]} ({c[1]})" for c in cols])
            info.append(f"- {tname}: {col_str}")
        return "\n".join(info)
    finally:
        con.close()


def run_readonly_sql(query: str) -> List[Dict[str, Any]]:
    cleaned = query.strip().rstrip(";")
    upper = cleaned.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Keamanan: hanya query SELECT/WITH yang diizinkan.")
    forbidden = ["DROP ", "DELETE ", "UPDATE ", "INSERT ", "ALTER ", "TRUNCATE "]
    if any(k in upper for k in forbidden):
        raise ValueError("Keamanan: query mengandung perintah modifikasi data yang dilarang.")

    con = get_conn()
    try:
        rel = con.execute(cleaned)
        cols = [d[0] for d in rel.description]
        rows = rel.fetchall()
        return [dict(zip(cols, r)) for r in rows]
    finally:
        con.close()