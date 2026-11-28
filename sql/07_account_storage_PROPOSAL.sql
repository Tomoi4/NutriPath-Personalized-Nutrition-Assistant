-- User-approved additive account migration. Reviewed; not executed by the agent.
-- Agent database access unavailable on 19 November 2026. Use reviewed Workbench steps.
-- Adds account storage only; does not alter recipes, credentials or nutrition data.
-- Run STEP 1 first. Confirm the database, table shape and privileges before STEP 2.
-- IF NOT EXISTS preserves an existing table; it does NOT validate/repair its schema.
-- STEP 1: read-only preflight (run and review these results first).
USE ai_nutrition_assistant;
SELECT DATABASE() AS selected_database;
SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'ai_nutrition_assistant' AND TABLE_NAME = 'nutrition_users';
SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'ai_nutrition_assistant' AND TABLE_NAME = 'nutrition_users'
ORDER BY ORDINAL_POSITION;
SELECT INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME, SUB_PART
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'ai_nutrition_assistant' AND TABLE_NAME = 'nutrition_users'
ORDER BY INDEX_NAME, SEQ_IN_INDEX;
SHOW GRANTS FOR CURRENT_USER();
SELECT COUNT(*) AS recipe_count_before FROM ai_nutrition_assistant.recipe_master;
SELECT COUNT(*) AS nutrient_count_before FROM ai_nutrition_assistant.recipe_nutrients;

-- STEP 2: run only after the preflight is reviewed.
-- If a table exists with missing fields, wrong engine or no full unique login_key,
-- STOP. Do not DROP, ALTER, overwrite or reload it without separate approval.
CREATE TABLE IF NOT EXISTS ai_nutrition_assistant.nutrition_users (
    user_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    display_name VARCHAR(80) NOT NULL,
    login_key VARCHAR(254) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    password_hash VARCHAR(255) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    failed_attempts INT UNSIGNED NOT NULL DEFAULT 0,
    locked_until DATETIME(6) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT uq_nutrition_users_login UNIQUE (login_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Administrator must separately verify nutrition_app has SELECT, INSERT, UPDATE
-- on this table. No password reset or broad new privileges are required.

-- STEP 3: read-only verification. No password hashes or account identities displayed.
SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'ai_nutrition_assistant' AND TABLE_NAME = 'nutrition_users';
SELECT COUNT(*) AS account_count FROM ai_nutrition_assistant.nutrition_users;
SELECT COUNT(*) AS recipe_count_after FROM ai_nutrition_assistant.recipe_master;
SELECT COUNT(*) AS nutrient_count_after FROM ai_nutrition_assistant.recipe_nutrients;
