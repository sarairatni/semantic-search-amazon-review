import psycopg2
import os
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()
DB_CONFIG = dict(
    dbname=os.getenv("DB_NAME", "semantic_reviews"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", "postgres"),
    host=os.getenv("DB_HOST", "localhost"),
    port=os.getenv("DB_PORT", "5432"),
)

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
TOP_K = 5

def main():
    model = SentenceTransformer(MODEL_NAME)

    print("\n=== Semantic Search (Amazon Phone Reviews) ===")
    print("Entrez votre requête (exemples : "
          "'good battery life', 'camera quality', 'overheating issues', 'fast performance')\n")

    query = input("➡️  Votre requête : ").strip()
    if not query:
        print("❌ Requête vide. Relancez et entrez une phrase.")
        return

    q_emb = model.encode([query])[0].tolist()

    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, rating, brand, price,
               left(review_text, 180) AS snippet,
               (embedding <-> %s::vector) AS distance
        FROM reviews
        ORDER BY embedding <-> %s::vector
        LIMIT %s;
        """,
        (q_emb, q_emb, TOP_K),
    )

    rows = cur.fetchall()
    print(f"\n✅ Top {TOP_K} résultats pour : \"{query}\"")
    for (rid, rating, brand, price, snippet, dist) in rows:
        print("\n----------------------------------------")
        print(f"ID: {rid} | Rating: {rating} | Brand: {brand} | Price: {price} | Dist: {dist:.4f}")
        print(f"Review: {snippet}...")

    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
