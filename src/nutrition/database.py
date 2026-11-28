
import os

import pandas as pd
import pymysql
from pymysql.cursors import DictCursor


def get_connection():
    """
    Connect to the AI Nutrition Assistant database.

    Password is supplied through an environment variable.
    """

    password = os.environ.get("NUTRITION_DB_PASSWORD")

    if not password:
        raise ValueError(
            "NUTRITION_DB_PASSWORD is not set. Set it in the terminal environment before launching NutriPath."
        )

    return pymysql.connect(
        host="127.0.0.1",
        port=3306,
        user="nutrition_app",
        password=password,
        database="ai_nutrition_assistant",
        charset="utf8mb4",
        cursorclass=DictCursor,
        connect_timeout=10,
    )


def get_recipes(
    min_calories=150,
    max_calories=400,
    min_protein=8,
    limit=20,
):
    """
    Retrieve Indian recipes matching nutritional filters.

    Energy and protein values are per serving.
    """

    if min_calories < 0:
        raise ValueError(
            "Minimum calories cannot be negative."
        )

    if max_calories < min_calories:
        raise ValueError(
            "Maximum calories must be >= minimum calories."
        )

    if min_protein < 0:
        raise ValueError(
            "Minimum protein cannot be negative."
        )

    if not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise ValueError(
            "Limit must be an integer from 1 to 1000."
        )

    query = """
        SELECT
            r.recipe_code,
            r.recipe_name,
            ROUND(n.unit_serving_energy_kcal, 2)
                AS calories_per_serving,
            ROUND(n.unit_serving_protein_g, 2)
                AS protein_per_serving_g,
            ROUND(n.unit_serving_iron_mg, 2)
                AS iron_per_serving_mg
        FROM recipe_master AS r
        JOIN recipe_nutrients AS n
            ON r.recipe_code = n.recipe_code
        WHERE n.unit_serving_energy_kcal
              BETWEEN %s AND %s
          AND n.unit_serving_protein_g >= %s
        ORDER BY
            n.unit_serving_protein_g DESC,
            r.recipe_name ASC
        LIMIT %s
    """

    parameters = (
        min_calories,
        max_calories,
        min_protein,
        limit,
    )

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(query, parameters)
            records = cursor.fetchall()

        return pd.DataFrame(
            records,
            columns=[
                "recipe_code",
                "recipe_name",
                "calories_per_serving",
                "protein_per_serving_g",
                "iron_per_serving_mg",
            ],
        )

    finally:
        connection.close()


def count_matching_recipes(
    min_calories=150,
    max_calories=400,
    min_protein=8,
):
    """
    Count recipes that match nutritional filters.
    """

    query = """
        SELECT COUNT(*) AS matching_recipes
        FROM recipe_nutrients
        WHERE unit_serving_energy_kcal
              BETWEEN %s AND %s
          AND unit_serving_protein_g >= %s
    """

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                query,
                (
                    min_calories,
                    max_calories,
                    min_protein,
                ),
            )

            result = cursor.fetchone()

        return result["matching_recipes"]

    finally:
        connection.close()
