
import pytest

from src.nutrition.bmi import calculate_bmi, classify_bmi


# ----------------------------------
# BMI CALCULATION TEST
# ----------------------------------

def test_bmi_calculation():
    assert calculate_bmi(65, 170) == 22.49


# ----------------------------------
# INDIAN BMI CLASSIFICATION TESTS
# ----------------------------------

def test_indian_underweight():
    assert classify_bmi(17) == "Underweight"


def test_indian_normal():
    assert classify_bmi(22) == "Normal weight"


def test_indian_overweight():
    assert classify_bmi(24) == "Overweight"


def test_indian_obesity():
    assert classify_bmi(27) == "Obesity"


# ----------------------------------
# WHO INTERNATIONAL BMI TESTS
# ----------------------------------

def test_who_normal():
    assert classify_bmi(
        24,
        standard="who"
    ) == "Normal weight"


def test_who_overweight():
    assert classify_bmi(
        27,
        standard="who"
    ) == "Overweight"


def test_who_obesity():
    assert classify_bmi(
        32,
        standard="who"
    ) == "Obesity"


# ----------------------------------
# INVALID INPUT TESTS
# ----------------------------------

def test_invalid_weight():

    with pytest.raises(ValueError):
        calculate_bmi(0, 170)


def test_invalid_height():

    with pytest.raises(ValueError):
        calculate_bmi(65, 0)


def test_invalid_standard():

    with pytest.raises(ValueError):
        classify_bmi(
            24,
            standard="unknown"
        )
