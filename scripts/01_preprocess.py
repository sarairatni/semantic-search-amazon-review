"""
Script 1: Prétraitement des données Amazon Reviews
Charge le dataset brut, nettoie et échantillonne les reviews
"""
import pandas as pd
import os

INPUT_PATH = "data/amazon_reviews.csv"
OUTPUT_PATH = "data/reviews_sample.csv"
SAMPLE_SIZE = 10000

def main():
    """Nettoie et échantillonne le dataset de reviews Amazon"""
    
    # Vérifier que le fichier existe
    if not os.path.exists(INPUT_PATH):
        print(f"❌ Erreur: Fichier {INPUT_PATH} introuvable!")
        print("Téléchargez le dataset depuis Kaggle et placez-le dans data/")
        return
    
    print("📖 Chargement du dataset...")
    df = pd.read_csv(INPUT_PATH)
    print(f"   Forme originale: {df.shape}")
    print(f"   Colonnes: {list(df.columns)}")
    
    # 1) Garder colonnes utiles
    required_cols = ["Reviews", "Rating", "Product Name", "Brand Name", "Price", "Review Votes"]
    df = df[required_cols]
    
    # 2) Supprimer reviews vides
    df = df.dropna(subset=["Reviews"])
    print(f"   Après suppression NaN: {df.shape}")
    
    # 3) Nettoyage minimal texte
    df["Reviews"] = (
        df["Reviews"]
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)  # Normaliser espaces
        .str.strip()
    )
    
    # 4) Filtrer reviews trop courtes (< 20 caractères)
    df = df[df["Reviews"].str.len() >= 20]
    print(f"   Après filtrage reviews courtes: {df.shape}")
    
    # 5) Échantillonnage aléatoire
    sample_size = min(SAMPLE_SIZE, len(df))
    df_sample = df.sample(n=sample_size, random_state=42)
    
    # 6) Reset index et sauvegarde
    df_sample = df_sample.reset_index(drop=True)
    
    # Créer le dossier data/ s'il n'existe pas
    os.makedirs("data", exist_ok=True)
    
    df_sample.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
    
    # 7) Affichage des résultats
    print("\n✅ Prétraitement terminé!")
    print(f"   Fichier sauvegardé: {OUTPUT_PATH}")
    print(f"   Nombre de reviews: {len(df_sample)}")
    print(f"\n📊 Statistiques:")
    print(f"   Ratings moyens: {df_sample['Rating'].mean():.2f}")
    print(f"   Longueur moyenne: {df_sample['Reviews'].str.len().mean():.0f} caractères")
    print(f"\n📝 Exemple de review:")
    print(f"   {df_sample.loc[0, 'Reviews'][:200]}...")

if __name__ == "__main__":
    main()