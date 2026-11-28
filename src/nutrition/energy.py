
"""
Energy assessment module.

Estimates resting energy expenditure (REE) using
the Mifflin-St Jeor equation and daily energy
expenditure using activity multipliers.

For general adult wellness estimation only.
Not an Indian-specific BMR equation.
"""

ACTIVITY_FACTORS = {
    "Sedentary": 1.2,
    "Lightly active": 1.375,
    "Moderately active": 1.55,
    "Very active": 1.725,
    "Extra active": 1.9,
}


def calculate_bmr(weight_kg, height_cm, age, sex):
    """
    Estimate resting energy expenditure in kcal/day.

    The function name 'calculate_bmr' is retained for
    familiarity, but Mifflin-St Jeor estimates REE/RMR.

    sex: 'male' or 'female', for equation selection.
    """

    if not 1 <= weight_kg <= 500:
        raise ValueError("Invalid weight.")

    if not 50 <= height_cm <= 250:
        raise ValueError("Invalid height.")

    if not 19 <= age <= 78:
        raise ValueError(
            "This estimator supports ages 19 to 78."
        )

    sex = sex.lower()

    if sex not in ("male", "female"):
        raise ValueError(
            "Equation sex must be 'male' or 'female'."
        )

    result = (
        10 * weight_kg
        + 6.25 * height_cm
        - 5 * age
    )

    if sex == "male":
        result += 5
    else:
        result -= 161

    if result <= 0:
        raise ValueError(
            "The calculated energy estimate is invalid."
        )

    return round(result, 2)


def calculate_tdee(bmr, activity_level):
    """
    Estimate total daily energy expenditure.

    Uses conventional activity multipliers.
    These are not ICMR-NIN-specific PAL values.
    """

    if bmr <= 0:
        raise ValueError("REE must be positive.")

    if activity_level not in ACTIVITY_FACTORS:
        raise ValueError("Invalid activity level.")

    factor = ACTIVITY_FACTORS[activity_level]

    return round(bmr * factor, 2)
