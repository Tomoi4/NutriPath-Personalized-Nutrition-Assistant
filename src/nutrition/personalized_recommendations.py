
"""
Personalized recipe recommendation engine.

Uses:
- Existing energy estimation module
- ICMR-NIN adult nutrient reference module
- Screened Indian recipes from MySQL

The scoring weights and meal allocation are application
heuristics, not ICMR-NIN recommendations.
"""

import math
from numbers import Real
import pandas as pd

from src.nutrition.energy import (
    calculate_bmr,
    calculate_tdee,
)
from src.nutrition.nutrient_requirements import (
    get_nutrient_requirements,
)
from src.nutrition.mysql_screened_recipes import (
    get_screened_mysql_recipes,
)


MEAL_FRACTION = 0.30

SCORE_WEIGHTS = {
    "energy": 0.40,
    "protein": 0.35,
    "iron": 0.25,
}


def calculate_health_assessment(
    *, age, sex, weight_kg, height_cm, activity_level,
    fibre_activity, dietary_preference,
):
    """Validate a complete profile, then snapshot the existing calculations.

    This function is called only by an explicit UI submission. It changes no
    formula or reference value and performs no recipe/database retrieval.
    """
    from src.nutrition.bmi import calculate_bmi, classify_bmi
    from src.nutrition.energy import ACTIVITY_FACTORS
    from src.nutrition.nutrient_requirements import FIBRE_ACTIVITY_LEVELS
    from src.nutrition.recipe_classification import DIET_OPTIONS
    if isinstance(age, bool) or not isinstance(age, int) or not 19 <= age <= 78:
        raise ValueError("Age must be an integer from 19 to 78.")
    for name, value, low, high in (("Weight", weight_kg, 1, 300), ("Height", height_cm, 50, 250)):
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{name} must be a finite value from {low} to {high}.")
    if sex not in ("male", "female"):
        raise ValueError("Select male or female for the reference equations.")
    if activity_level not in ACTIVITY_FACTORS or fibre_activity not in FIBRE_ACTIVITY_LEVELS:
        raise ValueError("Select valid physical and fibre activity references.")
    if dietary_preference not in DIET_OPTIONS:
        raise ValueError("Select a valid dietary preference.")
    profile = dict(age=age, sex=sex, weight_kg=float(weight_kg), height_cm=float(height_cm),
                   activity_level=activity_level, fibre_activity=fibre_activity,
                   dietary_preference=dietary_preference)
    targets = calculate_personalized_targets(age, sex, weight_kg, height_cm, activity_level, fibre_activity)
    bmi = calculate_bmi(weight_kg, height_cm)
    return dict(profile=profile, targets=targets, bmi=bmi, bmi_category=classify_bmi(bmi),
                requirements=get_nutrient_requirements(age, sex, fibre_activity))


def calculate_recipe_contributions(recipe, assessment):
    """One serving unit / submitted daily reference * 100; never actual intake.

    Percentages are not capped: an amount can exceed a daily reference. Missing,
    negative or non-finite amounts and non-positive targets remain unavailable.
    Calcium only uses the verified serving-unit alias, never calcium_mg.
    """
    nutrients = assessment["requirements"]["nutrients"]
    daily = assessment["targets"]
    fields = [
        ("Energy", "calories_per_serving", daily["daily_energy_kcal"], "kcal"),
        ("Protein", "protein_per_serving_g", nutrients["protein"]["value"], "g"),
        ("Iron", "iron_per_serving_mg", nutrients["iron"]["value"], "mg"),
        ("Calcium", "calcium_per_serving_mg", nutrients["calcium"]["value"], "mg"),
    ]
    def number(value):
        try:
            value = float(value)
            return value if math.isfinite(value) and value >= 0 else None
        except (TypeError, ValueError):
            return None
    rows = []
    for name, field, target, unit in fields:
        amount, target = number(recipe.get(field)), number(target)
        percent = amount / target * 100 if amount is not None and target is not None and target > 0 else None
        rows.append(dict(nutrient=name, amount=amount, daily_target=target, unit=unit,
                         percentage=round(percent, 2) if percent is not None else None))
    return pd.DataFrame(rows)


def calculate_personalized_targets(
    age,
    sex,
    weight_kg,
    height_cm,
    activity_level,
    fibre_activity="Sedentary work",
):
    """
    Calculate energy and nutrient targets.

    Energy: Mifflin-St Jeor plus activity factor.
    Nutrients: existing ICMR-NIN reference module.
    """

    bmr = calculate_bmr(
        weight_kg,
        height_cm,
        age,
        sex,
    )

    tdee = calculate_tdee(
        bmr,
        activity_level,
    )

    requirements = get_nutrient_requirements(
        age=age,
        sex=sex,
        fibre_activity=fibre_activity,
    )

    nutrients = requirements["nutrients"]

    return {
        "bmr_kcal": round(bmr, 2),
        "daily_energy_kcal": round(tdee, 2),
        "daily_protein_g": round(
            float(nutrients["protein"]["value"]), 2
        ),
        "daily_iron_mg": round(
            float(nutrients["iron"]["value"]), 2
        ),
        "meal_energy_kcal": round(
            tdee * MEAL_FRACTION, 2
        ),
        "meal_protein_g": round(
            float(nutrients["protein"]["value"])
            * MEAL_FRACTION, 2
        ),
        "meal_iron_mg": round(
            float(nutrients["iron"]["value"])
            * MEAL_FRACTION, 2
        ),
        "reference_source": requirements["source"],
    }


def calculate_recipe_score(
    energy,
    protein,
    iron,
    targets,
):
    """
    Score one recipe from 0 to 100.

    Energy receives a closeness score.
    Protein and iron receive capped contribution scores.

    Missing or invalid nutrient data is not scored.
    """

    values = (energy, protein, iron)

    if any(pd.isna(value) for value in values):
        return None

    try:
        energy, protein, iron = map(float, values)
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(v) for v in (energy, protein, iron)):
        return None

    if (
        energy <= 0
        or protein < 0
        or iron < 0
    ):
        return None

    energy_target = targets["meal_energy_kcal"]
    protein_target = targets["meal_protein_g"]
    iron_target = targets["meal_iron_mg"]

    if not all(math.isfinite(float(v)) and float(v) > 0 for v in (energy_target, protein_target, iron_target)):
        raise ValueError("Scoring targets must be finite and positive.")

    energy_score = max(
        0.0,
        1.0 - abs(energy - energy_target)
        / energy_target,
    )

    protein_score = min(
        protein / protein_target,
        1.0,
    )

    iron_score = min(
        iron / iron_target,
        1.0,
    )

    total_score = (
        SCORE_WEIGHTS["energy"] * energy_score
        + SCORE_WEIGHTS["protein"] * protein_score
        + SCORE_WEIGHTS["iron"] * iron_score
    ) * 100

    return {
        "score": round(total_score, 2),
        "energy_score": round(
            energy_score * 100, 2
        ),
        "protein_score": round(
            protein_score * 100, 2
        ),
        "iron_score": round(
            iron_score * 100, 2
        ),
    }


def get_personalized_recommendations(
    connection,
    age,
    sex,
    weight_kg,
    height_cm,
    activity_level,
    fibre_activity="Sedentary work",
    limit=10,
    recipe_pool=None,
    dietary_preference="All recipes",
):
    """
    Return personalized screened Indian recipes.

    Screening occurs before scoring and limiting.
    """

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
    ):
        raise ValueError(
            "Limit must be a positive integer."
        )

    targets = calculate_personalized_targets(
        age=age,
        sex=sex,
        weight_kg=weight_kg,
        height_cm=height_cm,
        activity_level=activity_level,
        fibre_activity=fibre_activity,
    )

    from src.nutrition.recipe_classification import add_dietary_information, load_recipe_classifications, filter_by_diet
    from src.nutrition.mysql_screened_recipes import screen_recipe_pool
    recipes = get_screened_mysql_recipes(connection) if recipe_pool is None else screen_recipe_pool(recipe_pool)
    if "dietary_status" not in recipes.columns:
        recipes = add_dietary_information(recipes, load_recipe_classifications())
    recipes = filter_by_diet(recipes, dietary_preference)

    required_columns = [
        "recipe_code",
        "recipe_name",
        "calories_per_serving",
        "protein_per_serving_g",
        "iron_per_serving_mg",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in recipes.columns
    ]

    if missing_columns and not recipes.empty:
        raise ValueError(
            f"Missing recipe columns: {missing_columns}"
        )

    if recipes.empty:
        return targets, pd.DataFrame(
            columns=required_columns
            + [
                "personalized_score",
                "energy_score",
                "protein_score",
                "iron_score",
            ]
        )

    recipes = recipes.copy()

    nutrient_columns = [
        "calories_per_serving",
        "protein_per_serving_g",
        "iron_per_serving_mg",
    ]

    for column in nutrient_columns:
        recipes[column] = pd.to_numeric(
            recipes[column],
            errors="coerce",
        )

    recipes = recipes.dropna(
        subset=nutrient_columns
    )

    recipes = recipes[
        (recipes["calories_per_serving"] > 0)
        & (recipes["protein_per_serving_g"] >= 0)
        & (recipes["iron_per_serving_mg"] >= 0)
    ].copy()

    scored_rows = []

    for _, recipe in recipes.iterrows():
        result = calculate_recipe_score(
            energy=recipe["calories_per_serving"],
            protein=recipe["protein_per_serving_g"],
            iron=recipe["iron_per_serving_mg"],
            targets=targets,
        )

        if result is None:
            continue

        row = recipe.to_dict()

        row["personalized_score"] = result["score"]
        row["energy_score"] = result["energy_score"]
        row["protein_score"] = result["protein_score"]
        row["iron_score"] = result["iron_score"]

        scored_rows.append(row)

    if not scored_rows:
        return targets, pd.DataFrame(
            columns=required_columns
            + [
                "personalized_score",
                "energy_score",
                "protein_score",
                "iron_score",
            ]
        )

    ranked = pd.DataFrame(scored_rows)

    ranked = ranked.sort_values(
        by=[
            "personalized_score",
            "protein_score",
            "recipe_code",
        ],
        ascending=[False, False, True],
    )

    ranked = ranked.head(limit).reset_index(
        drop=True
    )

    numeric_columns = ranked.select_dtypes(
        include="number"
    ).columns

    ranked[numeric_columns] = ranked[
        numeric_columns
    ].round(2)

    return targets, ranked
