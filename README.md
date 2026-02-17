# 🔍 Moteur de Recherche Sémantique — PostgreSQL + pgvector

> Implémentation d'un système de recherche par similarité vectorielle sur des avis Amazon  
> **Module : Bases de Données Avancées** — École Nationale Supérieure d'Informatique (ESI)  
> **Filière :** SIT1 | **Année :** 2025–2026

---

## 📋 Table des matières

- [Description](#-description)
- [Architecture](#-architecture)
- [Structure du projet](#-structure-du-projet)
- [Prérequis](#-prérequis)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Utilisation](#-utilisation)
- [Scripts détaillés](#-scripts-détaillés)
- [Base de données](#-base-de-données)
- [Performances](#-performances)
- [Technologies utilisées](#-technologies-utilisées)

---

## 📖 Description

Ce projet implémente un **moteur de recherche sémantique** capable de comprendre le **sens** des requêtes, et non uniquement les mots-clés exacts.

### Problème résolu

| Approche                 | Requête               | Résultat                                       |
| ------------------------ | --------------------- | ---------------------------------------------- |
| ❌ Lexicale (ILIKE)      | `"good battery life"` | 0 résultat                                     |
| ✅ Sémantique (pgvector) | `"good battery life"` | `"lasts all day"`, `"excellent autonomy"`, ... |

### Principe

Les reviews textuelles sont transformées en **vecteurs de dimension 384** via le modèle `paraphrase-multilingual-MiniLM-L12-v2`. Ces vecteurs sont stockés dans **PostgreSQL** via l'extension **pgvector**, puis indexés avec un index **IVFFlat** pour des recherches rapides par similarité cosinus.

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         PIPELINE COMPLET                             │
│                                                                      │
│  CSV brut  ──►  Prétraitement  ──►  Embeddings  ──►  PostgreSQL      │
│              01_preprocess.py    02_embeddings.py   + pgvector       │
│                                                          │           │
│                                                          ▼           │
│  Utilisateur ◄── Interface Web ◄── Flask API ◄── Recherche cosinus   │
│                  index.html        app.py          03_search.py      │
└──────────────────────────────────────────────────────────────────────┘
```

### Flux opérationnel

```
1. Requête utilisateur (langage naturel)
        │
        ▼
2. Encodage → vecteur 384D (Sentence-BERT)
        │
        ▼
3. Requête SQL : ORDER BY embedding <=> query_vector
        │
        ▼
4. Index IVFFlat explore ~100 vecteurs (au lieu de 10,000)
        │
        ▼
5. Top-K résultats retournés et affichés
```

---

## 📁 Structure du projet

```
SEMANTIC-SEARCH-REVIEWS/
│
├── 📂 data/
│   ├── amazon_reviews.csv          # Dataset brut Kaggle (à télécharger)
│   └── reviews_sample.csv          # Échantillon nettoyé (généré par 01)
│
├── 📂 scripts/
│   ├── 01_preprocess.py            # Nettoyage et échantillonnage du dataset
│   ├── 02_embeddings.py            # Génération embeddings + insertion PostgreSQL
│   ├── 03_search.py                # Recherche sémantique (console)
│   ├── 04_benchmark.py             # Benchmark performances (avec/sans index)
│   └── 05_lexical_search.py        # Recherche lexicale traditionnelle (ILIKE)
│
├── 📂 sql/
│   └── schema.sql                  # Schéma SQL de la table reviews
│
├── 📂 static/
│   ├── app.js                      # Logique frontend JavaScript
│   └── style.css                   # Styles de l'interface
│
├── 📂 templates/
│   └── index.html                  # Interface web Flask
│
├── 📂 .venv/                       # Environnement virtuel Python
│
├── ⚙️  .env                         # Variables d'environnement (non commité)
├── 🐳  docker-compose.yml           # Configuration PostgreSQL + pgvector
├── 🐍  app.py                       # Serveur Flask (API REST)
├── 📋  requirements.txt             # Dépendances Python
├── 🔒  .gitignore
└── 📖  README.md
```

---

## ✅ Prérequis

| Outil          | Version | Rôle                    |
| -------------- | ------- | ----------------------- |
| Python         | ≥ 3.9   | Langage principal       |
| Docker Desktop | ≥ 20.x  | Héberger PostgreSQL     |
| Docker Compose | ≥ 3.9   | Orchestrer les services |
| pip            | Récent  | Gérer les dépendances   |

> **Note :** Aucune installation de PostgreSQL en local n'est nécessaire, Docker s'en charge.

---

## 🚀 Installation

### Étape 1 — Cloner le projet

```bash
git clone <url-du-repo>
cd SEMANTIC-SEARCH-REVIEWS
```

### Étape 2 — Créer l'environnement virtuel

```bash
python -m venv .venv

# Activation Windows
.venv\Scripts\activate

# Activation macOS / Linux
source .venv/bin/activate
```

### Étape 3 — Installer les dépendances

```bash
pip install -r requirements.txt
```

### Étape 4 — Lancer PostgreSQL avec Docker

```bash
docker-compose up -d
```

Vérifier que le conteneur tourne :

```bash
docker-compose ps
```

Sortie attendue :

```
NAME          IMAGE                    STATUS
semantic_pg   pgvector/pgvector:pg16   Up (healthy)
```

### Étape 5 — Télécharger le dataset

1. Aller sur [Kaggle — Amazon Unlocked Mobile Reviews](https://www.kaggle.com/datasets/nehasontakke/amazon-unlocked-mobilecsv)
2. Télécharger `amazon_reviews.csv`
3. Placer le fichier dans le dossier `data/`

```
data/
└── amazon_reviews.csv   ← ici
```

---

## ⚙️ Configuration

Copier le fichier `.env` et adapter si nécessaire :

```bash
cp .env.example .env   # si .env.example existe
```

Contenu du fichier `.env` :

```env
# Base de données PostgreSQL
DB_NAME=semantic_reviews
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5434

# Modèle d'embedding
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2
```

> **Port 5434** : Le conteneur Docker expose PostgreSQL sur le port `5434` de la machine hôte (mappé vers `5432` dans le conteneur), pour éviter les conflits avec une éventuelle installation locale de PostgreSQL.

---

## 🎯 Utilisation

Suivre les étapes **dans l'ordre** :

### 1️⃣ Prétraitement des données

```bash
python scripts/01_preprocess.py
```

Génère `data/reviews_sample.csv` avec 10,000 reviews nettoyées.

**Sortie attendue :**

```
📖 Chargement du dataset...
   Forme originale: (400000, 10)
   Après suppression NaN: (385000, 6)
   Après filtrage reviews courtes: (372000, 6)
✅ Prétraitement terminé!
   Fichier sauvegardé: data/reviews_sample.csv
   Nombre de reviews: 10000
📊 Statistiques:
   Rating moyens: 4.12
   Longueur moyenne: 287 caractères
```

---

### 2️⃣ Génération des embeddings et insertion

```bash
python scripts/02_embeddings.py
```

Génère les vecteurs 384D et les insère dans PostgreSQL avec l'index IVFFlat.

**Sortie attendue :**

```
Chargement du CSV...
   10000 reviews chargées
Chargement du modèle: paraphrase-multilingual-MiniLM-L12-v2
Génération des embeddings...
100%|████████████████████| 157/157 [02:15<00:00]
Embeddings générés en 135.2s
   Dimensions: (10000, 384)
Connexion à PostgreSQL (localhost:5434)...
Connexion réussie
Insertion dans PostgreSQL...
Insertion terminée en 8.4s
   Total de reviews dans la DB: 10000
Création de l'index vectoriel...
Index créé en 3.1s
Pipeline terminé avec succès!
```

> ⏱️ La génération des embeddings prend ~2-3 minutes sur CPU.

---

### 3️⃣ Recherche sémantique (console)

```bash
python scripts/03_search.py
```

Interface interactive pour tester la recherche par similarité cosinus.

---

### 4️⃣ Recherche lexicale traditionnelle (console)

```bash
python scripts/05_lexical_search.py
```

Démontre les limites de la recherche par mots-clés (ILIKE SQL).

**Options disponibles :**

```
1. Recherche personnalisée
2. Test avec requêtes prédéfinies (7 requêtes)
3. Comparer exact match vs partial match
4. Quitter
```

---

### 5️⃣ Benchmark des performances

```bash
python scripts/04_benchmark.py
```

Compare les temps de réponse avec et sans index IVFFlat.

---

### 6️⃣ Interface Web

```bash
python app.py
```

Ouvrir le navigateur sur : **http://localhost:5000**

---

## 🗄️ Base de données

### Schéma de la table `reviews`

```sql
CREATE TABLE reviews (
    id           SERIAL PRIMARY KEY,       -- Identifiant unique auto-incrémenté
    review_text  TEXT NOT NULL,            -- Texte de l'avis client
    rating       INT,                      -- Note 1-5 étoiles
    product_name TEXT,                     -- Nom du produit (smartphone)
    brand        TEXT,                     -- Marque (Apple, Samsung, Sony...)
    price        DOUBLE PRECISION,         -- Prix en dollars
    review_votes INT,                      -- Nombre de votes "utile"
    embedding    VECTOR(384)               -- Vecteur sémantique 384 dimensions
);
```

### Index vectoriel

```sql
CREATE INDEX idx_reviews_embedding
ON reviews
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

| Paramètre           | Valeur | Explication                                        |
| ------------------- | ------ | -------------------------------------------------- |
| `ivfflat`           | —      | Type d'index : partitionnement en clusters k-means |
| `vector_cosine_ops` | —      | Distance cosinus (insensible à la magnitude)       |
| `lists`             | 100    | Nombre de clusters (≈ √10,000)                     |

### Requête de recherche sémantique

```sql
SELECT
    review_text,
    rating,
    product_name,
    1 - (embedding <=> %s::vector) AS similarity
FROM reviews
ORDER BY embedding <=> %s::vector
LIMIT 5;
```

### Requête de recherche lexicale

```sql
SELECT review_text, rating, product_name
FROM reviews
WHERE review_text ILIKE '%query%'
ORDER BY rating DESC
LIMIT 5;
```

### Connexion directe à PostgreSQL (optionnel)

```bash
# Se connecter au conteneur
docker exec -it semantic_pg psql -U postgres -d semantic_reviews

# Vérifier le nombre de reviews
SELECT COUNT(*) FROM reviews;

# Vérifier les index
SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'reviews';

# Analyser une requête
EXPLAIN ANALYZE SELECT review_text
FROM reviews
ORDER BY embedding <=> '[0.1, 0.2, ...]'::vector
LIMIT 5;
```

---

## 📊 Performances

Mesures effectuées sur Intel i5-8250U, 8GB RAM, sans GPU.

### Impact de l'index IVFFlat

| Configuration             | Temps moyen | Complexité |
| ------------------------- | ----------- | ---------- |
| Sans index (scan complet) | 100–600 ms  | O(n)       |
| Avec IVFFlat              | 10–40 ms    | O(√n)      |
| **Gain**                  | **×10–15**  | —          |

### Temps par requête (avec index)

| Requête              | Temps backend |
| -------------------- | ------------- |
| "battery life"       | 42 ms         |
| "camera quality"     | 38 ms         |
| "fast performance"   | 44 ms         |
| "screen broke"       | 40 ms         |
| "overheating issues" | 39 ms         |
| **Moyenne**          | **~40 ms**    |

### Précision de l'index IVFFlat

| Index               | Précision | Cas d'usage             |
| ------------------- | --------- | ----------------------- |
| IVFFlat (lists=100) | 92–95%    | Dataset ≤ 100k vecteurs |
| HNSW                | 98–99%    | Dataset > 100k vecteurs |

---

## 🛠️ Technologies utilisées

| Technologie                               | Version | Rôle                                  |
| ----------------------------------------- | ------- | ------------------------------------- |
| **Python**                                | 3.9+    | Langage principal                     |
| **PostgreSQL**                            | 16      | Base de données relationnelle         |
| **pgvector**                              | 0.7+    | Extension vectorielle pour PostgreSQL |
| **Sentence-Transformers**                 | 5.2.0   | Génération d'embeddings               |
| **paraphrase-multilingual-MiniLM-L12-v2** | —       | Modèle NLP multilingue 384D           |
| **Flask**                                 | 3.0.0   | Serveur web API REST                  |
| **psycopg2**                              | 2.9.11  | Connecteur Python-PostgreSQL          |
| **pandas**                                | 2.3.3   | Manipulation des données              |
| **Docker Compose**                        | 3.9     | Orchestration des services            |
| **colorama**                              | 0.4.6   | Affichage coloré en console           |

---

## 🐳 Docker Compose

```yaml
version: "3.9"

services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: semantic_pg
    environment:
      POSTGRES_DB: semantic_reviews
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5434:5432" # Port hôte:port conteneur
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./sql:/sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
    driver: local
```

### Commandes Docker utiles

```bash
# Démarrer les services
docker-compose up -d

# Arrêter les services
docker-compose down

# Arrêter ET supprimer les données
docker-compose down -v

# Voir les logs PostgreSQL
docker-compose logs postgres

# Redémarrer uniquement PostgreSQL
docker-compose restart postgres
```

---

## 🔒 Fichier .gitignore

Les fichiers suivants sont exclus du dépôt Git :

```
.env                    # Variables sensibles
data/                   # Données volumineuses (CSV)
.venv/                  # Environnement virtuel
__pycache__/
*.pyc
```

---

## ⚠️ Problèmes fréquents

### Erreur de connexion PostgreSQL

```
❌ Erreur de connexion: could not connect to server
```

**Solution :**

```bash
# Vérifier que Docker tourne
docker-compose ps

# Relancer si nécessaire
docker-compose up -d

# Attendre que le healthcheck passe (healthy)
docker-compose ps  # STATUS doit afficher "Up (healthy)"
```

---

### Dataset introuvable

```
Erreur: Fichier data/amazon_reviews.csv introuvable!
```

**Solution :** Télécharger le dataset depuis [Kaggle](https://www.kaggle.com/datasets/nehasontakke/amazon-unlocked-mobilecsv) et le placer dans `data/`.

---

### Module colorama manquant

```
ModuleNotFoundError: No module named 'colorama'
```

**Solution :**

```bash
pip install colorama
```

---

### Index déjà existant

```
ℹ Index vectoriel existe déjà
```

Ce message est **normal** si `02_embeddings.py` a déjà été exécuté. L'index n'est pas recréé.

Pour forcer la recréation :

```sql
DROP INDEX idx_reviews_embedding;
-- Puis relancer 02_embeddings.py
```

---

## 👤 Auteur

**Sara Amina Iratni**  
Filière SIT1 — École Nationale Supérieure d'Informatique (ESI)  
Module : Bases de Données Avancées  
Encadrante : K. Amrouche  
Année universitaire : 2025–2026
