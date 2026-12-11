# NutriPath – Personalized Indian Nutrition Assistant

## Project Overview

NutriPath is a healthcare-focused nutrition analytics application built using Python, Streamlit, and MySQL. The application helps users analyse nutritional requirements, explore Indian recipes, and discover personalised food recommendations through an explainable recommendation system.

The project demonstrates data cleaning, database management, statistical analysis, dashboard development, and healthcare analytics using real-world nutrition data.

---

## Problem Statement

Nutrition datasets often contain inconsistent serving sizes, missing values, and complex nutrient information that can be difficult for users to interpret.

Most food recommendation systems provide recommendations without explaining how those recommendations are generated.

NutriPath addresses these challenges by:
- Standardising and analysing Indian nutrition data
- Providing personalised health assessments
- Offering transparent and explainable recipe recommendations
- Visualising nutritional insights through interactive dashboards
- Monitoring data quality and analytical reliability

---

## Solution

NutriPath provides an end-to-end nutrition analytics platform featuring:

### Health Assessment
- BMI classification using Indian standards
- Daily calorie requirement estimation
- BMR calculation
- Nutrition reference guidance

### Recipe Discovery
- Indian recipe exploration
- Dietary preference filters
- Food category filtering
- Nutritional comparisons

### Recommendation Engine
- Rule-based nutrition recommendations
- Weighted nutrition scoring
- Explainable recommendation logic
- Dietary compatibility screening

### Analytics Dashboard
- Nutrient distribution analysis
- Dietary category comparisons
- Recommendation insights
- Data quality monitoring
- Statistical reporting


## Project Outcomes

- Built a nutrition analytics platform using real-world food composition data.
- Developed an explainable recommendation engine for recipe suggestions.
- Created interactive dashboards for nutrition and dietary analysis.
- Performed statistical analysis and data quality assessment on nutrition datasets.
- Implemented user authentication and personalised health assessment features.
- Designed a structured MySQL database for nutrition and recipe management.

---
## Application Screenshots

screenshots/05-analytics-overview.png

<details>
<summary>Authentication and Health Assessment</summary>

screenshots/01-login.png

screenshots/02.1-health-and-nutrition.png

screenshots/02.2-health-and-nutrition.png

</details>

<details>
<summary>Personalized Recommendations and Recipe Discovery</summary>

screenshots/03.1-personalized-recipes-public.png

screenshots/04.1-recipe-explorer-public.png

</details>

<details>
<summary>Statistical Analysis and Data Quality</summary>

screenshots/06-nutrient-distributions.png

screenshots/07-dietary-categories.png

screenshots/10-data-quality.png

screenshots/11-recommendation-analytics-aggregate.png

</details>

<details>
<summary>About NutriPath</summary>

screenshots/12-about-nutripath.png

</details>

---

## System Architecture

```mermaid
flowchart LR
    A[Nutrition Dataset] --> B[Data Cleaning & Validation]
    B --> C[MySQL Database]
    C --> D[Analytics Engine]
    D --> E[Recommendation System]
    D --> F[Interactive Dashboards]
    E --> F
```

---

## Project Structure

```text
app/               Streamlit application
src/nutrition/     Recommendation & analytics logic
scripts/           Data processing utilities
sql/               Database schema & SQL queries
tests/             Project tests
docs/              Documentation & screenshots
```

---

## Detailed Documentation

For complete technical documentation, methodology, database design, recommendation logic, data preparation process, statistical analysis, and research references:

📄 **[Full Project Documentation](docs/PROJECT_REFERENCE.md)**

---

## Data Sources & References

- Indian Nutrient Databank (INDB)
- ICMR-NIN Dietary Reference Standards
- USDA FoodData Central
- UK Composition of Foods Integrated Dataset (CoFID)

---

## Educational Disclaimer

This project was developed for educational, analytical, and portfolio purposes. It is not intended to replace professional medical or dietary advice.
