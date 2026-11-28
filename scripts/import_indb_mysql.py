
from pathlib import Path
from src.nutrition.database import get_connection

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

# Import parent recipes before child tables.
TABLE_CONFIG = [
    (
        "recipe_master",
        "recipe_names.csv",
        {
            "recipe_code": "recipe_code",
            "recipe_name": "recipe_name",
        },
    ),
    (
        "recipe_nutrients",
        "nutrients.csv",
        {
            "recipe_code": "recipe_code",
            "food_name": "food_name",
            "energy_kcal": "energy_kcal",
            "protein_g": "protein_g",
            "carb_g": "carb_g",
            "fat_g": "fat_g",
            "fibre_g": "fibre_g",
            "calcium_mg": "calcium_mg",
            "iron_mg": "iron_mg",
            "unit_serving_energy_kcal":
                "unit_serving_energy_kcal",
            "unit_serving_protein_g":
                "unit_serving_protein_g",
            "unit_serving_iron_mg":
                "unit_serving_iron_mg",
        },
    ),
    (
        "recipe_ingredients",
        "ingredients.csv",
        {
            "recipe_code": "recipe_code",
            "ingredient_name": "food_name",
            "amount": "amount",
            "unit": "unit",
        },
    ),
    (
        "recipe_servings",
        "servings.csv",
        {
            "recipe_code": "recipe_code",
            "no_of_servings": "no_of_servings",
            "size_of_servings": "size_of_servings",
            "servings_unit": "servings_unit",
        },
    ),
    (
        "recipe_links",
        "recipe_links.csv",
        {
            "recipe_code": "recipe_code",
            "recipe_url": "recipe_url",
        },
    ),
]


def load_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Missing CSV file: {path}"
        )

    df = pd.read_csv(
        path,
        dtype={"recipe_code": "string"},
        low_memory=False,
    )

    df.columns = df.columns.str.strip()

    return df


def prepare_table(table_name, filename, mapping):
    df = load_csv(filename)

    missing = [
        source_column
        for source_column in mapping.values()
        if source_column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{filename} is missing columns: {missing}"
        )

    # Rename CSV columns to their MySQL names.
    df = df[
        list(mapping.values())
    ].copy()

    reverse_mapping = {
        source: target
        for target, source in mapping.items()
    }

    df.rename(
        columns=reverse_mapping,
        inplace=True,
    )

    # Normalize recipe codes.
    df["recipe_code"] = (
        df["recipe_code"]
        .astype("string")
        .str.strip()
    )

    # Remove records without a recipe code.
    missing_codes = (
        df["recipe_code"].isna()
        | df["recipe_code"].eq("")
    )

    removed = int(missing_codes.sum())

    if removed:
        print(
            f"  Skipping {removed} rows "
            "without recipe codes."
        )

    df = df.loc[~missing_codes].copy()

    # Primary-key tables cannot contain duplicate codes.
    if table_name in {
        "recipe_master",
        "recipe_nutrients",
        "recipe_servings",
    }:
        duplicates = df["recipe_code"].duplicated()

        if duplicates.any():
            raise ValueError(
                f"{table_name} contains "
                f"{int(duplicates.sum())} duplicate "
                "recipe codes. Review before importing."
            )

    # Convert pandas missing values to SQL NULL.
    df = df.astype(object).where(
        pd.notna(df),
        None,
    )

    return df


def check_empty_tables(cursor):
    for table_name, _, _ in TABLE_CONFIG:
        cursor.execute(
            f"SELECT COUNT(*) FROM `{table_name}`"
        )

        count = next(iter(cursor.fetchone().values()))

        if count != 0:
            raise ValueError(
                f"{table_name} already has "
                f"{count} records. Import cancelled "
                "to prevent duplicate data."
            )


def check_table_columns(cursor, table_name, df):
    cursor.execute(
        f"SHOW COLUMNS FROM `{table_name}`"
    )

    existing_columns = {
        row["Field"] for row in cursor.fetchall()
    }

    missing = set(df.columns) - existing_columns

    if missing:
        raise ValueError(
            f"MySQL table {table_name} is missing "
            f"columns: {sorted(missing)}"
        )


def insert_dataframe(cursor, table_name, df):
    if df.empty:
        print(f"  No rows to insert into {table_name}.")
        return

    columns = list(df.columns)

    column_sql = ", ".join(
        f"`{column}`" for column in columns
    )

    placeholders = ", ".join(
        ["%s"] * len(columns)
    )

    sql = (
        f"INSERT INTO `{table_name}` "
        f"({column_sql}) "
        f"VALUES ({placeholders})"
    )

    records = list(
        df.itertuples(
            index=False,
            name=None,
        )
    )

    batch_size = 500

    for start in range(0, len(records), batch_size):
        batch = records[start:start + batch_size]

        cursor.executemany(sql, batch)

    print(
        f"  Inserted {len(records)} rows "
        f"into {table_name}."
    )


def main():
    print("=" * 55)
    print("AI NUTRITION ASSISTANT - INDB MYSQL IMPORT")
    print("=" * 55)

    connection = None

    try:
        # Validate every CSV before inserting anything.
        prepared = {}

        print("\nSTEP 1: Validating CSV files")

        for table_name, filename, mapping in TABLE_CONFIG:
            df = prepare_table(
                table_name,
                filename,
                mapping,
            )

            prepared[table_name] = df

            print(
                f"  {filename}: {len(df)} valid rows"
            )

        # Validate foreign-key relationships.
        master_codes = set(
            prepared["recipe_master"]["recipe_code"]
        )

        for table_name in [
            "recipe_nutrients",
            "recipe_ingredients",
            "recipe_servings",
            "recipe_links",
        ]:
            df = prepared[table_name]

            unmatched = ~df["recipe_code"].isin(
                master_codes
            )

            count = int(unmatched.sum())

            if count:
                print(
                    f"  {table_name}: skipping "
                    f"{count} unmatched recipe codes"
                )

                prepared[table_name] = (
                    df.loc[~unmatched].copy()
                )

        print("\nSTEP 2: Connecting to MySQL")

        connection = get_connection()

        with connection.cursor() as cursor:
            check_empty_tables(cursor)

            for table_name, _, _ in TABLE_CONFIG:
                check_table_columns(
                    cursor,
                    table_name,
                    prepared[table_name],
                )

            print("\nSTEP 3: Importing data")

            for table_name, _, _ in TABLE_CONFIG:
                insert_dataframe(
                    cursor,
                    table_name,
                    prepared[table_name],
                )

            print("\nSTEP 4: Verifying row counts")

            for table_name, _, _ in TABLE_CONFIG:
                cursor.execute(
                    f"SELECT COUNT(*) "
                    f"FROM `{table_name}`"
                )

                count = next(iter(cursor.fetchone().values()))

                print(
                    f"  {table_name}: {count} rows"
                )

        connection.commit()

        print("\nIMPORT COMPLETED SUCCESSFULLY!")

    except Exception as error:
        if connection is not None:
            connection.rollback()

        print("\nIMPORT FAILED")
        print("Error:", error)
        print(
            "Any uncommitted inserts were rolled back."
        )

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
