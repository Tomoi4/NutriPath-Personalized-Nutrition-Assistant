"""Read-only MySQL recipe analytics; no accounts, writes or offline fallback.

Dataset summaries retain unscreened observations. Rankings and recommendations
use the unchanged canonical screening rules. Missing is never replaced by zero.
"""
import numpy as np
import pandas as pd

from src.nutrition.mysql_screened_recipes import screen_recipe_pool
from src.nutrition.recipe_classification import add_dietary_information, load_recipe_classifications, filter_by_diet
from src.nutrition.personalized_recommendations import get_personalized_recommendations
from src.nutrition.recipe_discovery import _diverse_top

NUTRIENTS = {
    "calories_per_serving": "Energy (kcal / serving unit)",
    "protein_per_serving_g": "Protein (g / serving unit)",
    "iron_per_serving_mg": "Iron (mg / serving unit)",
    "calcium_per_serving_mg": "Calcium (mg / serving unit)",
}

PER_100_G = {
    "energy_kcal": "Energy (kcal / 100 g)",
    "protein_g": "Protein (g / 100 g)",
    "iron_mg": "Iron (mg / 100 g)",
    "calcium_mg": "Calcium (mg / 100 g)",
    "vitc_mg": "Vitamin C (mg / 100 g)",
    "vitb12_ug": "Vitamin B12 (µg / 100 g)",
    "carb_g": "Carbohydrate (g / 100 g)",
    "fat_g": "Fat (g / 100 g)",
    "fibre_g": "Fibre (g / 100 g)",
    "sodium_mg": "Sodium (mg / 100 g)",
}


def dietary_compatibility_counts(records):
    """Count unique recipes for primary compatibility and the overlapping dairy attribute."""
    labels = {"Contains Egg": "Eggetarian", "Needs Review": "Compatibility undetermined"}
    distinct = records.drop_duplicates("recipe_code")
    counts = distinct.dietary_status.replace(labels).value_counts()
    counts.loc["Dairy-Based"] = int(distinct["dairy_based"].eq(True).sum()) if "dairy_based" in distinct else 0
    return counts.rename_axis("Category").reset_index(name="RecipeCount")


def food_intelligence_summary(records, ingredients):
    """Count recipes and ingredient records separately, restricted to the selected IDs."""
    present = ingredients.loc[ingredients.recipe_code.isin(records.recipe_code)]
    unresolved = present.loc[present.coverage.eq("Source ambiguity")].copy()
    unresolved["Ingredient"] = unresolved["food_name"].where(unresolved.food_name.ne(""), unresolved.ingredient_name_org)
    review = unresolved.groupby("Ingredient").agg(
        Recipes=("recipe_code", "nunique"), Records=("recipe_code", "size")).reset_index()
    return {
        "ingredients": present.groupby("food_name").size().rename("Records").reset_index()
        .sort_values(["Records", "food_name"], ascending=[False, True]),
        "review": review.sort_values(["Recipes", "Ingredient"], ascending=[False, True]),
    }


def load_mysql_analytics(connection):
    """Caller owns connection. Only SELECT/SHOW; left join exposes missing rows."""
    with connection.cursor() as cursor:
        cursor.execute("SHOW COLUMNS FROM recipe_nutrients")
        fields = {row["Field"] for row in cursor.fetchall()}
        calcium = "n.unit_serving_calcium_mg" if "unit_serving_calcium_mg" in fields else "NULL"
        # Keep the per-100-g measurements in distinct columns. They never fill serving values.
        mass_columns = "".join(f", n.{field}" for field in PER_100_G if field in fields)
        cursor.execute(f"""SELECT r.recipe_code, r.recipe_name,
            n.recipe_code AS nutrient_recipe_code,
            n.unit_serving_energy_kcal AS calories_per_serving,
            n.unit_serving_protein_g AS protein_per_serving_g,
            n.unit_serving_iron_mg AS iron_per_serving_mg,
            {calcium} AS calcium_per_serving_mg{mass_columns}
            FROM recipe_master AS r LEFT JOIN recipe_nutrients AS n
            ON r.recipe_code = n.recipe_code""")
        data = pd.DataFrame(cursor.fetchall(), columns=[item[0] for item in cursor.description])
        cursor.execute("SELECT COUNT(*) AS total FROM recipe_nutrients AS n LEFT JOIN recipe_master AS r ON n.recipe_code = r.recipe_code WHERE r.recipe_code IS NULL")
        orphans = int(cursor.fetchone()["total"])
        cursor.execute("SELECT recipe_code, COUNT(*) AS occurrences FROM recipe_master GROUP BY recipe_code HAVING COUNT(*) > 1")
        master_duplicates = cursor.fetchall()
        cursor.execute("SELECT recipe_code, COUNT(*) AS occurrences FROM recipe_nutrients GROUP BY recipe_code HAVING COUNT(*) > 1")
        nutrient_duplicates = cursor.fetchall()
        cursor.execute("SELECT COUNT(*) AS total FROM recipe_ingredients")
        ingredient_count = int(cursor.fetchone()["total"])
    snapshot = prepare_analytics(data, orphans=orphans, duplicate_sources={
        "recipe_master": master_duplicates, "recipe_nutrients": nutrient_duplicates})
    snapshot["ingredient_count"] = ingredient_count
    return snapshot


def prepare_analytics(data, *, orphans=0, duplicate_sources=None):
    """One observation per unambiguous normalized ID; quarantine all duplicates."""
    raw = data.copy()
    raw["recipe_code"] = raw["recipe_code"].astype("string").str.strip().str.upper()
    missing_ids = raw.recipe_code.isna() | raw.recipe_code.eq("")
    duplicate_ids = raw.loc[~missing_ids & raw.recipe_code.duplicated(keep=False), "recipe_code"].unique().tolist()
    records = raw.loc[~missing_ids & ~raw.recipe_code.isin(duplicate_ids)].copy()
    records = add_dietary_information(records, load_recipe_classifications())
    screening_records = records.copy()
    quality = []
    fields = NUTRIENTS | {field: label for field, label in PER_100_G.items() if field in records}
    for field, label in fields.items():
        original = records[field]
        numeric = pd.to_numeric(original, errors="coerce").astype(float)
        missing = original.isna()
        invalid = ~missing & (~np.isfinite(numeric) | (numeric <= 0 if field in ("calories_per_serving", "energy_kcal") else numeric < 0))
        valid = ~missing & ~invalid
        quality.append({"Nutrient": label, "Missing": int(missing.sum()), "Invalid": int(invalid.sum()),
                        "Usable": int(valid.sum()), "Missing (%)": float(missing.mean() * 100) if len(records) else None,
                        "Coverage (%)": float(valid.mean() * 100) if len(records) else None})
        records[field] = numeric.where(valid)
    required = list(NUTRIENTS)[:3]
    usable = records[required].notna().all(axis=1)
    # Screen the original retrieved values: masking invalid calcium first would
    # incorrectly turn a mismatch into permitted missing database calcium.
    screened = screen_recipe_pool(screening_records)
    mass_fields = [field for field in PER_100_G if field in records]
    if mass_fields:
        mass_values = records.set_index("recipe_code")[mass_fields]
        screened[mass_fields] = mass_values.reindex(screened.recipe_code).set_axis(screened.index)
    screened["protein_density_g_per_100_kcal"] = screened.protein_per_serving_g / screened.calories_per_serving * 100
    # Calcium is only ranked after both schema-basis and canonical value checks.
    return dict(records=records, screened=screened, quality=pd.DataFrame(quality),
                total_recipes=int(raw.loc[~missing_ids, "recipe_code"].nunique()),
                usable_recipes=int(usable.sum()), duplicate_ids=duplicate_ids,
                missing_id_rows=int(missing_ids.sum()), orphan_nutrients=orphans,
                duplicate_sources=duplicate_sources or {})


def descriptive_statistics(records, fields=NUTRIENTS):
    rows = []
    for field, label in fields.items():
        values = records[field].dropna()
        rows.append({"Nutrient": label, "Count": len(values), "Mean": values.mean(),
                     "Median": values.median(), "Minimum": values.min(), "Maximum": values.max(),
                     "Standard deviation": values.std(ddof=1), "Q1": values.quantile(.25), "Q3": values.quantile(.75)})
    return pd.DataFrame(rows)


def nutrient_correlations(records, fields):
    """Pairwise Pearson correlations and denominators from the selected basis."""
    values = records[list(fields)]
    correlations = values.corr(min_periods=2)
    present = values.notna().astype(int)
    counts = present.T @ present
    return pd.DataFrame([
        {"X": x_label, "Y": y_label, "Correlation": correlations.at[x, y],
         "Paired recipes": int(counts.at[x, y]), "Omitted recipes": len(values) - int(counts.at[x, y])}
        for x, x_label in fields.items() for y, y_label in fields.items()
    ])


def nutrient_ranking(screened, field, limit=10, *, lowest=False):
    if field not in {*NUTRIENTS, *PER_100_G, "protein_density_g_per_100_kcal"}:
        raise ValueError("Unsupported nutrient ranking")
    columns = ["recipe_code", "recipe_name", "servings_unit", field]
    return screened.dropna(subset=[field]).sort_values([field, "recipe_code"], ascending=[lowest, True]).head(limit)[columns].reset_index(drop=True)


def recommendation_analytics(snapshot, assessment, dietary_preference):
    """Score all eligible recipes with existing engine, then existing variety rule."""
    eligible = filter_by_diet(snapshot["screened"], dietary_preference)
    profile = assessment["profile"]
    _, scored = get_personalized_recommendations(
        connection=None, recipe_pool=eligible, limit=max(1, len(eligible)),
        age=profile["age"], sex=profile["sex"], weight_kg=profile["weight_kg"],
        height_cm=profile["height_cm"], activity_level=profile["activity_level"],
        # UI deliberately stores None because no fibre work category is known.
        # Reuse the existing engine's compatibility argument; fibre is not scored
        # and no inferred fibre target is displayed or saved.
        fibre_activity=profile.get("fibre_activity") or "Sedentary work", dietary_preference=dietary_preference)
    top = _diverse_top(scored, 10) if not scored.empty else scored.copy()
    return dict(evaluated=snapshot["total_recipes"], screened=len(snapshot["screened"]),
                excluded=snapshot["total_recipes"] - len(snapshot["screened"]),
                eligible=len(eligible), scored=scored, top=top)
