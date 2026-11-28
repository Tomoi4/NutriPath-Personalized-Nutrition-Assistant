
"""
Phase 4: INDB exploratory analysis and cleaning.

Run from the project root:
    python -m scripts.indb_pipeline
"""

from pathlib import Path
import json

import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "indb_eda"


FILES = {
    "nutrients": ("INDB.xlsx", "Nutrient Data"),
    "recipe_names": ("recipes_names.xlsx", "sheet1"),
    "ingredients": ("recipes.xlsx", "Sheet1"),
    "servings": ("recipes_servingsize.xlsx", "Sheet1"),
    "recipe_links": ("recipe_links.xlsx", "Sheet1"),
}

KEYS = {
    "nutrients": "food_code",
    "recipe_names": "recipe_code",
    "ingredients": "recipe_code",
    "servings": "recipe_code",
    "recipe_links": "food_code",
}


def load_workbooks(raw_dir=RAW):
    raw_dir = Path(raw_dir)

    missing_files = [
        filename
        for filename, sheet in FILES.values()
        if not (raw_dir / filename).exists()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Missing Excel files in data/raw/: "
            + ", ".join(missing_files)
        )

    datasets = {}

    for name, (filename, sheet) in FILES.items():
        datasets[name] = pd.read_excel(
            raw_dir / filename,
            sheet_name=sheet,
        )

    return datasets


def normalize_text(series):
    # Preserve internal nonbreaking spaces to reproduce the saved INDB tables.
    return (
        series.astype("string")
        .str.replace(r"[ \t\n\r\f\v]+", " ", regex=True)
        .str.strip()
        .replace("", pd.NA)
    )


def clean_tables(raw):
    tables = {}

    for name, original in raw.items():
        df = original.copy()

        # Standardize column names.
        df.columns = [
            str(col).strip().lower().replace(" ", "_")
            for col in df.columns
        ]

        # Clean text without altering numeric columns.
        for col in df.columns:
            if (
                pd.api.types.is_object_dtype(df[col])
                or pd.api.types.is_string_dtype(df[col])
            ):
                df[col] = normalize_text(df[col])

        key = KEYS[name]

        if key not in df.columns:
            raise ValueError(
                f"{name}: missing identifier {key}"
            )

        # Standardize recipe identifiers.
        df[key] = normalize_text(df[key]).str.upper()

        if df[key].isna().any():
            raise ValueError(
                f"{name}: missing recipe identifiers"
            )

        # Ingredients may contain multiple rows per recipe.
        if name != "ingredients":
            if df[key].duplicated().any():
                raise ValueError(
                    f"{name}: duplicate recipe identifiers"
                )

        tables[name] = df

    # Use the same identifier name across tables.
    tables["nutrients"] = tables["nutrients"].rename(
        columns={"food_code": "recipe_code"}
    )

    tables["recipe_links"] = tables[
        "recipe_links"
    ].rename(
        columns={
            "food_code": "recipe_code",
            "food_names": "linked_food_name",
            "link": "recipe_url",
        }
    )

    # One-to-many ingredient rows are preserved, including duplicates for review.
    master_codes = set(tables["recipe_names"]["recipe_code"])
    for name in ("nutrients", "ingredients", "servings"):
        if set(tables[name]["recipe_code"]) != master_codes:
            raise ValueError(f"{name}: recipe identifiers do not match the recipe master")
    for column in ("no_of_servings", "size_of_servings"):
        supplied = tables["servings"][column]
        numeric = pd.to_numeric(supplied, errors="coerce")
        invalid = supplied.notna() & (numeric.isna() | numeric.le(0) | numeric.eq(float("inf")))
        if invalid.any():
            raise ValueError(f"Invalid serving divisor: {column}")
    # Unmatched external links are reported by build_report, never guessed.
    return tables


def build_report(tables):
    master_codes = set(
        tables["recipe_names"]["recipe_code"]
    )

    summary = {}
    missing_rows = []

    for name, df in tables.items():
        unmatched = sorted(
            set(df["recipe_code"]) - master_codes
        )

        summary[name] = {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "unique_recipe_codes": int(
                df["recipe_code"].nunique()
            ),
            "exact_duplicate_rows": int(
                df.duplicated().sum()
            ),
            "missing_cells": int(
                df.isna().sum().sum()
            ),
            "unmatched_recipe_codes": unmatched,
        }

        for column, count in df.isna().sum().items():
            missing_rows.append({
                "table": name,
                "column": column,
                "missing_count": int(count),
                "missing_pct": round(
                    count / len(df) * 100, 2
                ) if len(df) else 0,
            })

    nutrients = tables["nutrients"]

    numeric = nutrients.select_dtypes(
        include="number"
    )

    negative_counts = (numeric < 0).sum()

    summary["quality_checks"] = {
        "negative_numeric_columns": {
            column: int(count)
            for column, count in negative_counts.items()
            if count > 0
        },
        "missing_serving_energy": int(
            nutrients[
                "unit_serving_energy_kcal"
            ].isna().sum()
        ),
        "serving_energy_over_1500": int(
            (
                nutrients[
                    "unit_serving_energy_kcal"
                ] > 1500
            ).sum()
        ),
        "ingredients_missing_food_code": int(
            tables["ingredients"][
                "food_code"
            ].isna().sum()
        ),
    }

    missing_df = pd.DataFrame(missing_rows)

    statistics = numeric.describe().T

    return summary, missing_df, statistics


def create_charts(tables, missing_df, reports_dir):
    nutrients = tables["nutrients"]

    # Chart 1: Energy distribution
    fig, ax = plt.subplots(figsize=(8, 5))

    nutrients["energy_kcal"].dropna().hist(
        bins=35, ax=ax
    )

    ax.set_title("Distribution of Reported Energy")
    ax.set_xlabel("Energy (kcal, source basis)")
    ax.set_ylabel("Number of recipes")

    fig.tight_layout()
    fig.savefig(
        reports_dir / "energy_distribution.png",
        dpi=150,
    )
    plt.close(fig)

    # Chart 2: Protein per serving
    fig, ax = plt.subplots(figsize=(8, 5))

    nutrients[
        "unit_serving_protein_g"
    ].dropna().hist(
        bins=35, ax=ax
    )

    ax.set_title("Protein per Reported Serving")
    ax.set_xlabel("Protein (g)")
    ax.set_ylabel("Number of recipes")

    fig.tight_layout()
    fig.savefig(
        reports_dir / "serving_protein_distribution.png",
        dpi=150,
    )
    plt.close(fig)

    # Chart 3: Missing values
    top_missing = (
        missing_df[
            missing_df["missing_count"] > 0
        ]
        .sort_values(
            "missing_count",
            ascending=False,
        )
        .head(15)
        .copy()
    )

    top_missing["label"] = (
        top_missing["table"]
        + "."
        + top_missing["column"]
    )

    fig, ax = plt.subplots(figsize=(9, 6))

    top_missing.iloc[::-1].plot.barh(
        x="label",
        y="missing_count",
        ax=ax,
        legend=False,
    )

    ax.set_title("Top 15 Fields with Missing Values")
    ax.set_xlabel("Missing records")
    ax.set_ylabel("")

    fig.tight_layout()
    fig.savefig(
        reports_dir / "missing_values.png",
        dpi=150,
    )
    plt.close(fig)


def run_pipeline():
    PROCESSED.mkdir(
        parents=True, exist_ok=True
    )
    REPORTS.mkdir(
        parents=True, exist_ok=True
    )

    print("Loading original Excel workbooks...")

    raw = load_workbooks()

    print("Cleaning and standardizing tables...")

    tables = clean_tables(raw)

    print("Performing data quality analysis...")

    summary, missing_df, statistics = build_report(
        tables
    )

    # Save processed CSV tables.
    for name, df in tables.items():
        output = PROCESSED / f"{name}.csv"

        df.to_csv(
            output,
            index=False,
            encoding="utf-8-sig",
        )

        print(f"Saved: {output.name}")

    # Save EDA reports.
    missing_df.to_csv(
        REPORTS / "missing_values.csv",
        index=False,
    )

    statistics.to_csv(
        REPORTS / "nutrient_descriptive_statistics.csv"
    )

    with open(
        REPORTS / "summary.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(summary, file, indent=2)

    # Flag exact duplicate ingredient rows.
    ingredients = tables["ingredients"]

    ingredients[
        ingredients.duplicated(keep=False)
    ].to_csv(
        REPORTS
        / "ingredient_exact_duplicates_for_review.csv",
        index=False,
    )

    # Flag recipe links not present in the master.
    master_codes = set(
        tables["recipe_names"]["recipe_code"]
    )

    links = tables["recipe_links"]

    links[
        ~links["recipe_code"].isin(master_codes)
    ].to_csv(
        REPORTS / "unmatched_recipe_links.csv",
        index=False,
    )

    # Flag unusually high serving energy.
    nutrients = tables["nutrients"]

    nutrients[
        nutrients["unit_serving_energy_kcal"] > 1500
    ][
        [
            "recipe_code",
            "food_name",
            "servings_unit",
            "unit_serving_energy_kcal",
        ]
    ].to_csv(
        REPORTS
        / "high_serving_energy_for_review.csv",
        index=False,
    )

    print("Generating EDA charts...")

    create_charts(
        tables, missing_df, REPORTS
    )

    print("\nDATASET SUMMARY")

    for name, details in summary.items():
        print(f"\n{name}:")
        print(details)

    print("\nPhase 4 pipeline completed.")
    print(f"Processed data: {PROCESSED}")
    print(f"EDA reports: {REPORTS}")

    return tables, summary


if __name__ == "__main__":
    run_pipeline()
