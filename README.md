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

### 📊 Analytics Dashboard Overview

The central dashboard provides insights into nutrient distributions, dietary categories, recommendation performance, and data quality monitoring.

<p align="center">
  <img src="docs/screenshots/05-analytics-overview.png" width="1000"/>
</p>

---

### 🧍 Health & Nutrition Assessment

Users can calculate BMI, estimate calorie requirements, and view personalised nutrition information.

<p align="center">
  <img src="docs/screenshots/02.1-health-and-nutrition.png" width="1000"/>
</p>

---

### 🥗 Personalised Recommendations

The recommendation engine suggests recipes based on nutritional requirements and dietary preferences while providing explainable recommendation logic.

<p align="center">
  <img src="docs/screenshots/03.1-personalized-recipes-public.png" width="1000"/>
</p>

---

### 🍽️ Recipe Discovery & Exploration

Users can explore Indian recipes, apply dietary filters, and compare nutritional characteristics across food categories.

<p align="center">
  <img src="docs/screenshots/04.1-recipe-explorer-public.png" width="1000"/>
</p>

---

### ✅ Data Quality Analysis

The platform includes data quality reporting to improve the transparency and reliability of analytical insights.

<p align="center">
  <img src="docs/screenshots/10-data-quality.png" width="1000"/>
</p>

---

## Additional Screenshots

<details>
<summary><strong>Click to view all screenshots</strong></summary>

### Login Page

<p align="center">
  <img src="docs/screenshots/01-login.png" width="1000"/>
</p>

### Nutrition Reference Dashboard

<p align="center">
  <img src="docs/screenshots/02.2-health-and-nutrition.png" width="1000"/>
</p>

### Nutrient Distribution Analysis

<p align="center">
  <img src="docs/screenshots/06-nutrient-distributions.png" width="1000"/>
</p>

### Dietary Category Analysis

<p align="center">
  <img src="docs/screenshots/07-dietary-categories.png" width="1000"/>
</p>

### Recommendation Analytics

<p align="center">
  <img src="docs/screenshots/11-recommendation-analytics-aggregate.png" width="1000"/>
</p>

### About NutriPath

<p align="center">
  <img src="docs/screenshots/12-about-nutripath.png" width="1000"/>
</p>

</details>

## System architecture

```mermaid
flowchart LR
    A[INDB source workbooks] --> B[Validate and clean in pandas]
    B --> C[Local CSVs and quality checks]
    C --> D[MySQL recipe tables]
    D --> E[Read-only analytics snapshot]
    D --> F[Screen recipes and apply dietary filters]
    G[Submitted profile] --> H[Existing references and energy calculation]
    H --> I[Weighted recommendations and serving contribution]
    F --> I
    E --> J[Streamlit dashboard]
    I --> J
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

## References

### Data Sources

- Indian Nutrient Databank (INDB): https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-

- Anuvaad Indian Nutrient Databank Portal: https://www.anuvaad.org.in/indian-nutrient-databank/

### Nutrition References

- ICMR-NIN Recommended Dietary Allowances: https://www.fssai.gov.in/upload/advisories/2022/03/62414c50d2342Direction_RDA_03_02_2022.pdf

- Mifflin-St Jeor Energy Equation: https://pubmed.ncbi.nlm.nih.gov/2305711/

### Food Composition References

- USDA FoodData Central: https://fdc.nal.usda.gov/

- UK Composition of Foods Integrated Dataset (CoFID): https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid

---

## Educational Disclaimer

This project was developed for educational, analytical, and portfolio purposes. It is not intended to replace professional medical or dietary advice.
