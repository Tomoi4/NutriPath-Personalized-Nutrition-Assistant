
from pathlib import Path

import pandas as pd

from src.nutrition.nutrient_validation import (
    validate_recipe_nutrients,
)


def main():
    project_root = Path(__file__).resolve().parents[1]

    input_file = (
        project_root
        / "data"
        / "processed"
        / "nutrients.csv"
    )

    output_dir = (
        project_root
        / "reports"
        / "nutrient_validation"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("Loading INDB nutrient data...")

    df = pd.read_csv(input_file)

    validated = validate_recipe_nutrients(df)

    total = len(validated)

    passed = (
        validated["validation_status"]
        == "PASSED_SCREENING"
    ).sum()

    flagged = (
        validated["validation_status"]
        == "FLAGGED"
    ).sum()

    print("\nNUTRIENT VALIDATION SUMMARY")
    print("-" * 40)
    print(f"Total recipes: {total}")
    print(f"Passed screening: {passed}")
    print(f"Flagged for review: {flagged}")

    print("\nIndividual validation flags:")

    flags = [
        "invalid_recipe_code",
        "missing_nutrients",
        "negative_nutrients",
        "serving_protein_energy_exceeds_total",
        "original_protein_energy_exceeds_total",
        "macro_energy_mismatch",
        "invalid_energy",
    ]

    for flag in flags:
        print(
            f"{flag}: "
            f"{int(validated[flag].sum())}"
        )

    validated.to_csv(
        output_dir / "validated_nutrients.csv",
        index=False,
    )

    flagged_df = validated[
        validated["validation_status"] == "FLAGGED"
    ]

    flagged_df.to_csv(
        output_dir / "flagged_recipes.csv",
        index=False,
    )

    print("\nReports saved to:")
    print(output_dir)

    print("\nValidation completed.")


if __name__ == "__main__":
    main()
