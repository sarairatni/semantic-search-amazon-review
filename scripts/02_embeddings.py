"""
Script 2: Génération des embeddings et insertion dans PostgreSQL
Encode les reviews en vecteurs et les stocke dans la base de données
"""
import time
import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# Configuration
CSV_PATH = "data/reviews_sample.csv"
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")  # 384 dimensions
BATCH_SIZE = 64

DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "semantic_reviews"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5434"),  # Port du docker-compose
}


def ensure_table(conn):
    """Créer la table et l'extension si elles n'existent pas"""
    with conn.cursor() as cur:
        # Activer pgvector
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        
        # Créer la table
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
    print("✅ Table 'reviews' vérifiée/créée")


def create_index(conn):
    """Créer l'index vectoriel APRÈS insertion des données"""
    with conn.cursor() as cur:
        # Vérifier si l'index existe déjà
        cur.execute("""
            SELECT indexname FROM pg_indexes 
            WHERE tablename = 'reviews' AND indexname = 'idx_reviews_embedding';
        """)
        
        if cur.fetchone():
            print("ℹ️  Index vectoriel existe déjà")
            return
        
        print("🔧 Création de l'index vectoriel (peut prendre quelques minutes)...")
        t0 = time.time()
        
        # IVFFlat index (bon compromis vitesse/précision)
        cur.execute("""
            CREATE INDEX idx_reviews_embedding
            ON reviews
            USING ivfflat (embedding vector_l2_ops)
            WITH (lists = 100);
        """)
        conn.commit()
        
        print(f"✅ Index créé en {time.time()-t0:.1f}s")


def main():
    """Pipeline complet: chargement → embeddings → insertion → indexation"""
    
    # 1) Vérifier que le CSV existe
    if not os.path.exists(CSV_PATH):
        print(f"❌ Erreur: {CSV_PATH} introuvable!")
        print("Exécutez d'abord 01_preprocess.py")
        return
    
    # 2) Charger et nettoyer les données
    print("📖 Chargement du CSV...")
    df = pd.read_csv(CSV_PATH)
    
    df = df.dropna(subset=["Reviews"])
    df["Reviews"] = df["Reviews"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df["Brand Name"] = df["Brand Name"].fillna("Unknown")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["Review Votes"] = pd.to_numeric(df["Review Votes"], errors="coerce").fillna(0).astype(int)
    df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce").fillna(0).astype(int)
    
    texts = df["Reviews"].tolist()
    print(f"   {len(texts)} reviews chargées")
    
    # 3) Générer les embeddings
    print(f"\n🧠 Chargement du modèle: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)
    
    print("🔄 Génération des embeddings...")
    t0 = time.time()
    embeddings = model.encode(texts, batch_size=BATCH_SIZE, show_progress_bar=True)
    print(f"✅ Embeddings générés en {time.time()-t0:.1f}s")
    print(f"   Dimensions: {embeddings.shape}")
    
    # 4) Connexion PostgreSQL
    print(f"\n🔌 Connexion à PostgreSQL ({DB_CONFIG['host']}:{DB_CONFIG['port']})...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Connexion réussie")
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        print("\nVérifiez que:")
        print("1. Docker est lancé: docker-compose up -d")
        print("2. Le port est correct dans .env (5434 par défaut)")
        return
    
    # 5) Créer la table
    ensure_table(conn)
    
    # 6) Préparer les données pour insertion
    print("\n📦 Préparation des données...")
    rows = []
    for i in range(len(df)):
        rows.append((
            df.loc[i, "Reviews"],
            int(df.loc[i, "Rating"]) if pd.notna(df.loc[i, "Rating"]) else None,
            df.loc[i, "Product Name"],
            df.loc[i, "Brand Name"],
            float(df.loc[i, "Price"]) if pd.notna(df.loc[i, "Price"]) else None,
            int(df.loc[i, "Review Votes"]) if pd.notna(df.loc[i, "Review Votes"]) else 0,
            embeddings[i].tolist(),
        ))
    
    # 7) Insertion dans la base
    print("📥 Insertion dans PostgreSQL...")
    t0 = time.time()
    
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
    
    print(f"✅ Insertion terminée en {time.time()-t0:.1f}s")
    
    # 8) Vérification
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM reviews;")
        count = cur.fetchone()[0]
        print(f"   Total de reviews dans la DB: {count}")
    
    # 9) Créer l'index vectoriel
    create_index(conn)
    
    conn.close()
    print("\n🎉 Pipeline terminé avec succès!")
    print("\nVous pouvez maintenant lancer: python 03_search.py")


if __name__ == "__main__":
    main()