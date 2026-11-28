
from src.nutrition.validated_recipes import (
    load_validated_recipes,
    get_eligible_recipe_codes,
)


def main():
    recipes = load_validated_recipes()

    eligible_codes = get_eligible_recipe_codes()

    print("\nVALIDATED RECIPE TEST")
    print("-" * 40)

    print("Eligible recipes:", len(recipes))
    print("Unique recipe codes:", len(eligible_codes))

    print("\nSample eligible recipes:")

    print(
        recipes[
            [
                "recipe_code",
                "energy_kcal",
                "protein_g",
                "iron_mg",
            ]
        ]
        .head(10)
        .round(2)
        .to_string(index=False)
    )

    print("\nTest completed successfully!")


if __name__ == "__main__":
    main()
