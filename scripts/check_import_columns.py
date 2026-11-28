
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

FILES = [
    "recipe_names.csv",
    "nutrients.csv",
    "ingredients.csv",
    "servings.csv",
    "recipe_links.csv",
]


def main():
    print("=" * 60)
    print("INDB DATASET INSPECTION")
    print("=" * 60)

    for filename in FILES:
        path = DATA_DIR / filename

        print(f"\nFILE: {filename}")
        print("-" * 60)

        if not path.exists():
            print("STATUS: FILE NOT FOUND")
            continue

        df = pd.read_csv(path, low_memory=False)

        print(f"Total rows: {len(df)}")
        print(f"Total columns: {len(df.columns)}")

        print("\nColumn names:")
        for column in df.columns:
            print(f"  - {column}")

        print("\nFirst 3 records:")
        print(df.head(3).to_string(index=False))

        print("\nMissing values (top 10):")
        print(
            df.isna()
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .to_string()
        )

        print("\nDuplicate full rows:", df.duplicated().sum())

    print("\nInspection completed.")


if __name__ == "__main__":
    main()
