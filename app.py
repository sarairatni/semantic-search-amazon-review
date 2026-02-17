"""
Flask Backend API pour la recherche sémantique
Expose les endpoints pour l'interface web
"""
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import numpy as np

load_dotenv()

app = Flask(__name__)
CORS(app)  # Permettre les requêtes cross-origin

# Configuration
DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "semantic_reviews"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5434"),
}

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")

# Charger le modèle au démarrage
print("🧠 Chargement du modèle...")
model = SentenceTransformer(MODEL_NAME)
print("✅ Modèle chargé!")


def get_db_connection():
    """Créer une connexion à la base de données"""
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)

def normalize(v):
    v = np.array(v, dtype=np.float32)
    n = np.linalg.norm(v)
    return (v / n).tolist() if n > 0 else v.tolist()


@app.route('/')
def index():
    """Page principale"""
    return render_template('index.html')


@app.route('/api/search', methods=['POST'])
def search():
    """Endpoint de recherche sémantique"""
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        top_k = data.get('top_k', 10)
        
        if not query:
            return jsonify({'error': 'Query is required'}), 400
        
        # Encoder la requête
        q_emb = model.encode([query])[0].tolist()
        q_emb = normalize(q_emb)
        # Recherche dans la base
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute(
            """
            SELECT 
                id, 
                review_text,
                rating, 
                product_name,
                brand, 
                price,
                review_votes,
                (embedding <=> %s::vector) AS distance
            FROM reviews
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (q_emb, q_emb, top_k),
        )
        
        results = cur.fetchall()
        cur.close()
        conn.close()
        
        # Convertir en liste de dictionnaires
        items = []
        for row in results:
            items.append({
                'id': row['id'],
                'review': row['review_text'],
                'rating': row['rating'],
                'product': row['product_name'],
                'brand': row['brand'],
                'price': float(row['price']) if row['price'] else None,
                'votes': row['review_votes'],
                'distance': float(row['distance']),
                'cosine_distance': float(row['distance']),
                'similarity': max(0.0, min(1.0, 1.0 - float(row['distance'])))

            })
        
        return jsonify({
            'success': True,
            'query': query,
            'results': items,
            'count': len(items)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def stats():
    """Statistiques de la base de données"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Nombre total de reviews
        cur.execute("SELECT COUNT(*) as total FROM reviews;")
        total = cur.fetchone()['total']
        
        # Distribution des ratings
        cur.execute("""
            SELECT rating, COUNT(*) as count 
            FROM reviews 
            GROUP BY rating 
            ORDER BY rating DESC;
        """)
        ratings = cur.fetchall()
        
        # Top marques
        cur.execute("""
            SELECT brand, COUNT(*) as count 
            FROM reviews 
            WHERE brand IS NOT NULL AND brand != 'Unknown'
            GROUP BY brand 
            ORDER BY count DESC 
            LIMIT 10;
        """)
        brands = cur.fetchall()
        
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'total_reviews': total,
            'ratings_distribution': [dict(r) for r in ratings],
            'top_brands': [dict(b) for b in brands]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/random', methods=['GET'])
def random_reviews():
    """Récupérer des reviews aléatoires pour affichage initial"""
    try:
        limit = request.args.get('limit', 10, type=int)
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute(
            """
            SELECT 
                id, 
                review_text,
                rating, 
                product_name,
                brand, 
                price,
                review_votes
            FROM reviews
            ORDER BY RANDOM()
            LIMIT %s;
            """,
            (limit,)
        )
        
        results = cur.fetchall()
        cur.close()
        conn.close()
        
        items = []
        for row in results:
            items.append({
                'id': row['id'],
                'review': row['review_text'],
                'rating': row['rating'],
                'product': row['product_name'],
                'brand': row['brand'],
                'price': float(row['price']) if row['price'] else None,
                'votes': row['review_votes']
            })
        
        return jsonify({
            'success': True,
            'results': items,
            'count': len(items)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("\n🚀 Démarrage du serveur Flask...")
    print("📍 Interface disponible sur: http://localhost:5000")
    print("🔍 API endpoint: http://localhost:5000/api/search")
    app.run(debug=True, host='0.0.0.0', port=5000)