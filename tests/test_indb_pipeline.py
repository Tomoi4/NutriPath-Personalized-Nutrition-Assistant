
import pandas as pd

from scripts.indb_pipeline import (
    load_workbooks,
    clean_tables,
    build_report,
)


def test_all_five_workbooks_load():
    raw = load_workbooks()

    assert len(raw) == 5
    assert all(
        isinstance(df, pd.DataFrame)
        for df in raw.values()
    )


def test_nutrient_dataset_has_records():
    raw = load_workbooks()

    assert len(raw["nutrients"]) > 0
    assert "energy_kcal" in raw["nutrients"].columns


def test_recipe_codes_are_standardized():
    tables = clean_tables(load_workbooks())

    for df in tables.values():
        assert "recipe_code" in df.columns
        assert df["recipe_code"].notna().all()


def test_recipe_master_has_unique_codes():
    tables = clean_tables(load_workbooks())

    master = tables["recipe_names"]

    assert master["recipe_code"].is_unique


def test_nutrients_match_recipe_master():
    tables = clean_tables(load_workbooks())

    master_codes = set(
        tables["recipe_names"]["recipe_code"]
    )

    nutrient_codes = set(
        tables["nutrients"]["recipe_code"]
    )

    assert nutrient_codes == master_codes


def test_eda_report_is_generated():
    tables = clean_tables(load_workbooks())

    summary, missing, statistics = build_report(
        tables
    )

    assert "nutrients" in summary
    assert not missing.empty
    assert not statistics.empty


# Regression coverage for serving units, screening, dietary rules and discovery.
import io
import numpy as np
import pytest
from pathlib import Path
from src.nutrition.nutrient_validation import validate_recipe_nutrients
from src.nutrition.recipe_classification import load_recipe_classifications, classify_ingredient
from src.nutrition.recipe_discovery import discover_personalized, _diverse_top
from src.nutrition.personalized_recommendations import calculate_recipe_score
from src.nutrition.mysql_screened_recipes import get_screened_file_recipes, get_screened_mysql_recipes, screen_recipe_pool


def test_layered_food_evidence_and_source_integrity():
    from src.nutrition.recipe_classification import (
        classification_audit, ingredient_audit, recipe_details, scale_ingredients,
    )
    audit = classification_audit().set_index("recipe_code")
    assert len(audit) == 1014 and audit.index.is_unique
    assert audit.at["BFP492", "food_category"] == "Bakery products"
    assert audit.at["ASC015", "food_category"] == "Beverages"
    assert audit.at["ASC069", "food_subcategory"] == "Vegetable stock"
    assert audit.at["ASC070", "food_subcategory"] == "Chicken stock"
    assert audit.at["BFP132", "new_category"] == "Vegetarian"
    assert audit.at["ASC032", "new_category"] == "Needs Review"
    assert audit.at["ASC219", "food_category"] == "Curries and gravies"
    assert "cuisine" not in audit.columns
    evidence = ingredient_audit()
    assert len(evidence) == 10271 and evidence.food_name.nunique() == 389
    coconut = evidence.loc[evidence.food_name.str.casefold().eq("coconut milk")]
    assert len(coconut) and not coconut.indicators.str.contains("Dairy").any()
    mayo = evidence.loc[evidence.recipe_code.eq("ASC032") & evidence.food_code.eq("L507")]
    assert not mayo.empty and mayo.coverage.eq("Source ambiguity").all()
    details = recipe_details("ASC032")
    assert len(details["ingredients"]) == int(evidence.recipe_code.eq("ASC032").sum())
    ingredients = pd.DataFrame({"amount": [2., 4., None], "unit": ["tsp", "", "g"],
                                "amount_org": ["2", "a handful", ""]})
    scaled = scale_ingredients(ingredients, 4, 6)
    assert scaled["Scaled quantity"].iloc[0] == 3
    assert scaled["Scaled quantity"].iloc[1:].isna().all()
    pd.testing.assert_frame_equal(scaled[ingredients.columns], ingredients)
    with pytest.raises(ValueError):
        scale_ingredients(ingredients, 0, 6)


def test_food_filters_apply_before_recipe_limits():
    from src.nutrition.recipe_discovery import explore_recipes, discover_personalized
    filters = dict(food_category="Desserts and sweets", dietary_preference="Dairy-Based")
    matched, recipes = explore_recipes(None, **filters, limit=100)
    assert matched > 1 and recipes.recipe_code.is_unique
    assert recipes.food_category.eq(filters["food_category"]).all() and recipes.dairy_based.all()
    _, first = explore_recipes(None, **filters, limit=1)
    assert first.recipe_code.tolist() == recipes.recipe_code.head(1).tolist()
    _, ranked = discover_personalized(None, age=25, sex="female", weight_kg=65, height_cm=170,
                                     activity_level="Sedentary", **filters, limit=1)
    assert len(ranked) == 1 and ranked.recipe_code.iloc[0] in set(recipes.recipe_code)
    assert ranked.dairy_based.all() and ranked.personalized_score.notna().all()


def test_prepared_dish_categories_and_card_evidence():
    from src.nutrition.recipe_classification import FOOD_CATEGORIES, recipe_details
    from src.nutrition.recipe_discovery import explain_recipe, recipe_card_ingredients, screened_recipe_pool
    classes = load_recipe_classifications().set_index("recipe_code")
    cases = {
        "ASC228": ("Curries and gravies", "Non-Vegetarian", "Mutton"),
        "BFP606": ("Vegetable dishes", "Contains Egg", "Egg"),
        "BFP220": ("Meat, poultry and seafood dishes", "Non-Vegetarian", "Chicken"),
        "BFP157": ("Pasta and savoury baked dishes", "Non-Vegetarian", "Macaroni"),
    }
    for code, (category, diet, ingredient) in cases.items():
        row = classes.loc[code]
        assert (row.food_category, row.dietary_status) == (category, diet)
        details = recipe_details(code)
        names, featured = recipe_card_ingredients(details)
        assert ingredient in [item["label"] for item in featured[:6]]
        assert set(names) <= set(details["ingredients"].original) | set(details["ingredients"].standard)
        assert len(names) == len(set(names))
        assert details["source"] == f"Source: INDB cooking manual ({code[:3]})"
        assert "targets" not in explain_recipe(row, featured, "All Recipes")
    assert "Others" not in FOOD_CATEGORIES
    pool = screened_recipe_pool(None, "All Recipes")
    assert len(pool) == 898 and pool.recipe_code.is_unique and pool.food_category.isna().any()


def test_original_source_links_by_recipe_id():
    from src.nutrition.recipe_classification import _source_url, recipe_details
    master = pd.read_csv("data/processed/recipe_names.csv")
    links = pd.read_csv("data/processed/recipe_links.csv")
    ids = links.recipe_code.str.strip().str.upper()
    assert len(links) == 150 and ids.is_unique and ids.isin(master.recipe_code).sum() == 148
    assert not recipe_details("OSR084")["link"] and not recipe_details("OSR109")["link"]
    examples = {
        "OSR002": "https://www.vegrecipesofindia.com/sattu-drink-recipe-sattu-sharbat/",
        "OSR005": "https://www.indianhealthyrecipes.com/thandai/",
        "OSR071": "https://www.tasteofhome.com/recipes/spinach-mushroom-scrambled-eggs/",
        "OSR093": "https://madhurasrecipe.com/snacks/spinach-and-paneer-souffle#Ingredients",
    }
    for code, url in examples.items():
        assert recipe_details(" " + code.lower() + " ")["link"] == url
    assert _source_url(" \u00a0https://example.com/a?x=1#section\u00a0 ") == "https://example.com/a?x=1#section"
    assert not _source_url("javascript:alert(1)")


def test_dairy_overlap_and_gelatin_notice_on_actual_recipes():
    from src.nutrition.analytics import dietary_compatibility_counts
    from src.nutrition.recipe_classification import filter_by_diet, GELATIN_NOTICE, PUBLIC_DIET_OPTIONS
    from src.nutrition.recipe_discovery import screened_recipe_pool
    classes = load_recipe_classifications().set_index("recipe_code", drop=False)
    dairy = filter_by_diet(classes, "Dairy-Based")
    assert (dairy.dietary_status.eq("Vegetarian") & dairy.recipe_code.eq("ASC021")).any()
    assert (dairy.dietary_status.eq("Contains Egg") & dairy.recipe_code.eq("ASC300")).any()
    assert "ASC195" in dairy.index and "BFP090" not in dairy.index and "ASC001" not in dairy.index
    assert not dairy.dietary_status.eq("Non-Vegetarian").any()
    gelatin = classes[classes.ingredient_notice.eq(GELATIN_NOTICE)]
    assert len(gelatin) == 35
    assert classes.at["BFP354", "food_category"] == "Desserts and sweets"
    assert classes.at["BFP306", "food_category"] == "Soups and salads"
    for diet in ("Vegetarian", "Eggetarian"):
        assert not set(filter_by_diet(classes, diet).recipe_code).intersection(gelatin.recipe_code)
    pool = screened_recipe_pool(None, "All Recipes")
    assert pool.loc[pool.food_category.eq("Desserts and sweets"), "ingredient_notice"].eq(GELATIN_NOTICE).any()
    assert PUBLIC_DIET_OPTIONS == ("All Recipes", "Vegetarian", "Non-Vegetarian", "Eggetarian", "Dairy-Based")
    counts = dietary_compatibility_counts(pd.concat([classes, classes])).set_index("Category").RecipeCount
    assert counts["Dairy-Based"] == len(dairy)
    assert counts.drop("Dairy-Based").sum() == len(classes)


@pytest.mark.parametrize(("original", "standard", "reference", "expected"), [
    ("Fat", "Oil, sunflower", "UK_fct.xlsx: Oil, sunflower", "vegetarian"),
    ("Fat", "Oil, sunflower", "", "needs_review"),
    ("Fat or lard", "Oil, sunflower", "UK_fct.xlsx: Oil, sunflower", "needs_review"),
    ("Soya keema", "Soybean", "", "vegetarian"),
    ("Mutton keema", "Lamb, mince, raw", "", "non_vegetarian"),
    ("Eggless mayonnaise", "Mayonnaise, standard, retail", "", "vegetarian"),
    ("Mayonnaise with egg yolks", "Mayonnaise, standard, retail", "", "egg"),
    ("Vegetable stock or water", "Stock cubes, vegetable", "", "vegetarian"),
    ("Stock", "Stock cubes, vegetable", "UK_fct.xlsx: Stock cubes, vegetable", "vegetarian"),
    ("Brown stock", "Stock cubes, vegetable", "UK_fct.xlsx: Stock cubes, vegetable", "needs_review"),
    ("Chicken stock", "Stock cubes, chicken", "", "non_vegetarian"),
    ("Chicken stock", "Stock cubes, vegetable", "", "needs_review"),
    ("Fish broth", "", "", "non_vegetarian"),
    ("Mushroom broth", "", "", "vegetarian"),
    ("Chicken-flavoured seasoning", "", "", "needs_review"),
    ("Eggplant", "Aubergine", "", "vegetarian"),
    ("Anda white", "Egg white", "", "egg"),
    ("Agar-agar", "Agar, dried", "", "vegetarian"),
    ("Vegetarian gelatin substitute", "Gelatine", "", "vegetarian"),
    ("Gelatine", "Gelatine", "UK_fct.xlsx: Gelatine", "needs_review"),
    ("Bovine gelatin", "Gelatine", "", "non_vegetarian"),
])
def test_contextual_ingredient_phrases(original, standard, reference, expected):
    from src.nutrition.recipe_classification import _contextual_status
    assert _contextual_status(original, standard, reference)[0] == expected


def test_canonical_serving_units_and_calcium():
    raw = load_workbooks()
    nutrient = raw["nutrients"]
    assert {"calcium_mg", "unit_serving_calcium_mg", "servings_unit"} <= set(nutrient)
    assert nutrient.unit_serving_energy_kcal.isna().sum() == 82
    assert raw["servings"].no_of_servings.isna().sum() == 82
    assert raw["servings"].size_of_servings.isna().sum() == 82
    assert not np.allclose(nutrient.calcium_mg.fillna(0), nutrient.unit_serving_calcium_mg.fillna(0))


@pytest.mark.parametrize("column,value", [("unit_serving_iron_mg", np.inf), ("unit_serving_calcium_mg", -1), ("unit_serving_iron_mg", np.nan), ("unit_serving_energy_kcal", 0)])
def test_invalid_serving_values_are_screened(column, value):
    data = pd.read_csv("data/processed/nutrients.csv").iloc[[0]].copy()
    data[column] = value
    assert validate_recipe_nutrients(data).validation_status.iloc[0] == "FLAGGED"


def test_duplicate_recipe_codes_are_screened():
    data = pd.read_csv("data/processed/nutrients.csv").iloc[[0, 0]].copy()
    assert validate_recipe_nutrients(data).validation_status.eq("FLAGGED").all()


@pytest.mark.parametrize("ingredient,expected", [("Eggplant", "vegetarian"), ("Egg", "egg"), ("Chicken stock", "non_vegetarian"), ("Vegetable stock", "vegetarian"), ("Stock", "needs_review"), ("Gelatine", "needs_review"), ("fish gelatin", "non_vegetarian"), ("Chicken or paneer", "needs_review"), ("Singhara water chestnut", "vegetarian")])
def test_ambiguous_ingredient_rules(ingredient, expected):
    assert classify_ingredient(ingredient) == expected


def test_recipe_context_and_dairy(tmp_path):
    data = pd.DataFrame([
        ["A", "Chicken curry", "stock", "stock"],
        ["A", "Chicken curry", "cream", "cream"],
        ["B", "Paneer curry", "paneer", "cottage cheese"],
        ["C", "Coconut drink", "coconut milk", "COCONUT MILK"],
        ["D", "Dessert", "gelatine", "gelatine"],
        ["E", "Yogurt dip", "yogurt", "yoghurt"],
        ["F", "Vanilla dessert without egg", "cream", "cream"],
    ], columns=["recipe_code", "recipe_name", "ingredient_name_org", "food_name"])
    path = tmp_path / "ingredients.csv"
    data.to_csv(path, index=False)
    result = load_recipe_classifications(path).set_index("recipe_code")
    assert result.loc["A", "dietary_status"] == "Non-Vegetarian"
    assert result.loc["B", "dietary_status"] == "Vegetarian"
    assert result.loc["B", "contains_dairy"]
    assert not result.loc["C", "contains_dairy"]
    assert result.loc["D", "dietary_status"] == "Needs Review"
    assert result.loc["E", "contains_dairy"]
    assert result.loc["F", "dietary_status"] == "Vegetarian"


def test_diet_filter_runs_before_scoring(monkeypatch):
    import src.nutrition.personalized_recommendations as engine
    original = engine.calculate_recipe_score
    calls = []
    def spy(energy, protein, iron, targets):
        calls.append((energy, protein, iron))
        return original(energy, protein, iron, targets)
    monkeypatch.setattr(engine, "calculate_recipe_score", spy)
    profile = dict(age=25, sex="female", weight_kg=65, height_cm=170, activity_level="Sedentary", dietary_preference="Vegetarian")
    targets, recipes = discover_personalized(None, **profile)
    from src.nutrition.recipe_discovery import screened_recipe_pool
    assert len(calls) == len(screened_recipe_pool(None, "Vegetarian"))
    assert recipes.dietary_status.eq("Vegetarian").all()
    assert recipes.personalized_score.between(0, 100).all()
    again = discover_personalized(None, **profile)[1]
    pd.testing.assert_frame_equal(recipes, again)
    changed = discover_personalized(None, **{**profile, "sex": "male", "weight_kg": 90, "activity_level": "Very active"})[1]
    assert recipes.recipe_code.tolist() != changed.recipe_code.tolist()
    exported = pd.read_csv(io.StringIO(recipes.to_csv(index=False, float_format="%.2f")))
    assert len(exported) == len(recipes)
    assert "ingredient_list" in exported


def test_score_rejects_infinity_and_invalid_targets():
    targets = dict(meal_energy_kcal=600, meal_protein_g=20, meal_iron_mg=6)
    assert calculate_recipe_score(np.inf, 20, 6, targets) is None
    assert calculate_recipe_score(600, 20, 6, targets)["score"] == 100
    with pytest.raises(ValueError):
        calculate_recipe_score(600, 20, 6, {**targets, "meal_iron_mg": 0})


def test_variety_is_bounded_and_preserves_nutrition_score():
    data = pd.DataFrame({"recipe_code": ["A", "B", "C", "D"], "recipe_name": ["Paneer curry", "Paneer curry", "Lentil soup", "Poor match"], "personalized_score": [95., 94., 93., 20.]})
    result = _diverse_top(data, 3)
    assert result.recipe_code.tolist() == ["A", "C", "B"]
    assert result.personalized_score.tolist() == [95., 93., 94.]
    assert ((result.personalized_score - result.diversity_adjusted_score).between(0, 6)).all()


def test_mysql_calcium_schema_without_mutation():
    sample = get_screened_file_recipes().iloc[[0]].copy()
    for has_calcium in [False, True]:
        queries = []
        class Cursor:
            description = [(c,) for c in sample.columns if c != "servings_unit"]
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, sql): queries.append(sql)
            def fetchall(self):
                if queries[-1].startswith("SHOW"):
                    return [{"Field": "unit_serving_calcium_mg"}] if has_calcium else []
                row = sample.drop(columns="servings_unit").iloc[0].to_dict()
                if not has_calcium: row["calcium_per_serving_mg"] = None
                return [row]
        class Connection:
            def cursor(self): return Cursor()
        result = get_screened_mysql_recipes(Connection())
        assert len(result) == 1
        assert pd.isna(result.calcium_per_serving_mg.iloc[0]) == (not has_calcium)
        assert all(q.lstrip().startswith(("SHOW", "SELECT")) for q in queries)
        assert "n.calcium_mg" not in queries[-1]
    sample.loc[:, "protein_per_serving_g"] = 99999
    assert screen_recipe_pool(sample).empty


def test_streamlit_profile_filters_and_export(monkeypatch):
    import copy
    import src.nutrition.database as database
    import src.nutrition.recipe_discovery as discovery
    class Connection:
        def close(self): pass
    monkeypatch.setattr(database, "get_connection", lambda: Connection())
    monkeypatch.setattr(discovery, "get_screened_mysql_recipes", lambda connection: get_screened_file_recipes())
    from streamlit.testing.v1 import AppTest
    app = _authenticated_app()
    assert not app.exception and not app.metric
    assert app.sidebar.number_input and any("health-sidebar-enabled" in x.proto.body for x in app.get("html"))
    next(x for x in app.button if x.label == "Calculate My Nutrition Needs").click().run()
    assert app.session_state["page"] == "My Health & Nutrition" and not app.exception
    next(x for x in app.button if x.label == "Explore my food recommendations").click().run()
    assert app.session_state["page"] == "My Food & Recipes" and not app.sidebar.number_input
    _navigate(app, "My Food & Recipes")
    next(x for x in app.selectbox if x.label == "Dietary preference").select("Vegetarian").run()
    next(x for x in app.button if x.label == "Find My Recipes").click().run()
    assert not app.exception and len(app.get("download_button")) == 1
    assert app.session_state["recipe_results"]["Personalized Recipes"]["recipes"].dietary_status.eq("Vegetarian").all()
    previous = copy.deepcopy(app.session_state["assessment"])
    _navigate(app, "My Health & Nutrition")
    next(x for x in app.number_input if x.label == "Age (years)").set_value(30).run()
    assert app.session_state["assessment"] == previous
    for label, page in (("Analytics", "Nutrition Analytics"), ("About", "About NutriPath"),
                        ("Health & Nutrition", "My Health & Nutrition")):
        next(x for x in app.button if x.label == label).click().run()
        assert not app.exception and app.session_state["page"] == page
        assert bool(app.sidebar.number_input) == (page == "My Health & Nutrition")
        _navigate(app, page)
    assert app.sidebar.number_input[0].value == 30
    assert app.session_state["assessment"] == previous
    assert "Personalized Recipes" in app.session_state["recipe_results"]
    _navigate(app, "My Health & Nutrition")
    assert next(x.value for x in app.metric if x.label == "Your BMI") == f"{previous['bmi']:.2f} kg/m²"
    _navigate(app, "My Food & Recipes")
    next(x for x in app.radio if x.label == "Recipe mode").set_value("Explore Indian Recipes").run()
    next(x for x in app.button if x.label == "Explore Recipes").click().run()
    assert not app.exception
    assert "Explore Indian Recipes" in app.session_state["recipe_results"]




def test_original_workbooks_and_processed_values_preserved():
    import zipfile
    root = Path(__file__).resolve().parents[1]
    with zipfile.ZipFile(root / "research_reference/Indian-Nutrient-Databank-INDB--main.zip") as archive:
        for name in ["INDB.xlsx", "recipes.xlsx", "recipes_names.xlsx", "recipes_servingsize.xlsx", "recipe_links.xlsx"]:
            member = next(n for n in archive.namelist() if n.endswith("/" + name))
            assert (root / "data/raw" / name).read_bytes() == archive.read(member)
    for name, data in clean_tables(load_workbooks()).items():
        expected = pd.read_csv(io.StringIO(data.to_csv(index=False)))
        actual = pd.read_csv(root / "data/processed" / (name + ".csv"))
        pd.testing.assert_frame_equal(actual, expected)


def test_invalid_serving_divisor_is_not_accepted():
    raw = load_workbooks()
    raw["servings"].loc[0, "size_of_servings"] = 0
    with pytest.raises(ValueError, match="serving divisor"):
        clean_tables(raw)


def test_missing_recipe_join_is_not_accepted():
    raw = load_workbooks()
    raw["ingredients"] = raw["ingredients"][raw["ingredients"].recipe_code != "ASC001"]
    with pytest.raises(ValueError, match="recipe identifiers"):
        clean_tables(raw)


# Stage C: presentation, explorer usability and source-level research checks.
from src.nutrition.recipe_discovery import explore_recipes


def test_explorer_filters_without_personalized_scoring(monkeypatch):
    import src.nutrition.personalized_recommendations as engine
    def forbidden(*args, **kwargs):
        raise AssertionError("Explore All must not invoke personalized scoring")
    monkeypatch.setattr(engine, "calculate_recipe_score", forbidden)
    count, rows = explore_recipes(None, search="PANEER", dietary_preference="Vegetarian",
                                 min_protein=1.0, min_iron=0.1,
                                 sort_by="protein_per_serving_g", ascending=False, limit=6)
    assert count >= len(rows) > 0
    assert rows.recipe_name.str.contains("paneer", case=False, regex=False).all()
    assert rows.dietary_status.eq("Vegetarian").all()
    assert rows.protein_per_serving_g.ge(1).all() and rows.iron_per_serving_mg.ge(.1).all()
    assert rows.protein_per_serving_g.is_monotonic_decreasing
    assert "personalized_score" not in rows
    count, eggs = explore_recipes(None, dietary_preference="Contains Egg")
    assert count > 0 and eggs.dietary_status.eq("Contains Egg").all()
    assert explore_recipes(None, search="[this is a literal query]")[0] == 0
    with pytest.raises(ValueError, match="Minimum energy"):
        explore_recipes(None, min_calories=500, max_calories=100)
    with pytest.raises(ValueError, match="finite"):
        explore_recipes(None, min_iron=float("inf"))


def test_stage_c_card_text_and_missing_calcium(monkeypatch):
    from streamlit.testing.v1 import AppTest
    import src.nutrition.recipe_discovery as discovery
    import src.nutrition.database as database
    from src.nutrition.personalized_recommendations import calculate_personalized_targets
    sample = get_screened_file_recipes().iloc[[0, 1]].copy()
    sample["recipe_name"] = ["Research recipe?", "Second recipe"]
    sample["dietary_status"] = "Vegetarian"
    sample["food_category"] = "Vegetable dishes"
    sample["contains_dairy"] = True
    sample["ingredient_list"] = "Spinach?; Milk"
    sample["classification_reason"] = "Dairy allowed; no animal flesh or egg identified."
    sample["calcium_per_serving_mg"] = [np.nan, 125.5]
    sample["servings_unit"] = "bowl"
    ranked = sample.assign(personalized_score=90.41, energy_score=80.0, protein_score=100.0, iron_score=90.0)
    targets = calculate_personalized_targets(25, "female", 65, 170, "Sedentary")
    class Connection:
        closed = False
        def close(self): self.closed = True
    connection = Connection()
    monkeypatch.setattr(database, "get_connection", lambda: connection)
    monkeypatch.setattr(discovery, "discover_personalized", lambda *args, **kwargs: (targets, ranked))
    monkeypatch.setattr(discovery, "screened_recipe_pool", lambda *args, **kwargs: sample.copy())
    app = _authenticated_app()
    assert not app.exception
    assert len(app.metric) == 0
    next(x for x in app.button if x.label == "Calculate My Nutrition Needs").click().run()
    assert {"Your BMI", "Estimated daily energy need"} <= {x.label for x in app.metric}
    _navigate(app, "My Food & Recipes")
    next(x for x in app.button if x.label == "Find My Recipes").click().run()
    assert not app.exception and connection.closed
    captions = [x.value for x in app.caption]
    assert "Per named serving unit · bowl" in captions
    assert not any("Calcium per serving unit" in value for value in captions)
    assert not any("Unavailable mg" in v or "? Vegetarian" in v for v in captions)
    assert any("Key ingredients" in item.value for item in app.markdown)
    assert any("nutrient score" in x.value for x in app.text)
    explanations = [item for item in app.expander if item.label == "Why this recipe?"]
    assert len(explanations) == len(sample) and not any(item.proto.expanded for item in explanations)
    assert any("Research recipe?" in x.value for x in app.subheader)
    assert app.session_state["recipe_results"]["Personalized Recipes"]["recipes"].personalized_score.tolist() == [90.41, 90.41]
    assert not any(x.label == "Ingredients" for x in app.expander)
    assert not any("Why this match?" == x.label for x in app.expander)
    import json
    from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
    charts = app.get("vega_lite_chart")
    assert len(charts) == 3
    for chart, field, key in zip(charts,
            ("calories_per_serving", "protein_per_serving_g", "iron_per_serving_mg"),
            ("meal_energy_kcal", "meal_protein_g", "meal_iron_mg")):
        spec = json.loads(chart.proto.spec)
        assert spec["layer"][-1]["data"]["values"] == [{"Benchmark": targets[key], "Reference": "Illustrative recipe target"}]
        values = convert_arrow_bytes_to_pandas_df(chart.proto.data.data)
        assert values.Amount.tolist() == ranked[field].tolist()
    app.radio[0].set_value("Explore Indian Recipes").run()
    next(x for x in app.button if x.label == "Explore Recipes").click().run()
    assert not app.exception
    assert not any("nutritional match" in x.value for x in app.markdown)
    assert not any("illustrative targets" in x.value for x in app.text)
    assert not any(x.label == "Why this match?" for x in app.expander)
    next(x for x in app.selectbox if x.label == "Nutrient to compare").set_value("Protein").run()
    assert len(app.get("vega_lite_chart")) == 1
    values = convert_arrow_bytes_to_pandas_df(app.get("vega_lite_chart")[0].proto.data.data)
    assert values.Amount.tolist() == app.session_state["recipe_results"]["Explore Indian Recipes"]["recipes"].protein_per_serving_g.tolist()
    next(x for x in app.selectbox if x.label == "Food category").set_value("Dals and pulses").run()
    assert "Explore Indian Recipes" not in app.session_state["recipe_results"]
    next(x for x in app.button if x.label == "Explore Recipes").click().run()
    assert not app.exception
    assert any("No screened recipes" in x.value for x in app.info)
    assert len(app.get("download_button")) == 0


def test_representative_real_recipe_classifications_and_join():
    classes = load_recipe_classifications()
    assert classes.recipe_code.is_unique and classes.recipe_code.notna().all()
    master = pd.read_csv("data/processed/recipe_names.csv")
    assert set(master.recipe_code) == set(classes.recipe_code)
    cases = {"ASC023": "Vegetarian", "BFP240": "Contains Egg", "ASC240": "Non-Vegetarian",
             "ASC068": "Non-Vegetarian", "ASC246": "Non-Vegetarian", "BFP230": "Non-Vegetarian",
             "ASC069": "Vegetarian", "ASC070": "Non-Vegetarian", "ASC078": "Needs Review",
             "BFP306": "Needs Review", "ASC307": "Needs Review", "ASC042": "Needs Review"}
    indexed = classes.set_index("recipe_code")
    for code, expected in cases.items():
        assert indexed.loc[code, "dietary_status"] == expected, code
    assert indexed.loc["ASC023", "contains_dairy"]
    assert not indexed.loc["BFP230", "contains_dairy"]  # coconut is not dairy


def test_research_supplementary_sources_and_serving_formula():
    import zipfile
    with zipfile.ZipFile("research_reference/Indian-Nutrient-Databank-INDB--main.zip") as z:
        tables = {}
        for label, filename, count in [("UK", "UK_fct.xlsx", 144), ("US", "US_fct.xlsx", 54)]:
            member = next(n for n in z.namelist() if n.endswith("/" + filename))
            table = pd.read_excel(io.BytesIO(z.read(member)))
            assert len(table) == count and table.food_code.is_unique
            tables[label] = set(table.food_code)
        assert not tables["UK"] & tables["US"]
        ingredients = pd.read_csv("data/processed/ingredients.csv")
        assert ingredients.food_code.isin(tables["UK"]).sum() == 4887
        assert ingredients.food_code.isin(tables["US"]).sum() == 303
        code = z.read(next(n for n in z.namelist() if n.endswith("/INDB.do"))).decode()
        assert "gen serving_`var1' = `var1'/no_of_servings" in code
        assert "gen unit_`var1' = `var1'/size_of_servings" in code
    servings = pd.read_csv("data/processed/servings.csv").set_index("recipe_code")
    assert servings.loc["ASC023", "no_of_servings"] == 1
    assert servings.loc["ASC023", "size_of_servings"] == 2
    assert servings.loc["ASC023", "servings_unit"] == "triangle"



def test_established_scoring_weights_and_allocation():
    from src.nutrition.personalized_recommendations import SCORE_WEIGHTS, MEAL_FRACTION
    assert SCORE_WEIGHTS == {"energy": .40, "protein": .35, "iron": .25}
    assert MEAL_FRACTION == .30
    targets = dict(meal_energy_kcal=600, meal_protein_g=20, meal_iron_mg=6)
    assert calculate_recipe_score(600, 0, 0, targets)["score"] == 40
    assert calculate_recipe_score(1200, 20, 0, targets)["score"] == 35
    assert calculate_recipe_score(1200, 0, 6, targets)["score"] == 25


# Stage D: explicit assessment snapshots and per-serving-unit daily contributions.
from src.nutrition.personalized_recommendations import calculate_health_assessment, calculate_recipe_contributions


def test_assessment_snapshot_and_contribution_percentages():
    profile = dict(age=25, sex="female", weight_kg=65., height_cm=170.,
                   activity_level="Sedentary", fibre_activity="Sedentary work", dietary_preference="Vegetarian")
    assessment = calculate_health_assessment(**profile)
    assert assessment["profile"] == profile
    from src.nutrition.bmi import calculate_bmi, classify_bmi
    from src.nutrition.energy import calculate_bmr, calculate_tdee
    bmi = calculate_bmi(65, 170)
    assert assessment["bmi"] == bmi and assessment["bmi_category"] == classify_bmi(bmi)
    assert assessment["targets"]["daily_energy_kcal"] == calculate_tdee(calculate_bmr(65, 170, 25, "female"), "Sedentary")
    energy = assessment["targets"]["daily_energy_kcal"]
    recipe = dict(calories_per_serving=energy / 2, protein_per_serving_g=13.8,
                  iron_per_serving_mg=29, calcium_per_serving_mg=125.5)
    result = calculate_recipe_contributions(recipe, assessment).set_index("nutrient")
    assert result.percentage.to_dict() == {"Energy": 50.0, "Protein": 30.0, "Iron": 100.0, "Calcium": 12.55}
    recipe["protein_per_serving_g"] = 92
    assert calculate_recipe_contributions(recipe, assessment).set_index("nutrient").loc["Protein", "percentage"] == 200
    # A per-100-g calcium value is never a serving-unit fallback.
    recipe.pop("calcium_per_serving_mg")
    recipe["calcium_mg"] = 999
    assert pd.isna(calculate_recipe_contributions(recipe, assessment).set_index("nutrient").loc["Calcium", "percentage"])
    for invalid in (None, np.nan, np.inf, -1, "unknown"):
        recipe["iron_per_serving_mg"] = invalid
        assert pd.isna(calculate_recipe_contributions(recipe, assessment).set_index("nutrient").loc["Iron", "percentage"])
    for name, value in [("age", 18), ("weight_kg", np.nan), ("dietary_preference", "unsupported")]:
        with pytest.raises(ValueError):
            calculate_health_assessment(**{**profile, name: value})


def test_explicit_assessment_submission_and_recalculation(monkeypatch):
    import copy
    from streamlit.testing.v1 import AppTest
    import src.nutrition.personalized_recommendations as engine
    import src.nutrition.recipe_discovery as discovery
    import src.nutrition.database as database
    submissions, recommendations, queries = [], [], []
    original = engine.calculate_health_assessment
    def assess(**profile):
        result = original(**profile)
        submissions.append(copy.deepcopy(result))
        return result
    sample = get_screened_file_recipes().iloc[[0]].copy()
    sample["dietary_status"] = "Vegetarian"
    sample["contains_dairy"] = True
    sample["ingredient_list"] = "Milk; Sugar"
    sample["classification_reason"] = "Dairy is allowed."
    def discover(connection, **kwargs):
        recommendations.append(kwargs)
        return submissions[-1]["targets"], sample.assign(personalized_score=90., energy_score=80., protein_score=100., iron_score=90.)
    class Connection:
        def close(self): pass
    def connect():
        queries.append("connect")
        return Connection()
    monkeypatch.setattr(engine, "calculate_health_assessment", assess)
    monkeypatch.setattr(discovery, "discover_personalized", discover)
    monkeypatch.setattr(discovery, "explore_recipes", lambda *args, **kwargs: (1, sample.copy()))
    monkeypatch.setattr(database, "get_connection", connect)
    app = _authenticated_app()
    def button(label): return next(x for x in app.button if x.label == label)
    def field(elements, label): return next(x for x in elements if x.label == label)
    assert not app.exception and not app.metric and not submissions and not queries
    _navigate(app, "My Health & Nutrition")
    assert not app.metric and any("nutrition summary will appear" in x.value for x in app.info)
    _navigate(app, "My Food & Recipes")
    assert any("Choose Previous" in x.value for x in app.info)
    assert not any(x.label == "Find My Recipes" for x in app.button)
    app.radio[0].set_value("Explore Indian Recipes").run()
    button("Explore Recipes").click().run()
    assert not app.exception and len(queries) == 1 and not submissions and not app.metric
    _navigate(app, "My Health & Nutrition")
    button("Calculate My Nutrition Needs").click().run()
    assert not app.exception and len(submissions) == 1
    assert app.session_state["page"] == "My Health & Nutrition"
    assert {"Your BMI", "Estimated daily energy need", "Daily protein reference", "Daily iron reference", "Daily calcium reference"} <= {x.label for x in app.metric}
    assert not any("Fibre" in x.label for x in app.metric)
    assert app.session_state["assessment"]["profile"]["fibre_activity"] is None
    assert app.session_state["assessment"]["requirements"]["nutrients"]["fibre"]["value"] is None
    # Generating an assessment preserves independent explorer work.
    assert "Explore Indian Recipes" in app.session_state["recipe_results"]
    _navigate(app, "My Food & Recipes")
    app.radio[0].set_value("Personalized Recipes").run()
    button("Find My Recipes").click().run()
    assert not app.exception
    for kind, label, value in [
        ("number_input", "Age (years)", 30), ("number_input", "Weight (kg)", 75.),
        ("number_input", "Height (cm)", 175.), ("selectbox", "Physical activity level", "Moderately active"),
        ("selectbox", "Sex used for reference equations", "male"),
    ]:
        _navigate(app, "My Health & Nutrition")
        previous = copy.deepcopy(app.session_state["assessment"])
        calls, fetches = len(submissions), len(queries)
        field(getattr(app, kind), label).set_value(value).run()
        assert not app.exception and app.session_state["assessment"] == previous
        assert len(submissions) == calls and len(queries) == fetches
        assert any("saved results stay the same" in x.value.lower() for x in app.caption)
        button("Calculate My Nutrition Needs").click().run()
        assert not app.exception and len(submissions) == calls + 1 and len(queries) == fetches
        assert app.session_state["page"] == "My Health & Nutrition"
        _navigate(app, "My Food & Recipes")
        button("Find My Recipes").click().run()
        assert not app.exception
        for key, value in app.session_state["assessment"]["profile"].items():
            if key != "fibre_activity":
                assert recommendations[-1][key] == value
    calls, fetches = len(submissions), len(queries)
    _navigate(app, "About NutriPath")
    # Walking forward visits Analytics, which loads one snapshot per session.
    assert len(queries) == fetches + 1
    _navigate(app, "My Health & Nutrition")
    _navigate(app, "My Food & Recipes")
    assert len(submissions) == calls and len(queries) == fetches + 1 and not app.exception
    assert any("Compare Your Recommended Recipes" == x.value for x in app.subheader)
    # Invalid updates keep the last valid assessment and stay on the form page.
    _navigate(app, "My Health & Nutrition")
    previous = copy.deepcopy(app.session_state["assessment"])
    field(app.number_input, "Weight (kg)").set_value(1.)
    field(app.number_input, "Height (cm)").set_value(50.)
    field(app.number_input, "Age (years)").set_value(78)
    field(app.selectbox, "Sex used for reference equations").set_value("female")
    button("Calculate My Nutrition Needs").click().run()
    assert not app.exception and any("Please check your profile" in x.value for x in app.markdown) and app.session_state["page"] == "My Health & Nutrition"
    assert app.session_state["assessment"] == previous
    _navigate(app, "My Health & Nutrition")
    assert not app.exception and next(x.value for x in app.metric if x.label == "Your BMI") == f"{previous['bmi']:.2f} kg/m²"




def _navigate(app, page):
    pages = ["My Health & Nutrition", "My Food & Recipes", "Nutrition Analytics", "About NutriPath"]
    for _ in range(4):
        if app.session_state["page"] == page:
            break
        label = "Next" if pages.index(app.session_state["page"]) < pages.index(page) else "Previous"
        button = next(x for x in app.button if x.label == label)
        assert not button.disabled
        button.click().run()
        assert not app.exception
        destination = app.session_state["page"]
        app._page_hash = next(page_hash for page_hash, info in app._registered_pages.items() if info["page_name"] == destination)
    assert app.session_state["page"] == page
    # AppTest 1.65 does not carry the browser's current page hash across runs
    # after st.switch_page with callable pages. Sync the registered destination
    # only after exercising the real Previous/Next button callback above.
    app._page_hash = next(page_hash for page_hash, info in app._registered_pages.items() if info["page_name"] == page)
    return app



def test_simplified_navigation_and_no_database_fallback(monkeypatch):
    from streamlit.testing.v1 import AppTest
    import src.nutrition.database as database
    import src.nutrition.recipe_discovery as discovery
    import src.nutrition.mysql_screened_recipes as mysql
    attempts = []
    def unavailable():
        attempts.append("connect")
        raise ValueError("NUTRITION_DB_PASSWORD is not set.")
    def no_local(*args, **kwargs):
        raise AssertionError("The UI must not silently fall back to local exports")
    monkeypatch.setattr(database, "get_connection", unavailable)
    monkeypatch.setattr(discovery, "get_screened_file_recipes", no_local)
    monkeypatch.setattr(mysql, "get_screened_file_recipes", no_local)
    app = _authenticated_app()
    assert not app.exception and not app.metric
    assert not any(x.label == "Previous" for x in app.button)
    assert any(x.label == "Next" for x in app.button)
    assert any("Page 1 of 4" in x.value for x in app.markdown)
    assert not any("Fibre" in x.label for x in app.selectbox)
    assert not any(x.label == "Go to" for x in app.selectbox)
    _navigate(app, "My Food & Recipes")
    assert set(app.radio[0].options) == {"Personalized Recipes", "Explore Indian Recipes"}
    assert not any(x.label == "Recipe data source" for x in app.selectbox)
    app.radio[0].set_value("Explore Indian Recipes").run()
    assert not app.text_input and not app.multiselect
    assert not any("comparison" in x.label.lower() for x in app.button)
    next(x for x in app.button if x.label == "Explore Recipes").click().run()
    assert not app.exception and any("Unable to load recipes" in x.value for x in app.markdown) and attempts == ["connect"]
    assert "Explore Indian Recipes" not in app.session_state["recipe_results"]
    assert not app.code  # Raw database diagnostics are not shown to ordinary users.
    assert not app.get("download_button")
    assert not app.number_input
    assert [x.label for x in app.selectbox] == ["Dietary preference", "Food category", "Recipes to display"]
    assert attempts == ["connect"]
    _navigate(app, "About NutriPath")
    assert attempts == ["connect", "connect"]  # One recipe search and one initial Analytics load.
    assert not any(x.label == "Next" for x in app.button)
    assert any(x.label == "Back to Home" for x in app.button)
    assert any(x.label == "Previous" for x in app.button)
    assert any("Page 4 of 4" in x.value for x in app.markdown)
    _navigate(app, "My Health & Nutrition")
    assert not app.exception and not app.metric and attempts == ["connect", "connect"]




def test_bmi_horizontal_visualization_categories_and_boundaries():
    from streamlit.testing.v1 import AppTest
    from src.nutrition.bmi import classify_bmi
    import xml.etree.ElementTree as ET
    import re
    app = _authenticated_app()
    # Height 100 cm makes body weight numerically equal to BMI for the boundary cases.
    cases = [(16., 16., 100.), (18.49, 18.49, 100.), (18.5, 18.5, 100.),
             (22.99, 22.99, 100.), (23., 23., 100.), (24.99, 24.99, 100.),
             (25., 25., 100.), (35., 35., 100.), (1200., 300., 50.)]
    for bmi, weight, height in cases:
        next(x for x in app.number_input if x.label == "Weight (kg)").set_value(weight)
        next(x for x in app.number_input if x.label == "Height (cm)").set_value(height)
        next(x for x in app.button if x.label == "Calculate My Nutrition Needs").click().run()
        assert not app.exception
        assert app.session_state["assessment"]["bmi"] == bmi
        assert app.session_state["assessment"]["bmi_category"] == classify_bmi(bmi)
        bodies = [x.proto.body for x in app.get("html") if '<svg' in x.proto.body]
        assert len(bodies) == 1
        svg = ET.fromstring(re.search(r"<svg.*?</svg>", bodies[0], re.S).group())
        assert float(svg.attrib["data-bmi"]) == bmi
        maximum = float(svg.attrib["data-maximum"])
        marker = next(x for x in svg.iter() if x.attrib.get("data-role") == "bmi-marker")
        assert float(marker.attrib["x1"]) == pytest.approx(24 + bmi / maximum * 852, abs=.001)
        bands = [x for x in svg.iter() if x.tag.endswith("rect")]
        assert [float(x.attrib["data-start"]) for x in bands] == [0, 18.5, 23, 25]
        assert [x.attrib["fill"] for x in bands] == ["#78AED6", "#68BA8C", "#E4B34E", "#D77C6D"]
        assert f'aria-current="true"' in bodies[0] and bodies[0].count('aria-current="true"') == 1
        active_card = re.search(r'aria-current="true"[^>]*><strong>([^<]+)', bodies[0])
        assert active_card.group(1) == classify_bmi(bmi)
        assert all(float(x.attrib["width"]) > 0 for x in bands)
        assert classify_bmi(bmi) in svg.attrib["aria-label"]
        assert any(f'data-bmi-category="{classify_bmi(bmi)}"' in item.value for item in app.markdown)
        assert not any("Fibre" in x.label for x in app.metric)



def _authenticated_app():
    """Server-side identity fixture; application code has no test/guest bypass."""
    import time
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app/streamlit_app.py", default_timeout=60)
    app.session_state["auth_session"] = {"user_id": 1, "display_name": "Test User", "last_active": time.time()}
    return app.run()



def test_review_evidence_uses_only_actual_ingredient_records(tmp_path):
    import json
    from src.nutrition.assistant_explanations import review_explanations
    from src.nutrition.recipe_classification import classification_audit
    source = pd.read_csv("data/processed/ingredients.csv")
    classes = load_recipe_classifications()
    assert classes.dietary_status.value_counts().sum() == 1014
    audit = classification_audit()
    assert audit.previous_category.value_counts().to_dict() == {"Vegetarian": 529, "Needs Review": 241, "Contains Egg": 125, "Non-Vegetarian": 119}
    changed = audit.loc[audit.changed]
    assert {"ASC093", "ASC095", "BFP073", "BFP203", "BFP505", "ASC195"} <= set(changed.recipe_code)
    changed = changed.loc[changed.recipe_code.eq("BFP505")]
    assert any(
        detail["original_name"] == "Butter or Margarine"
        and detail["standard_name"] == "Butter, unsalted"
        and "margarine formulation" in detail["reason"]
        for detail in json.loads(changed.iloc[0].review_details)
    )
    for row in classes.loc[classes.dietary_status == "Needs Review"].to_dict("records"):
        group = source[source.recipe_code == row["recipe_code"]]
        details = json.loads(row["review_details"])
        assert details
        for detail in details:
            if detail["original_name"]:
                assert detail["original_name"] in set(group.ingredient_name_org.dropna())
            if detail["standard_name"]:
                assert detail["standard_name"] in set(group.food_name.dropna())
            assert detail["reason_type"] in {"ambiguous_identity", "missing_data", "optional_dairy"}
        assert review_explanations(row)
    missing = pd.DataFrame([["A", "Unknown recipe", None, None], ["B", "Dessert", "Gelatine", "Gelatine"]], columns=["recipe_code", "recipe_name", "ingredient_name_org", "food_name"])
    path = tmp_path / "ingredients.csv"
    missing.to_csv(path, index=False)
    result = load_recipe_classifications(path).set_index("recipe_code")
    assert json.loads(result.loc["A", "review_details"])[0]["reason_type"] == "missing_data"
    assert "available ingredient information" in review_explanations(result.loc["A"])[0]
    assert "'Gelatine'" in review_explanations(result.loc["B"])[0]


def test_diet_preference_on_recipes_does_not_recalculate_health(monkeypatch):
    import copy
    import src.nutrition.recipe_discovery as discovery
    import src.nutrition.database as database
    sample = get_screened_file_recipes().iloc[[0]].copy()
    sample["dietary_status"] = "Vegetarian"
    sample["contains_dairy"] = True
    sample["ingredient_list"] = "Milk"
    sample["classification_reason"] = "Dairy is allowed."
    calls = []
    class Connection:
        def close(self): pass
    monkeypatch.setattr(database, "get_connection", lambda: Connection())
    def recommend(connection, **profile):
        calls.append(profile)
        return {"meal_energy_kcal": 500., "meal_protein_g": 13.8, "meal_iron_mg": 8.7}, sample.assign(personalized_score=80., energy_score=70., protein_score=90., iron_score=80.)
    monkeypatch.setattr(discovery, "discover_personalized", recommend)
    app = _authenticated_app()
    assert not any(x.label == "Dietary preference" for x in app.selectbox)
    next(x for x in app.button if x.label == "Calculate My Nutrition Needs").click().run()
    before = copy.deepcopy(app.session_state["assessment"])
    assert "dietary_preference" not in before["profile"]
    _navigate(app, "My Food & Recipes")
    next(x for x in app.selectbox if x.label == "Dietary preference").set_value("Vegetarian").run()
    next(x for x in app.button if x.label == "Find My Recipes").click().run()
    assert not app.exception and calls[-1]["dietary_preference"] == "Vegetarian"
    assert app.session_state["assessment"] == before
    next(x for x in app.selectbox if x.label == "Dietary preference").set_value("Eggetarian").run()
    assert "Personalized Recipes" not in app.session_state["recipe_results"]
    assert app.session_state["assessment"] == before
    next(x for x in app.button if x.label == "Find My Recipes").click().run()
    assert calls[-1]["dietary_preference"] == "Eggetarian" and app.session_state["assessment"] == before
    _navigate(app, "About NutriPath")
    next(x for x in app.button if x.label == "Back to Home").click().run()
    assert not app.exception and app.session_state["page"] == "My Health & Nutrition"
    assert app.session_state["assessment"] == before


def test_conversational_explanations_use_calculated_values_only():
    from src.nutrition.assistant_explanations import health_summary, recipe_explanation, EDUCATIONAL_ANSWERS
    assessment = calculate_health_assessment(age=25, sex="female", weight_kg=65., height_cm=170., activity_level="Sedentary", fibre_activity="Sedentary work", dietary_preference="All recipes")
    summary = health_summary(assessment)
    assert "1,711.80" in summary and "46.00 grams of protein" in summary and "29.00 milligrams of iron" in summary
    assert "not food you have consumed" in summary
    recipe = {"servings_unit": "bowl", "calories_per_serving": 300., "protein_per_serving_g": 13.8, "iron_per_serving_mg": 3., "calcium_per_serving_mg": None, "personalized_score": 90.41}
    message = recipe_explanation(recipe, assessment)
    assert "90.41 out of 100" in message and "30.00%" in message and "does not record it as eaten" in message
    assert len(EDUCATIONAL_ANSWERS) == 6


def test_dashboard_verified_reference_units_and_single_fibre_notice():
    app = _authenticated_app()
    next(button for button in app.button if button.label == "Calculate My Nutrition Needs").click().run()
    assert not app.exception
    result = app.session_state["assessment"]
    metrics = {metric.label: metric.value for metric in app.metric}
    for nutrient, label, unit in [("protein", "protein", "g"), ("iron", "iron", "mg"), ("calcium", "calcium", "mg"), ("vitamin_c", "vitamin C", "mg"), ("vitamin_b12", "vitamin B12", "µg")]:
        value = result["requirements"]["nutrients"][nutrient]["value"]
        assert metrics[f"Daily {label} reference"] == f"{value:,.2f} {unit}"
    assert not any("fibre" in label.lower() for label in metrics)
    notice = "We cannot currently calculate a reliable daily fibre reference from the available information."
    assert sum(notice in item.value for item in app.caption) == 1
    assert metrics["Estimated resting energy"] == f"{result['targets']['bmr_kcal']:,.2f} kcal/day"
    assert metrics["Estimated daily energy need"] == f"{result['targets']['daily_energy_kcal']:,.2f} kcal/day"


def _analytics_fixture():
    from src.nutrition.mysql_screened_recipes import get_screened_file_recipes
    data = get_screened_file_recipes().head(6).copy()
    data["nutrient_recipe_code"] = data.recipe_code
    return data


def test_analytics_statistics_quality_and_rankings():
    import numpy as np
    from src.nutrition.analytics import prepare_analytics, descriptive_statistics, nutrient_ranking
    data = _analytics_fixture()
    data["calories_per_serving"] = [100., 200., 300., 400., 500., 600.]
    data["protein_per_serving_g"] = [0., 10., 20., None, -1., np.inf]
    data["iron_per_serving_mg"] = [1., 2., 3., 4., 5., 6.]
    data["calcium_per_serving_mg"] = None
    snapshot = prepare_analytics(data)
    assert snapshot["total_recipes"] == 6 and snapshot["usable_recipes"] == 3
    quality = snapshot["quality"].set_index("Nutrient")
    protein = quality.loc["Protein (g / serving unit)"]
    assert protein["Missing"] == 1 and protein["Invalid"] == 2 and protein["Usable"] == 3
    assert protein["Missing (%)"] == pytest.approx(100 / 6)
    assert protein["Coverage (%)"] == 50
    statistics = descriptive_statistics(snapshot["records"]).set_index("Nutrient")
    energy = statistics.loc["Energy (kcal / serving unit)"]
    assert energy["Mean"] == 350 and energy["Median"] == 350
    assert energy["Q1"] == 225 and energy["Q3"] == 475
    assert energy["Standard deviation"] == pytest.approx(pd.Series([100.,200.,300.,400.,500.,600.]).std())
    assert statistics.loc["Calcium (mg / serving unit)", "Count"] == 0
    assert pd.isna(statistics.loc["Calcium (mg / serving unit)", "Mean"])
    actual = prepare_analytics(_analytics_fixture())
    pool = actual["screened"]
    assert len(pool) == 6
    invalid_calcium = _analytics_fixture()
    invalid_calcium.loc[invalid_calcium.index[0], "calcium_per_serving_mg"] = -1.
    assert len(prepare_analytics(invalid_calcium)["screened"]) == 5
    ranked = nutrient_ranking(pool, "protein_density_g_per_100_kcal")
    expected = pool.protein_per_serving_g / pool.calories_per_serving * 100
    assert ranked.iloc[0].protein_density_g_per_100_kcal == expected.max()
    lowest = nutrient_ranking(pool, "protein_density_g_per_100_kcal", limit=1, lowest=True)
    assert lowest.iloc[0].protein_density_g_per_100_kcal == expected.min()
    absent = pool.copy(); absent["calcium_per_serving_mg"] = None
    assert nutrient_ranking(absent, "calcium_per_serving_mg").empty
    duplicate = pd.concat([_analytics_fixture(), _analytics_fixture().iloc[[0]]], ignore_index=True)
    quarantined = prepare_analytics(duplicate)
    assert len(quarantined["duplicate_ids"]) == 1 and len(quarantined["records"]) == 5
    assert not set(quarantined["duplicate_ids"]) & set(quarantined["screened"].recipe_code)
    empty = prepare_analytics(_analytics_fixture().iloc[:0])
    assert empty["total_recipes"] == 0 and empty["screened"].empty
    assert empty["quality"]["Missing (%)"].isna().all()


@pytest.mark.parametrize("with_calcium", [False, True])
def test_analytics_sql_read_only_and_calcium_basis(with_calcium):
    from src.nutrition.analytics import load_mysql_analytics
    data = _analytics_fixture()
    if not with_calcium: data["calcium_per_serving_mg"] = None
    operations = []
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, sql):
            operations.append(sql)
            self.sql = sql
            self.description = [(column,) for column in data.columns]
        def fetchall(self):
            if self.sql.startswith("SHOW"):
                return [{"Field": "calcium_mg"}] + ([{"Field": "unit_serving_calcium_mg"}] if with_calcium else [])
            if "GROUP BY" in self.sql: return []
            return data.to_dict("records")
        def fetchone(self): return {"total": 2}
    class Connection:
        def cursor(self): return Cursor()
    snapshot = load_mysql_analytics(Connection())
    assert all(sql.lstrip().split()[0] in {"SHOW", "SELECT"} for sql in operations)
    query = operations[1]
    assert "LEFT JOIN recipe_nutrients" in query and "nutrition_users" not in " ".join(operations)
    assert ("n.unit_serving_calcium_mg AS" if with_calcium else "NULL AS calcium_per_serving_mg") in query
    assert "n.calcium_mg" in query and "n.calcium_mg AS calcium_per_serving_mg" not in query
    assert snapshot["ingredient_count"] == 2
    assert snapshot["orphan_nutrients"] == 2
    if not with_calcium: assert snapshot["screened"].calcium_per_serving_mg.isna().all()


def test_analytics_reuses_full_recommendation_scores_and_dietary_filter():
    import copy
    from src.nutrition.analytics import prepare_analytics, recommendation_analytics
    from src.nutrition.personalized_recommendations import get_personalized_recommendations
    from src.nutrition.recipe_classification import filter_by_diet
    snapshot = prepare_analytics(_analytics_fixture())
    assessment = calculate_health_assessment(age=25, sex="female", weight_kg=65., height_cm=170., activity_level="Sedentary", fibre_activity="Sedentary work", dietary_preference="All recipes")
    before = copy.deepcopy(assessment)
    report = recommendation_analytics(snapshot, assessment, "Vegetarian")
    _, expected = get_personalized_recommendations(connection=None, recipe_pool=filter_by_diet(snapshot["screened"], "Vegetarian"), **assessment["profile"], limit=100)
    pd.testing.assert_frame_equal(report["scored"], expected)
    assert report["eligible"] == len(expected)
    assert report["excluded"] == 0 and assessment == before
    assert report["scored"].personalized_score.between(0,100).all()


def test_analytics_page_without_assessment_filters_navigation_and_failure(monkeypatch):
    import copy
    import src.nutrition.analytics as analytics
    import src.nutrition.database as database
    fixture = _analytics_fixture().assign(energy_kcal=[92., 125., 142., 170., 210., 235.],
                                          protein_g=[3., 6., 4., 9., 7., 8.])
    snapshot = analytics.prepare_analytics(fixture)
    calls = []
    class Connection:
        def close(self): calls.append("close")
    monkeypatch.setattr(database, "get_connection", lambda: Connection())
    monkeypatch.setattr(analytics, "load_mysql_analytics", lambda connection: copy.deepcopy(snapshot))
    app = _authenticated_app()
    _navigate(app, "Nutrition Analytics")
    assert not app.exception and "assessment" not in app.session_state
    assert [tab.label for tab in app.tabs] == ["Overview", "Distributions", "Dietary categories",
                                             "Relationships", "Rankings", "Data quality", "Recommendations"]
    assert not app.exception and calls == ["close"]
    assert any(metric.label == "Total recipe identifiers" and metric.value == "6" for metric in app.metric)
    assert len(app.get("vega_lite_chart")) >= 4
    import json
    import altair as alt
    from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
    charts = app.get("vega_lite_chart")
    overview = next(c for c in charts if json.loads(c.proto.spec).get("title") == "Overall dietary category counts")
    counts = convert_arrow_bytes_to_pandas_df(overview.proto.data.data)
    assert counts.RecipeCount.sum() == len(fixture)
    assert counts.Share.sum() == pytest.approx(1.)
    for chart in charts:
        spec = json.loads(chart.proto.spec)
        # Streamlit sends inline values separately as Arrow, outside spec JSON.
        values = convert_arrow_bytes_to_pandas_df(chart.proto.data.data)
        spec["data"] = {"values": values.to_dict("records")}
        alt.Chart.from_dict(spec, validate=True)
    heatmap = next(c for c in charts if any(
        layer.get("mark", {}).get("type") == "text"
        and layer.get("encoding", {}).get("text", {}).get("field") == "Correlation"
        for layer in json.loads(c.proto.spec).get("layer", []) if isinstance(layer.get("mark"), dict)))
    heatmap_data = convert_arrow_bytes_to_pandas_df(heatmap.proto.data.data)
    energy_protein = heatmap_data.loc[(heatmap_data.Horizontal == "Energy") & (heatmap_data.Vertical == "Protein")]
    assert energy_protein.Correlation.iloc[0] == pytest.approx(fixture.energy_kcal.corr(fixture.protein_g))

    def distribution(field):
        chart = next(c for c in app.get("vega_lite_chart")
                     if json.loads(c.proto.spec).get("layer", [{}])[0].get("encoding", {}).get("x", {}).get("field") == field)
        return convert_arrow_bytes_to_pandas_df(chart.proto.data.data)
    def click(label):
        next(button for button in app.button if button.label == label).click().run()

    def metrics():
        return {metric.label: metric.value for metric in app.metric}

    basis = next(field for field in app.selectbox if field.label == "Measurement basis")
    assert basis.value == "Per 100 g"
    assert not app.exception and calls == ["close"]
    histogram = distribution("energy_kcal")
    assert sorted(histogram.energy_kcal) == sorted(fixture.energy_kcal)
    next(field for field in app.selectbox if field.label == "Measurement basis").set_value("Per serving unit").run()
    assert sorted(distribution("energy_kcal").energy_kcal) == sorted(fixture.energy_kcal)
    assert any("Unapplied changes" in x.value for x in app.caption)
    click("Apply Filters")
    histogram = distribution("calories_per_serving")
    assert sorted(histogram.calories_per_serving) == sorted(snapshot["records"].calories_per_serving)
    next(field for field in app.checkbox if field.label.startswith("Filter charts")).check().run()
    values = snapshot["records"].calories_per_serving.dropna()
    low, high = float(values.min()), float(values.median())
    next(field for field in app.number_input if field.label.startswith("Analytics minimum")).set_value(low)
    next(field for field in app.number_input if field.label.startswith("Analytics maximum")).set_value(high).run()
    assert metrics()["Matching recipes"] == str(len(values))
    click("Apply Filters")
    selected = values[values.between(low, high)]
    assert metrics()["Matching recipes"] == str(len(selected))
    assert metrics()["Filtered average energy"] == f"{selected.mean():,.2f} kcal"
    assert metrics()["Filtered median energy"] == f"{selected.median():,.2f} kcal"
    assert metrics()["Total recipe identifiers"] == "6"
    next(field for field in app.number_input if field.label.startswith("Analytics minimum")).set_value(2000.).run()
    click("Apply Filters")
    assert any("Please check the energy range" in item.value for item in app.markdown)
    assert metrics()["Matching recipes"] == str(len(selected))
    next(field for field in app.number_input if field.label.startswith("Analytics maximum")).set_value(2000.).run()
    click("Apply Filters")
    assert metrics()["Matching recipes"] == "0"
    assert any("No recipes match the applied" in x.value for x in app.info)
    next(field for field in app.selectbox if field.label == "Measurement basis").set_value("Per 100 g").run()
    assert not next(field for field in app.checkbox if field.label.startswith("Filter charts")).value
    assert metrics()["Matching recipes"] == "0"
    click("Reset Filters")
    assert metrics()["Matching recipes"] == "6"
    assert any("All Recipes" in x.value and "Any energy" in x.value for x in app.caption)
    next(field for field in app.multiselect if field.label == "Recipes to compare").set_value(snapshot["screened"].recipe_code.head(2).tolist()).run()
    assert not app.exception
    next(field for field in app.selectbox if field.label == "Analytics dietary preference").set_value("Dairy-Based").run()
    click("Apply Filters")
    assert not app.exception and calls == ["close"]
    _navigate(app, "My Health & Nutrition")
    click("Calculate My Nutrition Needs")
    before = copy.deepcopy(app.session_state["assessment"])
    _navigate(app, "Nutrition Analytics")
    assert not app.exception and app.session_state["assessment"] == before
    assert any(metric.label == "Recipes scored" for metric in app.metric)
    click("Reset Filters")
    assert any("Energy:" in item.value and "daily reference" in item.value and "<progress" in item.value
               for item in app.markdown)
    assert not app.slider
    assert any("one named serving unit" in x.value for x in app.caption)
    _navigate(app, "About NutriPath")
    _navigate(app, "Nutrition Analytics")
    assert app.session_state["assessment"] == before
    def failure(connection): raise RuntimeError("private SQL and password details")
    monkeypatch.setattr(analytics, "load_mysql_analytics", failure)
    next(button for button in app.button if button.label == "Load / refresh MySQL analytics").click().run()
    assert not app.exception and "analytics_snapshot" not in app.session_state
    assert any("Unable to load analytics" in item.value for item in app.markdown)
    assert not any("private SQL" in item.value for item in app.markdown) and not app.code
