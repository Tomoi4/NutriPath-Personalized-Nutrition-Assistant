
import pytest

from src.nutrition.energy import (
    calculate_bmr,
    calculate_tdee,
    ACTIVITY_FACTORS,
)


def test_female_bmr():
    assert calculate_bmr(65, 170, 25, "female") == 1426.5


def test_male_bmr():
    assert calculate_bmr(65, 170, 25, "male") == 1592.5


def test_moderate_activity():
    result = calculate_tdee(
        1426.5, "Moderately active"
    )
    assert result == 2211.08


def test_sedentary_activity():
    assert calculate_tdee(1500, "Sedentary") == 1800


def test_activity_factors_exist():
    assert len(ACTIVITY_FACTORS) == 5


def test_invalid_weight():
    with pytest.raises(ValueError):
        calculate_bmr(0, 170, 25, "female")


def test_invalid_height():
    with pytest.raises(ValueError):
        calculate_bmr(65, 0, 25, "female")


def test_invalid_age():
    with pytest.raises(ValueError):
        calculate_bmr(65, 170, 15, "female")


def test_invalid_sex():
    with pytest.raises(ValueError):
        calculate_bmr(65, 170, 25, "unknown")


def test_invalid_activity():
    with pytest.raises(ValueError):
        calculate_tdee(1500, "Unknown")


def test_invalid_ree():
    with pytest.raises(ValueError):
        calculate_tdee(0, "Sedentary")
