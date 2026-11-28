
from src.nutrition.database import (
    get_recipes,
    count_matching_recipes,
)


def main():
    print("=" * 60)
    print("AI NUTRITION ASSISTANT")
    print("PHASE 6 - MYSQL RECIPE QUERY TEST")
    print("=" * 60)

    min_calories = 150
    max_calories = 400
    min_protein = 8

    print("\nSelected filters:")
    print(f"Minimum calories: {min_calories}")
    print(f"Maximum calories: {max_calories}")
    print(f"Minimum protein: {min_protein} g")

    print("\nConnecting to MySQL...")

    try:
        total = count_matching_recipes(
            min_calories=min_calories,
            max_calories=max_calories,
            min_protein=min_protein,
        )

        print("\nConnection successful!")
        print(f"Total matching recipes: {total}")

        recipes = get_recipes(
            min_calories=min_calories,
            max_calories=max_calories,
            min_protein=min_protein,
            limit=10,
        )

        print("\nTop 10 matching Indian recipes:")
        print("-" * 60)

        if recipes.empty:
            print("No recipes matched the filters.")
        else:
            print(
                recipes.to_string(
                    index=False,
                    float_format=lambda x: f"{x:.2f}",
                )
            )

        print("\nTest completed successfully!")

    except Exception as error:
        print("\nTest failed:")
        print(type(error).__name__, "-", error)


if __name__ == "__main__":
    main()
