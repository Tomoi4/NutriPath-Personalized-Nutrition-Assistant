# AI-Powered Personalized Nutrition Assistant

## 1. Project Overview

An India-focused nutrition analytics and personalized food recommendation platform using Indian food composition data, Indian nutrition guidelines, Python, machine learning and generative AI.

## 2. Target Users

- Healthy adults interested in nutrition and wellness
- Users interested in Indian food recommendations
- Nutrition professionals (future extension)

## 3. Primary Data Sources

- ICMR-NIN Indian Food Composition Tables (IFCT 2017)
- Indian Nutrient Databank (INDB)
- ICMR-NIN Dietary Guidelines for Indians 2024
- ICMR-NIN RDA/EAR 2020
- FSSAI Eat Right India
- USDA FoodData Central (supplementary only)

## 4. Core Modules

1. User onboarding
2. Health assessment
3. Nutrition calculation engine
4. Indian food database
5. Food recommendation engine
6. Indian meal planner
7. Nutrition tracking
8. Machine learning prediction
9. Explainable AI
10. AI nutrition assistant
11. RAG knowledge assistant
12. Analytics dashboard
13. Feedback system

## 5. Technology Stack

- Python
- Pandas
- NumPy
- Scikit-learn
- MySQL
- SQLAlchemy
- Streamlit
- Power BI
- SHAP
- LLM API
- RAG / vector database
- Git / GitHub
- Pytest

## 6. Development Principles

- India-first nutrition data and standards
- Evidence-based and source-documented nutrition logic
- Modular, testable code
- Separate deterministic calculations from ML and LLM outputs
- Privacy-aware handling of health information
- No diagnostic claims
- AI-assisted development with human understanding and testing


## Current implementation status (November 2026)

NutriPath currently implements deterministic adult assessment, source-preserving INDB processing, nutrient screening, ingredient-based dietary classification and rule-based discovery through Streamlit and MySQL (plus explicit local-export mode). The ML, generative AI, RAG, meal planner, tracking and professional tools above are roadmap items, not implemented capabilities. See ../README.md for the maintained data dictionary, source references, setup, limitations and verification commands.
