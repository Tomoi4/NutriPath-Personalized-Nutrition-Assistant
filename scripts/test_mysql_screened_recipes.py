
import pandas as pd

from src.nutrition.mysql_screened_recipes import (
    get_screened_mysql_recipes,
    rank_mysql_recipes,
)

from src.nutrition.validated_recipes import (
    get_eligible_recipe_codes,
)


from src.nutrition.database import get_connection


def main():
    print("\nREAL MYSQL RECIPE SCREENING TEST")
    print("-" * 50)

    connection = get_connection()

    try:
        # Count all imported recipes.
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) AS total "
                "FROM recipe_master"
            )
            total = cursor.fetchone()["total"]

        # Retrieve actual MySQL recipes after validation.
        screened = get_screened_mysql_recipes(connection)

        # Rank only the screened recipes.
        ranked = rank_mysql_recipes(
            connection,
            sort_by="protein_per_serving_g",
            ascending=False,
            limit=10,
        )

        eligible_codes = set(
            get_eligible_recipe_codes()
        )

        print("Total MySQL recipes:", total)
        print("Eligible recipe codes:", len(eligible_codes))
        print("Screened MySQL recipes:", len(screened))

        print("\nTop 10 validated recipes:")
        print("-" * 50)

        columns = [
            "recipe_code",
            "recipe_name",
            "calories_per_serving",
            "protein_per_serving_g",
            "iron_per_serving_mg",
        ]

        print(
            ranked[columns].to_string(
                index=False,
                float_format=lambda x: f"{x:.2f}",
            )
        )

        # Confirm screening is applied correctly.
        assert set(screened["recipe_code"]).issubset(
            eligible_codes
        ), "Ineligible recipes found!"

        assert set(ranked["recipe_code"]).issubset(
            eligible_codes
        ), "Ranking contains ineligible recipes!"

        assert len(ranked) <= 10

        print("\nAll validation checks passed!")
        print("Real MySQL screening test successful!")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
