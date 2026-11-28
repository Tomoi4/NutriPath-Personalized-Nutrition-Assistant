
-- PHASE 6: STEP 1
-- Explore the imported INDB dataset

USE ai_nutrition_assistant;

-- Query 1: View the first 10 Indian recipes
SELECT *
FROM recipe_master
LIMIT 10;


-- Query 2: View the first 10 nutrient records
SELECT
    recipe_code,
    food_name,
    energy_kcal,
    protein_g,
    carb_g,
    fat_g,
    fibre_g,
    calcium_mg,
    iron_mg
FROM recipe_nutrients
LIMIT 10;


-- Query 3: View the first 10 ingredient records
SELECT *
FROM recipe_ingredients
LIMIT 10;


-- Query 4: View the first 10 serving records
SELECT *
FROM recipe_servings
LIMIT 10;


-- Query 5: Confirm imported record counts
SELECT
    (SELECT COUNT(*) FROM recipe_master)
        AS total_recipes,
    (SELECT COUNT(*) FROM recipe_nutrients)
        AS total_nutrients,
    (SELECT COUNT(*) FROM recipe_ingredients)
        AS total_ingredients,
    (SELECT COUNT(*) FROM recipe_servings)
        AS total_servings,
    (SELECT COUNT(*) FROM recipe_links)
        AS total_links;




-- PHASE 6: STEP 2
-- Top 10 high-protein Indian recipes
-- Display nutrient values with 2 decimal places

USE ai_nutrition_assistant;

SELECT
    r.recipe_name,
    ROUND(n.protein_g, 2) AS protein_g,
    ROUND(n.energy_kcal, 2) AS energy_kcal,
    ROUND(n.carb_g, 2) AS carb_g,
    ROUND(n.fat_g, 2) AS fat_g
FROM recipe_master AS r
JOIN recipe_nutrients AS n
    ON r.recipe_code = n.recipe_code
WHERE n.protein_g IS NOT NULL
ORDER BY n.protein_g DESC
LIMIT 10;
