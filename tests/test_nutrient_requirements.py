
import pytest

from src.nutrition.nutrient_requirements import (
    get_nutrient_requirements,
    FIBRE_ACTIVITY_LEVELS,
)


def test_male_protein():
    result = get_nutrient_requirements(
        25, "male"
    )
    assert result["nutrients"]["protein"]["value"] == 54


def test_female_protein():
    result = get_nutrient_requirements(
        25, "female"
    )
    assert result["nutrients"]["protein"]["value"] == 46


def test_male_iron():
    result = get_nutrient_requirements(
        30, "male"
    )
    assert result["nutrients"]["iron"]["value"] == 19


def test_female_iron():
    result = get_nutrient_requirements(
        30, "female"
    )
    assert result["nutrients"]["iron"]["value"] == 29


def test_calcium():
    result = get_nutrient_requirements(
        25, "female"
    )
    assert result["nutrients"]["calcium"]["value"] == 1000


def test_vitamin_c():
    result = get_nutrient_requirements(
        25, "female"
    )
    assert result["nutrients"]["vitamin_c"]["value"] == 65


def test_vitamin_b12():
    result = get_nutrient_requirements(
        25, "male"
    )
    assert result["nutrients"]["vitamin_b12"]["value"] == 2.2


def test_fibre_sedentary():
    result = get_nutrient_requirements(
        25, "female", "Sedentary work"
    )
    assert result["nutrients"]["fibre"]["value"] == 25


def test_fibre_moderate():
    result = get_nutrient_requirements(
        25, "female", "Moderate work"
    )
    assert result["nutrients"]["fibre"]["value"] == 30


def test_fibre_heavy():
    result = get_nutrient_requirements(
        25, "male", "Heavy work"
    )
    assert result["nutrients"]["fibre"]["value"] == 50


def test_fibre_is_adequate_intake():
    result = get_nutrient_requirements(
        25, "male"
    )
    assert result["nutrients"]["fibre"]["type"] == "AI"


def test_six_nutrients():
    result = get_nutrient_requirements(
        25, "female"
    )
    assert len(result["nutrients"]) == 6


def test_three_activity_categories():
    assert len(FIBRE_ACTIVITY_LEVELS) == 3


def test_invalid_age():
    with pytest.raises(ValueError):
        get_nutrient_requirements(15, "female")


def test_invalid_sex():
    with pytest.raises(ValueError):
        get_nutrient_requirements(25, "unknown")


def test_invalid_activity():
    with pytest.raises(ValueError):
        get_nutrient_requirements(
            25, "female", "Extra active"
        )


def test_invalid_age_type():
    with pytest.raises(ValueError):
        get_nutrient_requirements(25.5, "female")
