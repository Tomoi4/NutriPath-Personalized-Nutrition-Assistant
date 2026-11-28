
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

VALIDATION_FILE = (
    PROJECT_ROOT
    / "reports"
    / "nutrient_validation"
    / "validated_nutrients.csv"
)


def load_validated_recipes():
    """
    Load recipes that passed nutrient screening.

    Original MySQL data is not modified.
    """

    # Recompute from the current canonical data; a stale report cannot admit recipes.
    from src.nutrition.nutrient_validation import validate_recipe_nutrients
    source = PROJECT_ROOT / "data" / "processed" / "nutrients.csv"
    df = pd.read_csv(source, dtype={"recipe_code": "string"})
    df["recipe_code"] = df["recipe_code"].str.strip().str.upper()
    df = validate_recipe_nutrients(df)

    passed = df[
        df["validation_status"] == "PASSED_SCREENING"
    ].copy()

    return passed


def get_eligible_recipe_codes():
    """
    Return codes of recipes that passed screening.
    """

    df = load_validated_recipes()

    return set(df["recipe_code"].dropna())
