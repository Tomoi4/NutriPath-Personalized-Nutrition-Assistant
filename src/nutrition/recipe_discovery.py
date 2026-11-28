"""Combine screened recipe browsing and personalized recipe discovery.

All dietary filters apply before the final recommendation limit. A small
similarity penalty improves variety without changing original nutrition scores.
"""
import re
import math
import pandas as pd

from src.nutrition.mysql_screened_recipes import get_screened_mysql_recipes, get_screened_file_recipes
from src.nutrition.personalized_recommendations import get_personalized_recommendations, calculate_recipe_score, SCORE_WEIGHTS
from src.nutrition.recipe_classification import (
    add_dietary_information, _normalize, _text,
    filter_by_diet,
    load_recipe_classifications,
)


def screened_recipe_pool(connection, dietary_preference="All recipes"):
    recipes = get_screened_file_recipes() if connection is None else get_screened_mysql_recipes(connection)
    classes = load_recipe_classifications()
    return filter_by_diet(add_dietary_information(recipes, classes), dietary_preference)


def _filter_food(pool, food_category):
    if food_category:
        return pool[pool["food_category"].eq(food_category)].copy()
    return pool


def explore_recipes(
    connection, *, dietary_preference="All recipes", search="",
    min_calories=0.0, max_calories=5000.0, min_protein=0.0, min_iron=0.0,
    sort_by="calories_per_serving", ascending=True, limit=10, food_category=None,
):
    """Filter the screened pool without computing personalized match scores.

    Search is a literal, case-insensitive recipe-name substring. All thresholds
    use one named INDB serving unit. Return total matches and displayed rows.
    """
    thresholds = (min_calories, max_calories, min_protein, min_iron)
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) or v < 0 for v in thresholds):
        raise ValueError("Nutrient filters must be finite, non-negative numbers.")
    if min_calories > max_calories:
        raise ValueError("Minimum energy cannot exceed maximum energy.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("Limit must be an integer between 1 and 100.")
    if sort_by not in {"recipe_name", "calories_per_serving", "protein_per_serving_g", "iron_per_serving_mg"}:
        raise ValueError("Unsupported recipe sort attribute.")
    if not isinstance(search, str):
        raise ValueError("Recipe name search must be text.")
    pool = _filter_food(screened_recipe_pool(connection, dietary_preference), food_category)
    matching = pool[
        pool["recipe_name"].str.contains(search.strip(), case=False, regex=False, na=False)
        & pool["calories_per_serving"].between(min_calories, max_calories)
        & pool["protein_per_serving_g"].ge(min_protein)
        & pool["iron_per_serving_mg"].ge(min_iron)
    ].copy()
    ranked = matching.sort_values([sort_by, "recipe_code"], ascending=[ascending, True])
    return len(matching), ranked.head(limit).reset_index(drop=True)


def _name_tokens(name):
    return set(re.findall(r"[a-z]{3,}", str(name).lower())) - {
        "with", "and", "the", "curry", "indian", "recipe"
    }


def _diverse_top(recipes, limit):
    """Greedy re-rank with at most a 6-point repeated-name-token penalty."""
    remaining = recipes.sort_values(
        ["personalized_score", "recipe_code"], ascending=[False, True]
    ).to_dict("records")
    chosen = []
    selected_tokens = []
    while remaining and len(chosen) < limit:
        def adjusted(row):
            tokens = _name_tokens(row["recipe_name"])
            overlap = max(
                (len(tokens & prev) / len(tokens | prev) if tokens | prev else 0.0
                 for prev in selected_tokens),
                default=0.0,
            )
            return float(row["personalized_score"]) - 6.0 * overlap
        best_idx = max(
            range(len(remaining)),
            key=lambda i: (adjusted(remaining[i]), float(remaining[i]["personalized_score"]),
                           str(remaining[i]["recipe_code"])),
        )
        row = remaining.pop(best_idx)
        row["diversity_adjusted_score"] = round(adjusted(row), 2)
        chosen.append(row)
        selected_tokens.append(_name_tokens(row["recipe_name"]))
    return pd.DataFrame(chosen, columns=list(recipes.columns) + ["diversity_adjusted_score"])


def discover_personalized(
    connection, *, age, sex, weight_kg, height_cm, activity_level,
    fibre_activity="Sedentary work", dietary_preference="All recipes", limit=10, food_category=None,
):
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 100:
        raise ValueError("Limit must be an integer between 1 and 100.")
    pool = _filter_food(screened_recipe_pool(connection, dietary_preference), food_category)
    # Dietary restriction and nutrient screening precede every score.
    targets, scored = get_personalized_recommendations(
        connection=connection, age=age, sex=sex, weight_kg=weight_kg,
        height_cm=height_cm, activity_level=activity_level,
        fibre_activity=fibre_activity, limit=100000, recipe_pool=pool,
        dietary_preference=dietary_preference,
    )
    if scored.empty:
        return targets, scored
    return targets, _diverse_top(scored, limit)

def recipe_card_ingredients(details):
    """Rank documented ingredients by dish name, dietary role and comparable quantity."""
    title = _normalize(" ".join(_text(details["names"].get(key)) for key in ("recipe_name", "recipe_name_org")))
    title_words = set(title.split())
    records = details["ingredients"].to_dict("records")
    totals = {}
    for item in records:
        unit = _text(item["unit"]).casefold()
        amount = pd.to_numeric(item["amount"], errors="coerce")
        item["rank_amount"] = amount if pd.notna(amount) and math.isfinite(amount) and amount > 0 else 0
        if unit in {"g", "ml"}:
            totals[unit] = totals.get(unit, 0) + item["rank_amount"]
    display = {}
    for item in records:
        label = _text(item["original"]) or _text(item["standard"])
        key = _normalize(label)
        if not key:
            continue
        standard = _normalize(_text(item["standard"]))
        anchor_words = set(key.split()) - {"of", "or", "and", "fresh", "whole", "powder", "leaves", "chopped", "grated", "shredded"}
        name_match = bool(anchor_words & title_words) or bool(standard and standard.split()[0] in title_words)
        staple = not re.match(r"^(?:salt|water|oil|fat|sugar|pepper|chilli flakes|bread crumbs?|maida|refined wheat flour)\b", key)
        flags = set(item["indicators"].split(", "))
        dietary = item["diet_evidence"] in {"egg", "non_vegetarian"} or "Dairy" in flags
        unit = _text(item["unit"]).casefold()
        share = item["rank_amount"] / totals[unit] if totals.get(unit) else 0
        stock = bool(re.search(r"\b(?:stock|broth|bouillon)\b", key))
        priority = (name_match and not stock, dietary and not stock, share)
        candidate = dict(label=label, status=item["diet_evidence"], dairy="Dairy" in flags,
                         defining_dairy=bool(re.search(r"\b(?:milk|paneer|curd|cheese|buttermilk|khoya|mawa)\b", key + " " + standard)),
                         featured=name_match or dietary or staple, priority=priority)
        if key not in display or priority > display[key]["priority"]:
            display[key] = candidate
    ranked = sorted(display.values(), key=lambda item: item["priority"], reverse=True)
    return [item["label"] for item in display.values()], [item for item in ranked if item["featured"]]


def explain_recipe(row, ingredients, preference, targets=None):
    """Explain observed compatibility and existing score contributions."""
    def examples(predicate, limit=3):
        return ", ".join([item["label"] for item in ingredients if predicate(item)][:limit])

    status = row.get("dietary_status")
    status = status if isinstance(status, str) else ""
    dairy = row.get("dairy_based")
    if preference == "Dairy-Based" and pd.notna(dairy) and dairy:
        names = examples(lambda item: item["dairy"] and item["defining_dairy"])
        dietary = f"Defining dairy ingredients include {names}, matching your dairy-based preference." if names else "This preparation matches your dairy-based preference."
    elif status == "Vegetarian":
        names = examples(lambda item: item["status"] == "vegetarian")
        context = "Matches your vegetarian preference" if preference == "Vegetarian" else "Classified as vegetarian"
        dietary = f"{context} with ingredients such as {names}." if names else f"{context} based on the available records."
    elif status in {"Contains Egg", "Non-Vegetarian"}:
        egg = status == "Contains Egg"
        names = examples(lambda item: item["status"] == ("egg" if egg else "non_vegetarian"), 2)
        label = "eggetarian" if egg else "non-vegetarian"
        context = f", matching your {label} preference" if preference.casefold() == label else ""
        other = examples(lambda item: item["dairy"] and item["defining_dairy"], 2) if egg else examples(
            lambda item: item["status"] == "egg", 1)
        ingredients_text = f"{names} alongside {other}" if other else names
        dietary = f"Contains {ingredients_text}{context}." if names else f"Classified as {label} from the available recipe evidence."
    else:
        names = examples(lambda item: True)
        dietary = f"Recorded ingredients include {names}." if names else "Dietary compatibility could not be established from the records."

    fields = (("energy", "calories_per_serving", "meal_energy_kcal", "kcal"),
              ("protein", "protein_per_serving_g", "meal_protein_g", "g"),
              ("iron", "iron_per_serving_mg", "meal_iron_mg", "mg"))
    if targets:
        score = calculate_recipe_score(*(row.get(field) for _, field, _, _ in fields), targets)
        if score:
            strongest = sorted(fields, key=lambda item: SCORE_WEIGHTS[item[0]] * score[f"{item[0]}_score"], reverse=True)[:2]
            parts = [f"{label} {row[field]:,.2f} {unit} (target {targets[target]:,.2f} {unit})"
                     for label, field, target, unit in strongest]
            return dietary + f" Its per-unit nutrient score is {score['score']:.2f}/100, led by " + " and ".join(parts) + " against your illustrative targets."
    serving = _text(row.get("servings_unit"))
    protein = pd.to_numeric(row.get("protein_per_serving_g"), errors="coerce")
    if serving and pd.notna(protein) and math.isfinite(protein):
        return dietary + f" The published protein value is {protein:,.2f} g per {serving}."
    return dietary
