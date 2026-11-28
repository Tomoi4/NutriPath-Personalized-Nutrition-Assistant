
import pandas as pd

from src.nutrition.validated_recipes import (
    get_eligible_recipe_codes,
)


def filter_screened_recommendations(recipes_df):
    """
    Keep only recipes that passed nutrient screening.

    The input should be a DataFrame returned by
    the existing MySQL recommendation function.
    """

    if not isinstance(recipes_df, pd.DataFrame):
        raise TypeError(
            "Expected a pandas DataFrame."
        )

    if "recipe_code" not in recipes_df.columns:
        raise ValueError(
            "Missing required column: recipe_code"
        )

    eligible_codes = get_eligible_recipe_codes()

    filtered = recipes_df[
        recipes_df["recipe_code"]
        .astype(str)
        .isin(eligible_codes)
    ].copy()

    return filtered.reset_index(drop=True)


def rank_screened_recipes(
    recipes_df,
    sort_by="protein_per_serving_g",
    ascending=False,
    limit=10,
):
    """
    Filter and rank screened recipes.
    """

    filtered = filter_screened_recommendations(
        recipes_df
    )

    if sort_by not in filtered.columns:
        raise ValueError(
            f"Column not found: {sort_by}"
        )

    ranked = filtered.sort_values(
        by=sort_by,
        ascending=ascending,
    )

    return ranked.head(limit).reset_index(drop=True)
