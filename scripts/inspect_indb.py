
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

files = {
    "Nutrients": "INDB.xlsx",
    "Ingredients": "recipes.xlsx",
    "Recipe Names": "recipes_names.xlsx",
    "Serving Sizes": "recipes_servingsize.xlsx",
    "Recipe Links": "recipe_links.xlsx",
}

for dataset_name, filename in files.items():
    path = RAW / filename

    print("\n" + "=" * 60)
    print(f"DATASET: {dataset_name}")
    print("=" * 60)

    if not path.exists():
        print(f"Missing file: {path}")
        continue

    df = pd.read_excel(path)

    print("\nShape (rows, columns):")
    print(df.shape)

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nFirst five rows:")
    print(df.head())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nExact duplicate rows:")
    print(df.duplicated().sum())

    print("\nNumerical summary:")
    print(df.describe().to_string())
