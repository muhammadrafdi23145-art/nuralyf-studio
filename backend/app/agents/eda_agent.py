import pandas as pd
from app.state import AgentState
from app.services.duckdb_svc import get_conn, list_tables_schema

def run_eda_agent(state: AgentState) -> dict:
    schema = list_tables_schema()
    if "Belum ada tabel" in schema:
        return {"eda_summary": "Belum ada tabel CSV yang dapat dianalisis.", "error": schema}

    try:
        conn = get_conn()
        tables = [row[0] for row in conn.execute("SHOW TABLES").fetchall()]
        if not tables:
            return {"eda_summary": "Belum ada tabel di DuckDB."}

        # Pilih tabel yang disebutkan di query, atau ambil tabel pertama
        q_lower = state["query"].lower()
        target_table = next((t for t in tables if t.lower() in q_lower), tables[0])

        df = conn.execute(f'SELECT * FROM "{target_table}"').fetchdf()

        # Ringkasan EDA
        info_lines = [
            f"Tabel: `{target_table}`",
            f"Ukuran data: {df.shape[0]} baris x {df.shape[1]} kolom",
            f"Kolom: {', '.join(df.columns.tolist())}",
        ]

        # Cek missing values
        missing = df.isnull().sum()
        missing = missing[missing > 0]
        if not missing.empty:
            info_lines.append(f"Missing values:\n{missing.to_string()}")
        else:
            info_lines.append("Missing values: Tidak ada (0)")

        # Statistik numerik
        num_df = df.select_dtypes(include="number")
        if not num_df.empty:
            stats = num_df.describe().round(3).to_string()
            info_lines.append(f"Statistik Numerik:\n{stats}")

        # Statistik kategorikal (top value per kolom)
        cat_df = df.select_dtypes(exclude="number")
        if not cat_df.empty:
            cat_summary = []
            for col in cat_df.columns[:6]:
                vc = df[col].value_counts().head(3).to_dict()
                cat_summary.append(f"- {col} ({df[col].nunique()} unik): {vc}")
            info_lines.append("Ringkasan Kategorikal (Top 3):\n" + "\n".join(cat_summary))

        sources = list(state.get("sources", []))
        src_label = f"Python EDA ({target_table})"
        if src_label not in sources:
            sources.append(src_label)

        return {
            "eda_summary": "\n\n".join(info_lines),
            "sources": sources,
            "error": None,
        }
    except Exception as e:
        return {"eda_summary": None, "error": f"EDA Agent Error: {str(e)}"}