
-- Phase 5: Create the nutrition database

CREATE DATABASE IF NOT EXISTS ai_nutrition_assistant
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

-- Select the database
USE ai_nutrition_assistant;

-- Confirm the selected database
SELECT DATABASE() AS current_database;
