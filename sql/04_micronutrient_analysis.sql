
-- PHASE 6: STEP 3
-- Query 1: Top 10 iron-rich Indian recipes

USE ai_nutrition_assistant;

SELECT
    r.recipe_name,
    ROUND(n.iron_mg, 2) AS iron_mg,
    ROUND(n.protein_g, 2) AS protein_g,
    ROUND(n.energy_kcal, 2) AS energy_kcal
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.iron_mg IS NOT NULL
ORDER BY n.iron_mg DESC
LIMIT 10;



-- Query 2: Top 10 calcium-rich Indian recipes

SELECT
    r.recipe_name,
    ROUND(n.calcium_mg, 2) AS calcium_mg,
    ROUND(n.protein_g, 2) AS protein_g,
    ROUND(n.energy_kcal, 2) AS energy_kcal
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.calcium_mg IS NOT NULL
ORDER BY n.calcium_mg DESC
LIMIT 10;



-- Query 3: Recipes containing both iron and calcium

SELECT
    r.recipe_name,
    ROUND(n.iron_mg, 2) AS iron_mg,
    ROUND(n.calcium_mg, 2) AS calcium_mg,
    ROUND(n.protein_g, 2) AS protein_g,
    ROUND(n.energy_kcal, 2) AS energy_kcal
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.iron_mg >= 5
  AND n.calcium_mg >= 100
ORDER BY n.iron_mg DESC, n.calcium_mg DESC
LIMIT 20;




-- Query 4: Average iron and calcium content

SELECT
    COUNT(*) AS total_recipes,
    ROUND(AVG(iron_mg), 2) AS avg_iron_mg,
    ROUND(AVG(calcium_mg), 2) AS avg_calcium_mg,
    ROUND(MIN(iron_mg), 2) AS min_iron_mg,
    ROUND(MAX(iron_mg), 2) AS max_iron_mg,
    ROUND(MIN(calcium_mg), 2) AS min_calcium_mg,
    ROUND(MAX(calcium_mg), 2) AS max_calcium_mg
FROM recipe_nutrients;
