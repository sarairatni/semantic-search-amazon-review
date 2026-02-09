import time
import os
import pandas as pd
import sqlite3
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv
import json

load_dotenv()

CSV_PATH = "data/reviews_sample.csv"
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")   # 384 dimensions
BATCH_SIZE = 64

DB_CONFIG = dict(
    dbname=os.getenv("DB_NAME", "semantic_reviews"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", "postgres"),
    host=os.getenv("DB_HOST", "localhost"),
    port=os.getenv("DB_PORT", "5432"),
)

def ensure_table(conn):
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
              id SERIAL PRIMARY KEY,
              review_text TEXT NOT NULL,
              rating INT,
              product_name TEXT,
              brand TEXT,
              price DOUBLE PRECISION,
              review_votes INT,
              embedding VECTOR(384)
            );
        """)
        conn.commit()

def main():
    df = pd.read_csv(CSV_PATH)

    # Nettoyage minimal + types
    df = df.dropna(subset=["Reviews"])
    df["Reviews"] = df["Reviews"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df["Brand Name"] = df["Brand Name"].fillna("Unknown")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["Review Votes"] = pd.to_numeric(df["Review Votes"], errors="coerce").fillna(0).astype(int)
    df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce").fillna(0).astype(int)

    texts = df["Reviews"].tolist()

    print("🔄 Loading model:", MODEL_NAME)
    model = SentenceTransformer(MODEL_NAME)

    print("🧠 Encoding reviews...")
    t0 = time.time()
    embeddings = model.encode(texts, batch_size=BATCH_SIZE, show_progress_bar=True)
    print(f"✅ Embeddings done in {time.time()-t0:.1f}s | dims={len(embeddings[0])}")

    print("🔌 Connecting to PostgreSQL...")
    conn = psycopg2.connect(**DB_CONFIG)
    ensure_table(conn)

    # Préparer lignes à insérer
    rows = []
    for i in range(len(df)):
        rows.append((
            df.loc[i, "Reviews"],
            int(df.loc[i, "Rating"]) if pd.notna(df.loc[i, "Rating"]) else None,
            df.loc[i, "Product Name"],
            df.loc[i, "Brand Name"],
            float(df.loc[i, "Price"]) if pd.notna(df.loc[i, "Price"]) else None,
            int(df.loc[i, "Review Votes"]) if pd.notna(df.loc[i, "Review Votes"]) else 0,
            embeddings[i].tolist(),   # pgvector acceptera liste -> vector
        ))

    print("📥 Inserting into DB...")
    with conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO reviews (review_text, rating, product_name, brand, price, review_votes, embedding)
            VALUES %s
            """,
            rows,
            page_size=1000
        )
    conn.commit()

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM reviews;")
        print("✅ Rows in DB:", cur.fetchone()[0])

    conn.close()
    print("🎉 Done.")

if __name__ == "__main__":
    main()
