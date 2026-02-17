-- =========================================
-- Semantic Search - PostgreSQL + pgvector
-- Schema Definition
-- =========================================

-- Activer l'extension pgvector (obligatoire pour les vecteurs)
CREATE EXTENSION IF NOT EXISTS vector;

-- Table principale des reviews
CREATE TABLE IF NOT EXISTS reviews (
    id SERIAL PRIMARY KEY,
    review_text TEXT NOT NULL,
    rating INT,
    product_name TEXT,
    brand TEXT,
    price DOUBLE PRECISION,
    review_votes INT,
    embedding VECTOR(384)  -- 384 dimensions pour all-MiniLM-L6-v2
);

-- NOTE: Créer l'index APRÈS avoir inséré les données
-- L'index IVFFlat nécessite des données pour l'entraînement des clusters

-- Pour créer l'index après insertion, exécuter:
-- CREATE INDEX idx_reviews_embedding
-- ON reviews
-- USING ivfflat (embedding vector_cosine_ops)
-- WITH (lists = 100);

-- Alternative: index HNSW (généralement plus rapide, disponible dans pgvector récent)
-- CREATE INDEX idx_reviews_embedding
-- ON reviews
-- USING hnsw (embedding vector_cosine_ops);