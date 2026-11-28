
import pandas as pd


def get_screened_mysql_recipes(connection):
    """
    Retrieve actual INDB recipes from MySQL
    and retain only recipes that passed screening.

    Filtering happens before ranking and limiting.
    """

    # Schema inspection is read-only. Never substitute per-100-g calcium.
    with connection.cursor() as cursor:
        cursor.execute("SHOW COLUMNS FROM recipe_nutrients")
        fields = {row["Field"] if isinstance(row, dict) else row[0]
                  for row in cursor.fetchall()}
    calcium = ("n.unit_serving_calcium_mg" if "unit_serving_calcium_mg" in fields
               else "NULL")
    query = f"""
        SELECT r.recipe_code, r.recipe_name,
               n.unit_serving_energy_kcal AS calories_per_serving,
               n.unit_serving_protein_g AS protein_per_serving_g,
               n.unit_serving_iron_mg AS iron_per_serving_mg,
               {calcium} AS calcium_per_serving_mg
        FROM recipe_master AS r JOIN recipe_nutrients AS n
          ON r.recipe_code = n.recipe_code
    """
    with connection.cursor() as cursor:
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [item[0] for item in cursor.description]
    recipes = pd.DataFrame(rows, columns=columns)
    return screen_recipe_pool(recipes)


def screen_recipe_pool(recipes):
    """Cross-check retrieved serving nutrients against the canonical INDB export."""
    import numpy as np
    from src.nutrition.validated_recipes import load_validated_recipes
    canonical = load_validated_recipes()
    mapping = {
        "unit_serving_energy_kcal": "calories_per_serving",
        "unit_serving_protein_g": "protein_per_serving_g",
        "unit_serving_iron_mg": "iron_per_serving_mg",
        "unit_serving_calcium_mg": "calcium_per_serving_mg",
    }
    reference = canonical[["recipe_code", "servings_unit", *mapping]].rename(columns=mapping)
    result = recipes.drop(columns=["servings_unit"], errors="ignore").copy()
    result["recipe_code"] = result["recipe_code"].astype("string").str.strip().str.upper()
    result = result.merge(reference, on="recipe_code", how="inner",
                          suffixes=("", "_reference"), validate="one_to_one")
    valid = pd.Series(True, index=result.index)
    for column in mapping.values():
        result[column] = pd.to_numeric(result[column], errors="coerce")
        reference_column = column + "_reference"
        matches = np.isclose(result[column], result[reference_column], rtol=1e-6, atol=1e-6)
        # Missing DB calcium remains unavailable, never filled from another basis.
        if column == "calcium_per_serving_mg":
            matches = matches | result[column].isna()
        valid &= matches
    return result.loc[valid].drop(columns=[c + "_reference" for c in mapping.values()]).reset_index(drop=True)


def get_screened_file_recipes():
    """Explicit offline mode using the supplied workbook's unchanged CSV export."""
    from src.nutrition.validated_recipes import load_validated_recipes
    data = load_validated_recipes().rename(columns={
        "food_name": "recipe_name",
        "unit_serving_energy_kcal": "calories_per_serving",
        "unit_serving_protein_g": "protein_per_serving_g",
        "unit_serving_iron_mg": "iron_per_serving_mg",
        "unit_serving_calcium_mg": "calcium_per_serving_mg",
    })
    return data[["recipe_code", "recipe_name", "servings_unit", "calories_per_serving",
                 "protein_per_serving_g", "iron_per_serving_mg", "calcium_per_serving_mg"]].copy()


def rank_mysql_recipes(
    connection,
    sort_by="protein_per_serving_g",
    ascending=False,
    limit=10,
):
    """
    Rank screened MySQL recipes.
    """

    recipes = get_screened_mysql_recipes(connection)

    if sort_by not in recipes.columns:
        raise ValueError(
            f"Unknown ranking column: {sort_by}"
        )

    ranked = recipes.sort_values(
        by=sort_by,
        ascending=ascending,
    )

    return ranked.head(limit).reset_index(drop=True)
