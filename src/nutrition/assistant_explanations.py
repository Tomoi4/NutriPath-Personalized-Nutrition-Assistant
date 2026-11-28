"""Deterministic educational wording from actual NutriPath results; no LLM calls."""
import json
import math

EDUCATIONAL_ANSWERS = {
    "What does BMI mean?": "BMI compares your weight with your height. NutriPath uses the existing Indian BMI ranges. It is a screening measure, not a diagnosis or a direct measurement of body fat.",
    "Why do I need calories?": "Calories describe energy. Your body uses energy for everyday functions and activity. The daily number here is an estimate from your body measurements and selected activity level, not a record of what you have eaten.",
    "What does protein do?": "Protein helps maintain and repair body tissues. The daily reference is a guide for the app's general-adult scope, not a test of whether you have a deficiency.",
    "Why is iron important?": "Iron helps your body transport oxygen. Your reference is an estimated daily amount; NutriPath cannot diagnose iron deficiency from this number.",
    "How are recipes recommended?": "NutriPath first checks recipe nutrient data and your dietary choice, then compares energy, protein and iron with your saved assessment. The score is a transparent matching rule, not a medical rating or a record of food you ate.",
    "What does RDA mean?": "RDA means Recommended Dietary Allowance: a daily nutrient reference intended for healthy people in a defined group. It is different from actual food intake. EAR and AI are other reference types and are not interchangeable with RDA.",
}


def number(value, unit=""):
    try:
        value = float(value)
        if not math.isfinite(value):
            return "Data unavailable"
        return f"{value:,.2f}" + (f" {unit}" if unit else "")
    except (ValueError, TypeError):
        return "Data unavailable"


def health_summary(assessment):
    nutrients = assessment["requirements"]["nutrients"]
    return (
        f"Based on the profile you submitted, your estimated daily energy need is {number(assessment['targets']['daily_energy_kcal'])} calories. "
        f"Your BMI is {number(assessment['bmi'])}, which falls in the Indian '{assessment['bmi_category']}' range. BMI is a screening measure, not a diagnosis. "
        f"Your daily references are {number(nutrients['protein']['value'], 'grams of protein')}, "
        f"{number(nutrients['iron']['value'], 'milligrams of iron')} and {number(nutrients['calcium']['value'], 'milligrams of calcium')}. "
        "These are estimates and reference amounts, not food you have consumed or evidence of a deficiency."
    )


def recipe_explanation(recipe, assessment=None):
    unit = recipe.get("servings_unit")
    unit = unit if isinstance(unit, str) and unit.strip() else "named serving unit"
    words = f"One {unit} of this recipe has about {number(recipe.get('calories_per_serving'))} calories, {number(recipe.get('protein_per_serving_g'), 'grams of protein')} and {number(recipe.get('iron_per_serving_mg'), 'milligrams of iron')}."
    if assessment is None:
        return words + " These recipe values are for browsing, not a personalized recommendation."
    from src.nutrition.personalized_recommendations import calculate_recipe_contributions
    data = calculate_recipe_contributions(recipe, assessment).set_index("nutrient")
    protein = data.loc["Protein", "percentage"]
    words = f"This recipe received a {number(recipe.get('personalized_score'))} out of 100 nutritional match score for your saved assessment. " + words
    if protein is not None and math.isfinite(float(protein)):
        words += f" If eaten, that one serving would supply about {number(protein)}% of your daily protein reference."
    return words + " The match score, a possible daily contribution and actual food intake are different things. Selecting this recipe does not record it as eaten."


def review_explanations(recipe):
    encoded = recipe.get("review_details")
    try:
        details = json.loads(encoded) if isinstance(encoded, str) else []
    except (ValueError, TypeError):
        details = []
    messages = []
    for detail in details if isinstance(details, list) else []:
        if not isinstance(detail, dict):
            continue
        name = detail.get("original_name")
        standard = detail.get("standard_name")
        reason = detail.get("reason", "The available information is insufficient.")
        kind = "Missing data" if detail.get("reason_type") == "missing_data" else "Unclear ingredient identity"
        if name:
            messages.append(f"We couldn't confidently classify the original ingredient '{name}'. {reason} ({kind}.)")
        elif standard:
            messages.append(f"The original ingredient name is missing. The dataset's standardized description is '{standard}'. {reason} (Missing data.)")
        else:
            messages.append("We couldn't confidently verify this recipe's dietary category from the available ingredient information. " + reason + " (Missing data.)")
    return messages or ["We couldn't confidently verify this recipe's dietary category from the available ingredient information."]
