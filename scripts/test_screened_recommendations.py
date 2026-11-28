
import pandas as pd

from src.nutrition.screened_recommendations import (
    filter_screened_recommendations,
    rank_screened_recipes,
)


def main():
    print("\nSCREENED RECOMMENDATION TEST")
    print("-" * 45)

    sample = pd.DataFrame([
        {
            "recipe_code": "ASC001",
            "recipe_name": "Sample Recipe 1",
            "protein_per_serving_g": 5.0,
        },
        {
            "recipe_code": "BFP066",
            "recipe_name": "Consomme au julienne",
            "protein_per_serving_g": 96.18,
        },
        {
            "recipe_code": "ASC002",
            "recipe_name": "Sample Recipe 2",
            "protein_per_serving_g": 8.0,
        },
    ])

    screened = filter_screened_recommendations(
        sample
    )

    print("Original recipes:", len(sample))
    print("After screening:", len(screened))

    print("\nScreened recipes:")
    print(screened.to_string(index=False))

    ranked = rank_screened_recipes(
        sample,
        sort_by="protein_per_serving_g",
        ascending=False,
        limit=10,
    )

    print("\nRanked screened recipes:")
    print(ranked.to_string(index=False))

    assert "BFP066" not in set(
        ranked["recipe_code"]
    ), "Flagged recipe was not excluded!"

    print("\nTest completed successfully!")


if __name__ == "__main__":
    main()
