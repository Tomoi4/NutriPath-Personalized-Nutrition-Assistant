
"""
Indian food composition data cleaning.

All nutrient values are expected per 100 g.

This module does not generate nutritional values.
It only cleans and validates supplied data.
"""

import pandas as pd


REQUIRED_COLUMNS = [
    "food_name",
    "energy_kcal",
    "protein_g",
    "carbohydrate_g",
    "fat_g",
    "fibre_g",
    "calcium_mg",
    "iron_mg",
    "source",
]

NUMERIC_COLUMNS = [
    "energy_kcal",
    "protein_g",
    "carbohydrate_g",
    "fat_g",
    "fibre_g",
    "calcium_mg",
    "iron_mg",
]


def clean_food_data(df):
    """
    Clean an Indian food composition DataFrame.

    Returns:
        cleaned_df: validated food records
        report: summary of cleaning operations
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    data = df.copy()

    # Standardize column names.
    data.columns = (
        data.columns
        .str.strip()
        .str.lower()
    )

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    original_rows = len(data)

    # Retain the fields needed by this module.
    data = data[REQUIRED_COLUMNS].copy()

    # Clean text columns.
    for column in ["food_name", "source"]:
        data[column] = (
            data[column]
            .astype("string")
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

        data[column] = data[column].replace(
            "", pd.NA
        )

    # Convert nutrient columns to numeric values.
    for column in NUMERIC_COLUMNS:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    # Record missing values before filtering.
    missing_values = data.isna().sum().to_dict()

    # Drop rows without food name or source.
    data = data.dropna(
        subset=["food_name", "source"]
    )

    # Do not guess missing nutrient values.
    # Keep only complete records for this first
    # validated food dataset.
    data = data.dropna(
        subset=NUMERIC_COLUMNS
    )

    # Negative nutrient measurements are invalid.
    valid_nonnegative = (
        data[NUMERIC_COLUMNS] >= 0
    ).all(axis=1)

    data = data.loc[valid_nonnegative].copy()

    # Basic per-100-g mass plausibility checks.
    mass_columns = [
        "protein_g",
        "carbohydrate_g",
        "fat_g",
        "fibre_g",
    ]

    valid_mass = (
        data[mass_columns] <= 100
    ).all(axis=1)

    data = data.loc[valid_mass].copy()

    # Energy must be within a broad plausibility
    # range for a 100 g food portion.
    data = data.loc[
        data["energy_kcal"] <= 900
    ].copy()

    # Do not remove different foods just because
    # they have similar nutrient compositions.
    # Remove only exact duplicate records.
    before_duplicates = len(data)

    data = data.drop_duplicates()

    duplicate_rows = before_duplicates - len(data)

    data = data.sort_values(
        by=["food_name", "source"]
    ).reset_index(drop=True)

    report = {
        "original_rows": original_rows,
        "cleaned_rows": len(data),
        "removed_rows": original_rows - len(data),
        "exact_duplicates_removed": duplicate_rows,
        "missing_values_before_filtering": (
            missing_values
        ),
    }

    return data, report
