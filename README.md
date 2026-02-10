# Moteur de Recherche Sémantique - Amazon Reviews

Système de recherche sémantique basé sur PostgreSQL + pgvector pour analyser des avis clients Amazon.

## 🎯 Objectif du Projet

Créer un moteur de recherche intelligent qui comprend le **sens** des requêtes, pas seulement les mots-clés exacts.

**Exemple:**
- Requête: "battery dies quickly"
- Résultats: Reviews mentionnant "short battery life", "needs charging often", "poor battery performance"
- → Même si les mots exacts ne sont pas présents!

## 🏗️ Architecture

```
┌─────────────────┐
│  User Query     │
│  "good camera"  │
└────────┬────────┘
         │
         ▼
┌─────────────────────┐
│ Sentence Transformer│  ← Encode en vecteur 384D
│ (all-MiniLM-L6-v2)  │
└────────┬────────────┘
         │
         ▼
┌──────────────────────┐
│  PostgreSQL+pgvector │  ← Recherche vectorielle
│  Distance L2         │     (similarité cosinus)
└────────┬─────────────┘
         │
         ▼
┌─────────────────────┐
│  Top-K Reviews      │
│  Les plus similaires│
└─────────────────────┘
```

## 📦 Prérequis

- Python 3.8+
- Docker & Docker Compose
- 2-3 GB d'espace disque

## 🚀 Installation

### 1. Cloner le projet
```bash
git clone <votre-repo>
cd semantic-search-reviews
```

### 2. Installer les dépendances Python
```bash
pip install -r requirements.txt
```

Dépendances principales:
- `sentence-transformers` - Génération d'embeddings
- `psycopg2-binary` - Client PostgreSQL
- `pandas` - Manipulation de données
- `python-dotenv` - Variables d'environnement

### 3. Configurer les variables d'environnement
```bash
cp .env.example .env
```

Le fichier `.env` contient:
```env
DB_NAME=semantic_reviews
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5434
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### 4. Lancer PostgreSQL avec pgvector
```bash
docker-compose up -d
```

Vérifier que le conteneur tourne:
```bash
docker ps
# Devrait afficher: semantic_pg sur le port 5434
```

### 5. Télécharger le dataset
Téléchargez le dataset Amazon Phone Reviews depuis Kaggle:
- URL: https://www.kaggle.com/datasets/grikomsn/amazon-cell-phones-reviews
- Placez `amazon_reviews.csv` dans le dossier `data/`

Structure attendue:
```
semantic-search-reviews/
├── data/
│   └── amazon_reviews.csv  ← Votre dataset ici
├── 01_preprocess.py
├── 02_embeddings.py
└── 03_search.py
```

## 📊 Pipeline d'Exécution

### Étape 1: Prétraitement
```bash
python 01_preprocess.py
```

**Ce que fait ce script:**
- Charge `amazon_reviews.csv` (413,840 reviews)
- Nettoie les données (supprime NaN, normalise espaces)
- Filtre les reviews trop courtes (< 20 caractères)
- Échantillonne 10,000 reviews aléatoires
- Sauvegarde dans `data/reviews_sample.csv`

**Sortie attendue:**
```
✅ Prétraitement terminé!
   Fichier sauvegardé: data/reviews_sample.csv
   Nombre de reviews: 10000
```

### Étape 2: Génération des embeddings et insertion
```bash
python 02_embeddings.py
```

**Ce que fait ce script:**
- Charge le modèle `all-MiniLM-L6-v2` (384 dimensions)
- Encode chaque review en vecteur
- Insère dans PostgreSQL (texte + métadonnées + embedding)
- Crée un index vectoriel IVFFlat

**Durée:** ~5-10 minutes selon votre machine

**Sortie attendue:**
```
✅ Embeddings générés en 120.5s
   Dimensions: (10000, 384)
✅ Insertion terminée en 15.2s
   Total de reviews dans la DB: 10000
✅ Index créé en 8.3s
🎉 Pipeline terminé avec succès!
```

### Étape 3: Recherche interactive
```bash
python 03_search.py
```

**Interface de recherche:**
```
🔍 RECHERCHE SÉMANTIQUE - Amazon Phone Reviews
================================================================================

Exemples de requêtes:
  • 'good battery life'
  • 'camera quality'
  • 'overheating issues'

Commandes spéciales:
  • 'compare: <votre requête>' - Compare recherche sémantique vs lexicale
  • 'quit' ou 'exit' - Quitter

--------------------------------------------------------------------------------
➡️  Votre requête: good battery life
```

## 🧪 Tests et Exemples

### Recherche sémantique classique
```bash
Requête: "camera takes great photos"

Résultats:
1. "The picture quality is amazing, very clear and sharp"
2. "Love the camera on this phone, photos look professional"
3. "Best camera I've ever had on a smartphone"
```

### Mode comparaison
```bash
Requête: compare: battery dies fast

[1] RECHERCHE SÉMANTIQUE
→ Trouve: "poor battery life", "needs charging constantly", etc.

[2] RECHERCHE LEXICALE (LIKE)
→ Trouve: Seulement reviews contenant exactement "battery dies fast"
→ Souvent 0 résultats!
```

## 🔍 Comment ça marche?

### 1. Embeddings (Vecteurs)
Chaque review est convertie en un vecteur de 384 dimensions:
```python
Review: "Great phone, fast performance"
↓
[0.234, -0.891, 0.456, ..., 0.123]  # 384 nombres
```

Reviews similaires → vecteurs proches dans l'espace

### 2. Distance Vectorielle
On utilise la distance L2 (euclidienne):
```sql
SELECT * FROM reviews
ORDER BY embedding <-> query_vector  -- <-> = distance L2
LIMIT 5;
```

Plus la distance est petite, plus la review est similaire

### 3. Index IVFFlat
Accélère la recherche en divisant l'espace vectoriel en clusters:
- Sans index: O(n) - doit comparer avec toutes les reviews
- Avec index: O(√n) - compare seulement avec clusters proches

## 📈 Performances

Sur 10,000 reviews:
- **Recherche sémantique:** ~50-100ms
- **Précision:** Excellente pour trouver concepts similaires
- **Stockage:** ~15 MB (texte + vecteurs)

## 🐛 Troubleshooting

### Erreur: "Connection refused"
```bash
# Vérifier que Docker tourne
docker ps

# Relancer si nécessaire
docker-compose down
docker-compose up -d
```

### Erreur: "Module 'sentence_transformers' not found"
```bash
pip install sentence-transformers
```

### Erreur: "File amazon_reviews.csv not found"
- Téléchargez le dataset depuis Kaggle
- Placez-le dans `data/amazon_reviews.csv`

### La recherche retourne des résultats non pertinents
- Vérifiez que l'index est créé: `SELECT * FROM pg_indexes WHERE tablename='reviews';`
- Augmentez `TOP_K` pour voir plus de résultats
- Essayez des requêtes plus spécifiques

## 📝 Structure du Code

```
01_preprocess.py       # Nettoie et échantillonne les données
02_embeddings.py       # Génère les vecteurs + insert DB
03_search.py           # Interface de recherche
schema.sql             # Définition de la table PostgreSQL
docker-compose.yml     # Configuration PostgreSQL+pgvector
.env                   # Variables d'environnement
```

## 🎓 Pour le Rapport (TP4)

### Sections à inclure:

**1. Introduction**
- Problématique: Recherche par mots-clés vs recherche sémantique
- Objectifs du système

**2. État de l'art**
- Embeddings (Word2Vec, BERT, Sentence-BERT)
- Bases vectorielles (pgvector, Pinecone, Milvus)
- Distance metrics (L2, cosinus)

**3. Méthodologie**
- Dataset: Amazon Phone Reviews (10K échantillon)
- Modèle: all-MiniLM-L6-v2 (384D)
- Base: PostgreSQL + pgvector

**4. Implémentation**
- Architecture (schéma)
- Pipeline (preprocessing → embeddings → indexation)
- Code (snippets importants)

**5. Résultats**
- Exemples de recherches réussies
- Comparaison sémantique vs lexicale
- Performances (temps de réponse)

**6. Discussion**
- Limites (langue anglaise uniquement, biais du modèle)
- Améliorations possibles (multilangue, fine-tuning)

**7. Conclusion**
- Bilan du projet
- Compétences acquises

## 🚀 Améliorations Possibles

- [ ] Support multilingue (modèle multilingual)
- [ ] Interface web (Streamlit/Flask)
- [ ] Fine-tuning du modèle sur Amazon reviews
- [ ] Filtres avancés (rating, prix, marque)
- [ ] Recherche hybride (sémantique + lexicale)
- [ ] Comparaison de modèles (all-MiniLM vs mpnet vs e5)

## 📚 Ressources

- **pgvector:** https://github.com/pgvector/pgvector
- **Sentence-Transformers:** https://www.sbert.net/
- **Dataset:** https://www.kaggle.com/datasets/grikomsn/amazon-cell-phones-reviews

## 👥 Auteurs

[Votre nom] - [Votre université]

## 📄 License

Ce projet est à but éducatif dans le cadre du TP4 - BDA