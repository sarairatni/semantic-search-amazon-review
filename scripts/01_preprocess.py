import pandas as pd

df = pd.read_csv("data/amazon_reviews.csv")

print(df.columns)
print(df.shape)
INPUT_PATH = "data/amazon_reviews.csv"          # adapte si ton fichier a un autre nom
OUTPUT_PATH = "data/reviews_sample.csv"
SAMPLE_SIZE = 10000

def main():
    df = pd.read_csv(INPUT_PATH)

    # 1) garder colonnes utiles
    df = df[["Reviews", "Rating", "Product Name", "Brand Name", "Price", "Review Votes"]]

    # 2) supprimer reviews vides
    df = df.dropna(subset=["Reviews"])

    # 3) nettoyage minimal texte
    df["Reviews"] = df["Reviews"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()

    # 4) filtrer reviews trop courtes (optionnel mais utile)
    df = df[df["Reviews"].str.len() >= 20]

    # 5) échantillonnage
    df_sample = df.sample(n=min(SAMPLE_SIZE, len(df)), random_state=42)

    # 6) reset index + save
    df_sample = df_sample.reset_index(drop=True)
    df_sample.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")

    # 7) logs (preuves)
    print("✅ Saved:", OUTPUT_PATH)
    print("Original shape:", (413840, 6))
    print("After cleaning shape:", df.shape)
    print("Sample shape:", df_sample.shape)
    print("\nExample review:\n", df_sample.loc[0, "Reviews"][:300])

if __name__ == "__main__":
    main()
