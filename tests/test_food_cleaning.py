
import pandas as pd
import pytest

from src.nutrition.food_cleaning import clean_food_data


def sample_food_data():
    return pd.DataFrame({
        "food_name": [
            " Test Food A ",
            "Test Food B",
            "Test Food B",
            None,
            "Test Food C",
        ],
        "energy_kcal": [
            100, 200, 200, 150, 300
        ],
        "protein_g": [
            5, 10, 10, 8, -2
        ],
        "carbohydrate_g": [
            15, 25, 25, 20, 30
        ],
        "fat_g": [
            2, 5, 5, 3, 7
        ],
        "fibre_g": [
            1, 3, 3, 2, 4
        ],
        "calcium_mg": [
            20, 40, 40, 30, 50
        ],
        "iron_mg": [
            1, 2, 2, 1.5, 3
        ],
        "source": [
            "Test Dataset"
        ] * 5,
    })


def test_cleaning_returns_dataframe():
    cleaned, report = clean_food_data(
        sample_food_data()
    )

    assert isinstance(cleaned, pd.DataFrame)
    assert isinstance(report, dict)


def test_removes_invalid_rows():
    cleaned, report = clean_food_data(
        sample_food_data()
    )

    assert len(cleaned) == 2
    assert report["removed_rows"] == 3


def test_removes_duplicates():
    cleaned, report = clean_food_data(
        sample_food_data()
    )

    assert report["exact_duplicates_removed"] == 1


def test_strips_food_names():
    cleaned, _ = clean_food_data(
        sample_food_data()
    )

    assert "Test Food A" in cleaned["food_name"].tolist()


def test_rejects_negative_nutrients():
    cleaned, _ = clean_food_data(
        sample_food_data()
    )

    assert (cleaned["protein_g"] >= 0).all()


def test_missing_required_column():
    data = sample_food_data().drop(
        columns=["iron_mg"]
    )

    with pytest.raises(ValueError):
        clean_food_data(data)


def test_invalid_input_type():
    with pytest.raises(TypeError):
        clean_food_data("not a dataframe")


def test_missing_nutrient_is_not_zero():
    data = sample_food_data()

    data.loc[0, "iron_mg"] = None

    cleaned, _ = clean_food_data(data)

    assert "Test Food A" not in (
        cleaned["food_name"].tolist()
    )


def test_numeric_string_conversion():
    data = sample_food_data()

    # Convert the column to string type first.
    data["energy_kcal"] = (
        data["energy_kcal"].astype("string")
    )

    # Now assigning a string is valid.
    data.loc[0, "energy_kcal"] = "100"

    cleaned, _ = clean_food_data(data)

    assert pd.api.types.is_numeric_dtype(
        cleaned["energy_kcal"]
    )

    assert cleaned.loc[
        cleaned["food_name"] == "Test Food A",
        "energy_kcal"
    ].iloc[0] == 100


def test_original_dataframe_unchanged():
    original = sample_food_data()

    original_names = original["food_name"].copy()

    clean_food_data(original)

    pd.testing.assert_series_equal(
        original["food_name"],
        original_names
    )
