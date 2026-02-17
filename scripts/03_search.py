"""
Script 3: Recherche sémantique interactive
Permet d'effectuer des recherches sémantiques sur les reviews Amazon
"""
import os
import psycopg2
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
from sympy import Le
from torch import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import statistics
import numpy as np


load_dotenv()

# Configuration
DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "semantic_reviews"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5434"),
}

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
TOP_K = 5

def normalize(v):
    v = np.array(v, dtype=np.float32)
    n = np.linalg.norm(v)
    return (v / n).tolist() if n > 0 else v.tolist()

def semantic_search(query, model, conn, top_k=TOP_K):
    """Effectue une recherche sémantique"""
    
    # 1) Encoder la requête
    q_emb = model.encode([query])[0].tolist()
    q_emb = normalize(q_emb)
    
    # 2) Recherche par similarité vectorielle (distance L2)
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 
                id, 
                rating, 
                brand, 
                price,
                left(review_text, 200) AS snippet,
                (embedding <=> %s::vector) AS distance
            FROM reviews
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (q_emb, q_emb, top_k),
        )
        
        results = cur.fetchall()
    
    return results


def display_results(query, results):
    """Affiche les résultats de manière formatée"""
    
    print(f"\n{'='*80}")
    print(f"🔍 Résultats pour: \"{query}\"")
    print(f"{'='*80}\n")
    
    if not results:
        print("❌ Aucun résultat trouvé")
        return
    
    for i, (rid, rating, brand, price, snippet, dist) in enumerate(results, 1):
        print(f"📄 Résultat #{i}")
        print(f"   ID: {rid}")
        print(f"   ⭐ Rating: {rating}/5")
        print(f"   🏷️  Brand: {brand}")
        print(f"   💰 Price: ${price:.2f}" if price else "   💰 Price: N/A")
        print(f"   📏 Distance: {dist:.4f}")
        print(f"   📝 Review: {snippet}...")
        print()


def keyword_search(query, conn, top_k=TOP_K):
    """Recherche lexicale classique (pour comparaison)"""
    
    with conn.cursor() as cur:
        # Recherche par LIKE (basique)
        cur.execute(
            """
            SELECT 
                id, 
                rating, 
                brand, 
                price,
                left(review_text, 200) AS snippet
            FROM reviews
            WHERE review_text ILIKE %s
            LIMIT %s;
            """,
            (f"%{query}%", top_k),
        )
        
        results = cur.fetchall()
    
    return results


def tfidf_search(query, documents, top_k=5):
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(documents)
    query_vec = vectorizer.transform([query])
    similarities = cosine_similarity(query_vec, tfidf_matrix)
    # Retourner top-k

def evaluate_search_quality(queries, relevant_docs, model, conn, k=5):
    """
    Calcule Precision@K, Recall@K et F1-score moyen
    """
    precision_scores = []
    recall_scores = []

    for query, relevant_ids in zip(queries, relevant_docs):
        results = semantic_search(query, model, conn, top_k=k)
        retrieved_ids = [r[0] for r in results]  # r[0] = id

        p = statistics.precision_at_k(retrieved_ids, relevant_ids, k)
        r = statistics.recall_at_k(retrieved_ids, relevant_ids, k)

        precision_scores.append(p)
        recall_scores.append(r)

    avg_p = statistics.mean(precision_scores)
    avg_r = statistics.mean(recall_scores)

    f1 = 0.0
    if avg_p + avg_r > 0:
        f1 = 2 * (avg_p * avg_r) / (avg_p + avg_r)

    return {
        "precision@k": avg_p,
        "recall@k": avg_r,
        "f1-score": f1
    }
#### Exemple d’utilisation
# queries = [
#     "good battery life",
#     "camera quality"
# ]

# relevant_docs = [
#     {12, 45, 98},
#     {7, 33, 102}
# ]

# scores = evaluate_search_quality(
#     queries,
#     relevant_docs,
#     model,
#     conn,
#     k=5
# )

# print(scores)
# RAPPORT: Le calcul de Precision@K et Recall@K nécessite un jeu de données annoté, ce qui n’est pas disponible pour le dataset utilisé. Nous avons donc réalisé une évaluation contrôlée sur un sous-ensemble de requêtes, avec une annotation manuelle des documents pertinents, afin d’obtenir une estimation indicative des performances

def main():
    """Interface interactive de recherche"""
    
    # 1) Connexion à la base
    print("🔌 Connexion à PostgreSQL...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Connexion réussie\n")
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        print("\nVérifiez que:")
        print("1. Docker est lancé: docker-compose up -d")
        print("2. Les données sont insérées: python 02_embeddings.py")
        return
    
    # Vérifier que la table contient des données
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM reviews;")
        count = cur.fetchone()[0]
        
        if count == 0:
            print("❌ La table 'reviews' est vide!")
            print("Exécutez d'abord: python 02_embeddings.py")
            return
        
        print(f"📊 Base de données: {count} reviews disponibles\n")
    
    # 2) Charger le modèle
    print(f"🧠 Chargement du modèle: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)
    print("✅ Modèle chargé\n")
    
    # 3) Boucle de recherche interactive
    print("="*80)
    print("🔍 RECHERCHE SÉMANTIQUE - Amazon Phone Reviews")
    print("="*80)
    print("\nExemples de requêtes:")
    print("  • 'good battery life'")
    print("  • 'camera quality'")
    print("  • 'overheating issues'")
    print("  • 'fast performance'")
    print("  • 'screen broke easily'")
    print("\nCommandes spéciales:")
    print("  • 'compare: <votre requête>' - Compare recherche sémantique vs lexicale")
    print("  • 'quit' ou 'exit' - Quitter")
    print("="*80)
    
    while True:
        print("\n" + "-"*80)
        query = input("➡️  Votre requête: ").strip()
        
        if not query:
            print("⚠️  Requête vide, réessayez")
            continue
        
        if query.lower() in ['quit', 'exit', 'q']:
            print("\n👋 Au revoir!")
            break
        
        # Mode comparaison
        if query.lower().startswith("compare:"):
            query = query[8:].strip()
            
            print("\n📊 MODE COMPARAISON")
            
            # Recherche sémantique
            print("\n[1] RECHERCHE SÉMANTIQUE (Embeddings + Distance vectorielle)")
            semantic_results = semantic_search(query, model, conn, top_k=3)
            display_results(query, semantic_results)
            
            # Recherche lexicale
            print("\n[2] RECHERCHE LEXICALE (LIKE / Mots-clés exacts)")
            keyword_results = keyword_search(query, conn, top_k=3)
            if keyword_results:
                print(f"\n{'='*80}")
                print(f"🔍 Résultats lexicaux pour: \"{query}\"")
                print(f"{'='*80}\n")
                for i, (rid, rating, brand, price, snippet) in enumerate(keyword_results, 1):
                    print(f"📄 Résultat #{i}")
                    print(f"   ID: {rid} | ⭐ {rating}/5 | 🏷️ {brand}")
                    print(f"   📝 {snippet}...\n")
            else:
                print("\n❌ Aucun résultat avec recherche lexicale")
                print("💡 La recherche sémantique trouve des résultats par sens, pas par mots exacts!")
        
        # Mode recherche normale
        else:
            results = semantic_search(query, model, conn)
            display_results(query, results)
    
    conn.close()


if __name__ == "__main__":
    main()