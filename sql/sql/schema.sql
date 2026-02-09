-- =========================================
-- Semantic Search - PostgreSQL + pgvector
-- =========================================

-- Activer l’extension pgvector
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
    embedding VECTOR(384)
);

-- Index vectoriel pour accélérer la recherche sémantique
-- (distance euclidienne L2)
CREATE INDEX IF NOT EXISTS idx_reviews_embedding
ON reviews
USING ivfflat (embedding vector_l2_ops)
WITH (lists = 100);
