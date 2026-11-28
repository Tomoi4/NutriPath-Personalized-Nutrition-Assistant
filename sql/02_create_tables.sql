
USE ai_nutrition_assistant;

-- 1. Master table: one row per recipe
CREATE TABLE IF NOT EXISTS recipe_master (
    recipe_code VARCHAR(30) PRIMARY KEY,
    recipe_name VARCHAR(500)
);

-- 2. Nutritional values
CREATE TABLE IF NOT EXISTS recipe_nutrients (
    recipe_code VARCHAR(30) PRIMARY KEY,
    food_name VARCHAR(500),
    energy_kcal DOUBLE,
    protein_g DOUBLE,
    carb_g DOUBLE,
    fat_g DOUBLE,
    fibre_g DOUBLE,
    calcium_mg DOUBLE,
    iron_mg DOUBLE,
    unit_serving_energy_kcal DOUBLE,
    unit_serving_protein_g DOUBLE,
    unit_serving_iron_mg DOUBLE,

    FOREIGN KEY (recipe_code)
        REFERENCES recipe_master(recipe_code)
);

-- 3. Ingredients: multiple rows per recipe
CREATE TABLE IF NOT EXISTS recipe_ingredients (
    ingredient_id INT AUTO_INCREMENT PRIMARY KEY,
    recipe_code VARCHAR(30),
    ingredient_name VARCHAR(500),
    amount DOUBLE,
    unit VARCHAR(100),

    FOREIGN KEY (recipe_code)
        REFERENCES recipe_master(recipe_code)
);

-- 4. Serving sizes
CREATE TABLE IF NOT EXISTS recipe_servings (
    recipe_code VARCHAR(30) PRIMARY KEY,
    no_of_servings DOUBLE,
    size_of_servings VARCHAR(100),
    servings_unit VARCHAR(100),

    FOREIGN KEY (recipe_code)
        REFERENCES recipe_master(recipe_code)
);

-- 5. Recipe reference links
CREATE TABLE IF NOT EXISTS recipe_links (
    link_id INT AUTO_INCREMENT PRIMARY KEY,
    recipe_code VARCHAR(30),
    recipe_url TEXT,

    FOREIGN KEY (recipe_code)
        REFERENCES recipe_master(recipe_code)
);
