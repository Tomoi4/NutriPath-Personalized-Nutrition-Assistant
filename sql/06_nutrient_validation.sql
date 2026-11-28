
-- PHASE 8: STEP 1
-- Validate energy and protein consistency
-- in the Indian Nutrient Databank.

USE ai_nutrition_assistant;

-- Query 1: Find recipes where protein alone
-- contributes more energy than reported.

SELECT
    r.recipe_code,
    r.recipe_name,
    ROUND(n.unit_serving_energy_kcal, 2)
        AS reported_calories,
    ROUND(n.unit_serving_protein_g, 2)
        AS reported_protein_g,
    ROUND(
        n.unit_serving_protein_g * 4,
        2
    ) AS protein_calories,
    ROUND(
        (n.unit_serving_protein_g * 4)
        - n.unit_serving_energy_kcal,
        2
    ) AS calorie_difference
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.unit_serving_energy_kcal IS NOT NULL
  AND n.unit_serving_protein_g IS NOT NULL
  AND n.unit_serving_protein_g > 0
  AND n.unit_serving_protein_g * 4
      > n.unit_serving_energy_kcal
ORDER BY calorie_difference DESC;




-- Query 2: Count inconsistent recipes.

SELECT
    COUNT(*) AS total_recipes_checked,

    SUM(
        CASE
            WHEN unit_serving_energy_kcal IS NOT NULL
             AND unit_serving_protein_g IS NOT NULL
             AND unit_serving_protein_g > 0
             AND unit_serving_protein_g * 4
                 > unit_serving_energy_kcal
            THEN 1
            ELSE 0
        END
    ) AS inconsistent_recipes

FROM recipe_nutrients;



-- Query 3: Compare original nutrient values
-- with serving-based nutrient values.

SELECT
    r.recipe_code,
    r.recipe_name,

    ROUND(n.energy_kcal, 2)
        AS original_energy_kcal,

    ROUND(n.protein_g, 2)
        AS original_protein_g,

    ROUND(n.unit_serving_energy_kcal, 2)
        AS serving_energy_kcal,

    ROUND(n.unit_serving_protein_g, 2)
        AS serving_protein_g

FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code

WHERE r.recipe_code IN (
    'BFP066',
    'BFP067',
    'BFP065'
);



-- PHASE 8: STEP 2
-- Query 4: Examine serving-size information

USE ai_nutrition_assistant;

SELECT
    r.recipe_code,
    r.recipe_name,

    s.no_of_servings,
    ROUND(s.size_of_servings, 2)
        AS size_of_servings,
    s.servings_unit,

    ROUND(n.energy_kcal, 2)
        AS original_energy_kcal,

    ROUND(n.protein_g, 2)
        AS original_protein_g,

    ROUND(n.unit_serving_energy_kcal, 2)
        AS serving_energy_kcal,

    ROUND(n.unit_serving_protein_g, 2)
        AS serving_protein_g

FROM recipe_master AS r

JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code

LEFT JOIN recipe_servings AS s
    ON r.recipe_code = s.recipe_code

WHERE r.recipe_code IN (
    'BFP065',
    'BFP066',
    'BFP067'
)

ORDER BY r.recipe_code;



-- Query 5: Compare energy from
-- protein, carbohydrate and fat

SELECT
    r.recipe_code,
    r.recipe_name,

    ROUND(n.energy_kcal, 2)
        AS reported_energy_kcal,

    ROUND(n.protein_g, 2)
        AS protein_g,

    ROUND(n.carb_g, 2)
        AS carbohydrate_g,

    ROUND(n.fat_g, 2)
        AS fat_g,

    ROUND(
        (n.protein_g * 4)
        + (n.carb_g * 4)
        + (n.fat_g * 9),
        2
    ) AS estimated_macro_energy_kcal

FROM recipe_master AS r

JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code

WHERE r.recipe_code IN (
    'BFP065',
    'BFP066',
    'BFP067'
)

ORDER BY r.recipe_code;
