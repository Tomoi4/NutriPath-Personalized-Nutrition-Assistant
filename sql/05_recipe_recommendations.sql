
-- PHASE 6: STEP 4
-- Query 1: Examine nutrient values per serving

USE ai_nutrition_assistant;

SELECT
    r.recipe_name,
    ROUND(n.energy_kcal, 2) AS energy_kcal,
    ROUND(n.unit_serving_energy_kcal, 2)
        AS serving_energy_kcal,
    ROUND(n.protein_g, 2) AS protein_g,
    ROUND(n.unit_serving_protein_g, 2)
        AS serving_protein_g,
    ROUND(n.iron_mg, 2) AS iron_mg,
    ROUND(n.unit_serving_iron_mg, 2)
        AS serving_iron_mg
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.unit_serving_energy_kcal IS NOT NULL
  AND n.unit_serving_protein_g IS NOT NULL
ORDER BY r.recipe_name
LIMIT 15;



-- Query 2: Recipes with 150-400 kcal per serving

SELECT
    r.recipe_name,
    ROUND(n.unit_serving_energy_kcal, 2)
        AS calories_per_serving,
    ROUND(n.unit_serving_protein_g, 2)
        AS protein_per_serving_g
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.unit_serving_energy_kcal
      BETWEEN 150 AND 400
ORDER BY n.unit_serving_energy_kcal ASC
LIMIT 20;



-- Query 3: Recipes with at least 8 g protein
-- and 150-400 kcal per serving

SELECT
    r.recipe_name,
    ROUND(n.unit_serving_energy_kcal, 2)
        AS calories_per_serving,
    ROUND(n.unit_serving_protein_g, 2)
        AS protein_per_serving_g
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.unit_serving_energy_kcal
      BETWEEN 150 AND 400
  AND n.unit_serving_protein_g >= 8
ORDER BY n.unit_serving_protein_g DESC
LIMIT 20;



-- Query 4: Protein-focused recipes with iron
-- All nutritional values are per serving

SELECT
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
      BETWEEN 150 AND 400
  AND n.unit_serving_protein_g >= 8
  AND n.unit_serving_iron_mg IS NOT NULL
ORDER BY n.unit_serving_iron_mg DESC
LIMIT 20;




-- Query 5: Count recipes meeting the filters

SELECT
    COUNT(*) AS matching_recipes
FROM recipe_nutrients
WHERE unit_serving_energy_kcal
      BETWEEN 150 AND 400
  AND unit_serving_protein_g >= 8;
