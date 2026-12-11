# NutriPath — Personalized Indian Nutrition Assistant

## Project overview

NutriPath is a Streamlit portfolio project for exploring estimated adult nutrition
needs and the nutritional composition of Indian recipes. It brings a cleaned
research dataset, read-only recipe queries, reproducible statistical analysis
and an explainable recommendation engine into one application.

## Problem statement

Recipe datasets use different portion sizes and contain missing values. NutriPath
makes the measurement basis visible, flags unsupported observations, and helps
users see how the eligible recipe population changes with dietary filters.

## Project objectives

- Make recipe comparisons interpretable by labeling the nutrient basis and showing missing-data coverage.
- Apply reproducible quality checks before recommendations and rankings.
- Demonstrate data cleaning, relational modeling, descriptive statistics and interactive reporting in a healthcare data portfolio.

## Key features

| Area | What it does |
| --- | --- |
| Accounts | Existing MySQL-backed login and registration, salted password hashing and session access controls |
| My Health & Nutrition | Submitted profile, Indian BMI classification, estimated BMR and daily energy, ICMR-NIN references |
| My Food & Recipes | Personalized results and independent exploration, dietary and food category filters, two-column cards and CSV export |
| Nutrition Analytics | Seven tabs for overview, distributions, categories, relationships, rankings, quality and recommendations |
| About NutriPath | Dataset provenance, scientific methods, sources and limitations |

## Technologies

Python 3.11.18, pandas, NumPy, MySQL/PyMySQL, Streamlit and Vega-Lite/Altair.
The recommendations are deterministic rules and weighted scoring. The account
flow uses the Python standard library for password hashing.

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

## Database design

MySQL uses one recipe identifier in `recipe_master`, with nutrient values in
`recipe_nutrients`, one-to-many ingredient records in `recipe_ingredients`,
serving information in `recipe_servings` and source links in `recipe_links`.
`nutrition_users` is the account table and is outside the analytics queries.

## Dataset sources and attribution

Download the research materials from [Jaacks Lab's Indian Nutrient Databank](https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-)
and credit the upstream authors and their linked publication. The upstream
repository did not present an explicit redistribution licence in the inspected
file list or archive. Keep the original and derived data, archives, generated
reports and exports local until redistribution rights are confirmed. Access to
supplementary Indian food composition source material may require a separate request.

## Dataset preparation

For a **fresh local checkout**, save the upstream ZIP to
`research_reference/Indian-Nutrient-Databank-INDB--main.zip`. Extract the five
unchanged workbooks `INDB.xlsx`, `recipes.xlsx`, `recipes_names.xlsx`,
`recipes_servingsize.xlsx`, and `recipe_links.xlsx` to `data/raw/`.
From the project root in the Conda environment, build the local tables and
screening report:

```powershell
python -s -B -m scripts.indb_pipeline
python -s -B -m scripts.validate_indb_nutrients
```

### Data processing methodology

The pipeline standardizes headers and identifiers, checks recipe relationships,
retains ingredient rows for review, and preserves internal nonbreaking spaces
for deterministic reproduction. The tests use the local archive, workbooks,
processed files and quality reports. Run preparation only in a fresh checkout
or with explicit permission to regenerate local outputs.

## Ingredient-based dietary classification

NutriPath uses contextual rule-based NLP across original and standardized recipe
and ingredient names. Unicode normalization, word-boundary token matching, aliases and multi-word
phrases distinguish ingredients such as brinjal, coconut milk, curd and minced
meat. Exact, unambiguous ingredient-code matches can provide evidence from the
local UK and US composition workbooks. For example, generic cooking fat can be
resolved when its standardized description and code reference agree on a named
oil or ghee. Conflicting stock descriptions, generic mayonnaise and undisclosed
gelatin sources remain uncertain.

Both recipe modes offer All Recipes, Vegetarian, Non-Vegetarian, Eggetarian and
Dairy-Based. Dietary compatibility and food category are independent. Dairy-Based
can overlap with the compatibility filters: defining preparations such as lassi,
paneer curry or milk custard need supporting dairy ingredients. For generic
beverages and desserts, the classifier checks whether documented bulk dairy
exceeds other documented ingredients within the same mass or volume unit.
Butter, ghee or incidental dairy alone does not establish this attribute.
Dairy-Based does not establish egg-free or vegetarian compatibility.

The two modes filter the screened recipe pool by dietary preference and one of
14 food categories before ranking or applying the display limit. Dish names,
preparation phrases and recorded ingredients distinguish curries, vegetable
preparations, meat dishes and savoury baked dishes. Uncategorized recipes
remain available under All food categories. Data Quality reports coverage.

Recipe cards prioritize ingredients named in the dish, ingredients that
establish its dietary classification, and documented amounts compared within
the same unit. Complete ingredient records remain available to the classifier
and analytics. Nutrients use a labeled named-serving or
per-100-g basis. The personalized explanation uses the existing energy, protein
and iron scoring contributions against illustrative targets. The Explore
explanation uses recorded ingredients and published nutrients.

The existing processed link table comes from the preserved INDB
`recipe_links.xlsx` workbook. Cards resolve links by normalized recipe ID,
independent of ranking. Of 150 entries, 148 match the recipe inventory.
Two unmatched entries remain unattached. An original HTTP(S) link is shown when
valid, and the ASC or BFP source caption comes from the recipe-name metadata.
URL validation checks structure. External page availability can change.

The local comparison verified 1,014 unique recipes, 10,271 ingredient records
and 389 standardized ingredient names. The revised rules classified 669 recipes
as Vegetarian, 141 as Eggetarian and 118 as Non-Vegetarian. Compatibility remains
undetermined for 86 recipes. Dairy-Based remains an overlapping discovery
attribute. The screening pool
remains 898 recipes. Dietary analytics count unique recipe IDs and report Dairy-Based
as an overlapping discovery count. Keep research
data and detailed local audits outside the public repository pending redistribution
permission.

## Statistical analysis and visualization

The live dashboard loads existing MySQL data with SELECT and SHOW operations,
then keeps a snapshot for the signed-in session. Refresh explicitly to reload.
The categories are ingredient-based. Dairy-Based is a separate flag. Data Quality reports undetermined compatibility. Missing and invalid numeric values stay unavailable.

| Chart | What it helps answer |
| --- | --- |
| Screening donut and category bars | How many recipe IDs pass screening, and how are dietary categories represented? |
| Histogram, mean/median markers and box plot | Where do values cluster, and how do quartiles and unusual values compare? |
| Category bars and box plots | How do nutrient summaries and valid sample sizes differ across categories? |
| Scatter and Pearson heatmap | How do nutrient values move together, and how many recipes support each pair? |
| Highest/lowest rankings | Which screened recipes have relatively high or low values in the selected basis? |
| Coverage bars and screening outcomes | How much information is usable, missing or invalid? |
| Funnel, scores and estimated contribution | How does eligibility narrow, and how much could a selected serving contribute against a saved daily reference? |

On **My Food & Recipes**, the three personalized charts compare the same recipes
as the cards, in their displayed order. Dashed rules show the engine's existing
illustrative recipe targets. The independent explorer compares a chosen nutrient
across its current results.
Both views show the highest and lowest usable amounts for the displayed recipes.

The **Dietary categories** tab defaults to per 100 g when the snapshot includes
that energy basis. Its horizontal bars show the selected mean or median, with
a dashed line for the same statistic across valid values in the supported
primary dietary groups. The box plot shows quartiles and spread by category.
Recipes with undetermined compatibility remain in dataset totals and ordinary
descriptive analysis. Data Quality shows their count and percentage, and the
dietary charts disclose exclusions. Dairy-Based is counted as an overlapping
discovery attribute.

In the preserved local INDB exports, 1,014 distinct recipes had 10,271 ingredient
records, 932 recipes had usable core nutrients, and 898 passed screening
(88.56%). Serving energy across 932 valid observations averaged 524.45 kcal
with a median of 237.85 kcal. The inclusive 580–940 kcal filter returned 52
records with a mean of 751.35 kcal and a median of 745.61 kcal.
These are verified local export results. The live MySQL dashboard calculates
its own values and coverage.

Overall KPIs cover the full snapshot. Filtered statistics and descriptive charts
share a population and measurement basis. Rankings additionally require
screening. Recommendation eligibility applies screening and the selected diet
to a saved assessment, independently of the descriptive energy range.
Statistics omit missing values and show valid counts. Sample standard deviation
uses n−1. Pearson correlation uses valid pairs and does not imply causation.
The 1.5 × IQR rule flags potential outliers for inspection.
In the preserved export, per-100-g energy has 1,014 observations, with a
mean of 233.74 kcal, median of 174.92 kcal, and sample standard deviation of
187.60 kcal. Named-serving energy, protein and iron each have 932 usable
observations. The per-100-g energy–protein Pearson correlation is −0.0181
across 1,014 pairs. Rankings retain unusually high published values. For
Soyabean muthias (ASC456), INDB reports 839.33 kcal and 90.45 g of fat per
100 g. The ingredient record specifies fat “for frying,” with a standardized
quantity of two cups of sunflower oil. The available records cannot establish
how much oil was absorbed.

## Limitations and educational use

NutriPath is for nutrition education and recipe exploration. Use a qualified
health professional for individual dietary or medical decisions.

- INDB sums nutrient contributions from ingredient quantity and composition.
  Supplementary UK CoFID and US/USDA composition records fill some gaps in
  Indian references. The absent `NIN_fct.xlsx` prevents full source-level
  reproduction. Selected nutrients use cooking-retention factors.
- Per-100-g figures standardize to 100 g. Named serving units use the source's
  serving-size and serving-count conventions. Bowls, cups and other named units
  need not weigh the same or equal an entire meal. Serving calcium is unavailable
  if the schema lacks that specific field.

## Indian nutrient reference methodology

Daily nutrient references follow ICMR-NIN 2020. Fibre remains unavailable in
personal assessments because physical activity cannot be reliably mapped to
the separate work categories in the reference.

## BMI and energy calculation

BMI uses the existing Indian thresholds and is a screening measure. Energy uses
the international Mifflin–St Jeor equation with the selected activity multiplier.

## Personalized recommendation methodology

Recipe screening checks nutrient validity and reference agreement. Match scores
weight energy 40%, protein 35% and iron 25% against an illustrative 30% of daily
targets. The existing diversity penalty adjusts selection order. Contributions
compare one hypothetical named serving unit with verified daily references. The app
does not track intake, establish deficiencies or give clinical advice.

## Installation and environment setup

`environment.yml` records the validated Windows x64 Conda constraints from
Anaconda `pkgs/main`, including signed native builds and the working async
runtime. The older unpinned `requirements.txt` lists pip dependencies, which
can resolve different native binaries. Use the Conda specification for Windows
reproduction.

```powershell
conda env create --file environment.yml
conda activate nutripath_analytics
```

Use the existing environment when it is already installed.

## MySQL configuration

For a **new empty
MySQL instance**, run [01_create_database.sql](sql/01_create_database.sql), then
[02_create_tables.sql](sql/02_create_tables.sql) as an administrator. Follow the
read-only preflight in [07_account_storage_PROPOSAL.sql](sql/07_account_storage_PROPOSAL.sql)
before running its additive account-table creation and verification sections.
Have the administrator provision the existing application identity
`nutrition_app` with least privilege. The import requires explicitly approved
insert access on empty recipe tables and refuses a populated target; use
`python -s -B -m scripts.import_indb_mysql` only for an authorized new import.
SQL 03–06 are analysis queries. For an already populated database, keep the
existing data and account schema.

## Application execution

From the project root with Conda active, use a masked local PowerShell prompt.
The shared connection uses local MySQL port 3306 and the
`ai_nutrition_assistant` database.

```powershell
$secret = Read-Host 'NutriPath MySQL password' -AsSecureString
try {
    $env:NUTRITION_DB_PASSWORD = [System.Net.NetworkCredential]::new('', $secret).Password
    python -s -B -m streamlit run app/streamlit_app.py --server.port 8502 --server.address 127.0.0.1
} finally {
    Remove-Item Env:\NUTRITION_DB_PASSWORD -ErrorAction SilentlyContinue
    $secret.Dispose()
}
```

Open http://127.0.0.1:8502. The `-s` flag keeps older Windows user-site packages
from shadowing the working Conda dependencies. If updating an existing server,
stop it with Ctrl+C in its own terminal and restart with the same command.

## Testing and validation

After acquiring and preparing the local INDB workbooks as described above,
run the tests from the project root in the Windows Conda environment.

```powershell
python -s -B -m pip check
python -s -B -m pytest -q -p no:cacheprovider tests
```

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


Source data for the analytical screens: Indian Nutrient Databank (INDB),
Vijayakumar, Dubasi, Awasthi & Jaacks (2024), *Development of an Indian Food
Composition Database*. Screening, aggregation, statistical analysis and
visualization by NutriPath. Demonstration health profiles are fictional. INDB is
real research data.
[Research article](https://doi.org/10.1016/j.cdnut.2024.103790) ·
[Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC11277795/) ·
[Anuvaad INDB portal](https://www.anuvaad.org.in/indian-nutrient-databank/) ·
[Upstream INDB workbooks and code](https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-)

The article is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Workbook redistribution permission has not been verified. Original and processed
datasets and research archives are excluded. The gallery omits account identifiers
and recipe-level data extracts.

## Project directory structure

```text
app/                    Streamlit application and original SVG asset
src/nutrition/          Nutrition, screening, classification, scoring and analytics
scripts/                Local data preparation, validation and import
sql/                    MySQL schema and analysis queries
tests/                  Unit, data integrity and Streamlit tests
docs/                   Project scope and screenshots
.streamlit/config.toml  Public visual theme
environment.yml         Windows x64 Conda specification
data/raw/               Local source workbooks
data/processed/         Local generated tables
research_reference/     Local upstream archive
```

## Publication scope

The proposed public tree contains application source, schema and analysis SQL,
preparation scripts, tests, dependency specifications, the public Streamlit
theme, the original login illustration at `app/assets/botanical-login.svg`,
and the example environment-variable template. The illustration was drawn for
NutriPath using local SVG shapes and has no external assets. Keep real environment
files, Conda and virtual environments, user records, local exports, reports,
backups and all raw and derived INDB data outside Git. Stage explicit source
paths and review the staged file list and diff before the first commit. The
Windows Conda file pins the application's direct dependencies and critical
native builds. The solver still resolves other transitive packages.

## Future scope

Future work could include data provenance and coverage checks for additional
authorised nutrient sources and deployment testing with a clean setup. Food
tracking, clinical validation and machine learning require separate scope.

## Research references

- [Indian Nutrient Databank project and attribution](https://github.com/lindsayjaacks/Indian-Nutrient-Databank-INDB-)
- [ICMR-NIN 2020 nutrient reference summary, FSSAI](https://www.fssai.gov.in/upload/advisories/2022/03/62414c50d2342Direction_RDA_03_02_2022.pdf)
- [UK Composition of Foods Integrated Dataset](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid)
- [USDA FoodData Central](https://fdc.nal.usda.gov/)
- [USDA nutrient retention factors](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/retn/retn06.pdf)
- [Mifflin et al., resting energy equation](https://pubmed.ncbi.nlm.nih.gov/2305711/)
