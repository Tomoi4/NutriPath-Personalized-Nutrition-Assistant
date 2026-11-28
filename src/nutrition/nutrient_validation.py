
import numpy as np
import pandas as pd


def validate_recipe_nutrients(df):
    """
    Flag recipes with inconsistent nutrient values.

    This function does not modify the original
    nutrient values or delete any recipes.
    """

    validated = df.copy()

    required_columns = [
        "recipe_code",
        "energy_kcal",
        "protein_g",
        "carb_g",
        "fat_g",
        "unit_serving_energy_kcal",
        "unit_serving_protein_g",
        "unit_serving_iron_mg",
        "unit_serving_calcium_mg",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in validated.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    numeric_columns = [
        column
        for column in required_columns
        if column != "recipe_code"
    ]

    for column in numeric_columns:
        validated[column] = pd.to_numeric(
            validated[column],
            errors="coerce",
        )

    # Approximate energy from macronutrients.
    validated["estimated_macro_energy_kcal"] = (
        validated["protein_g"] * 4
        + validated["carb_g"] * 4
        + validated["fat_g"] * 9
    )

    # Flag missing or negative values.
    validated["missing_nutrients"] = (
        (~np.isfinite(validated[numeric_columns])).any(axis=1)
    )

    validated["negative_nutrients"] = (
        validated[numeric_columns] < 0
    ).any(axis=1)

    # Protein energy should not exceed total
    # energy for the same serving.
    validated["serving_protein_energy_exceeds_total"] = (
        validated["unit_serving_protein_g"] * 4
        > validated["unit_serving_energy_kcal"]
    )

    # Same consistency check for original values.
    validated["original_protein_energy_exceeds_total"] = (
        validated["protein_g"] * 4
        > validated["energy_kcal"]
    )

    # Macro-energy consistency screening.
    # A 20% tolerance is a provisional QA threshold,
    # not an official INDB validation standard.
    estimated = validated["estimated_macro_energy_kcal"]
    reported = validated["energy_kcal"]

    validated["macro_energy_mismatch"] = (
        (reported > 0)
        & (
            (estimated - reported).abs()
            / reported
            > 0.20
        )
    )

    validated["invalid_energy"] = (
        (validated["energy_kcal"] <= 0)
        | (validated["unit_serving_energy_kcal"] <= 0)
    )

    codes = validated["recipe_code"].astype("string").str.strip().str.upper()
    validated["invalid_recipe_code"] = codes.isna() | codes.eq("") | codes.duplicated(keep=False)

    flag_columns = [
        "invalid_recipe_code",
        "missing_nutrients",
        "negative_nutrients",
        "serving_protein_energy_exceeds_total",
        "original_protein_energy_exceeds_total",
        "macro_energy_mismatch",
        "invalid_energy",
    ]

    validated["validation_status"] = (
        validated[flag_columns]
        .any(axis=1)
        .map({
            True: "FLAGGED",
            False: "PASSED_SCREENING",
        })
    )

    return validated
