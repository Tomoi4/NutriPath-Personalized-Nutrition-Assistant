
# src/nutrition/bmi.py

def calculate_bmi(weight_kg, height_cm):
    """Calculate Body Mass Index."""

    if weight_kg <= 0 or height_cm <= 0:
        raise ValueError("Weight and height must be positive.")

    height_m = height_cm / 100

    bmi = weight_kg / (height_m ** 2)

    return round(bmi, 2)



def classify_bmi(bmi, standard="indian"):
    """
    Classify adult BMI using Indian or WHO thresholds.

    standard:
        "indian" - Asian Indian consensus
        "who"    - International WHO classification
    """

    if bmi <= 0:
        raise ValueError("BMI must be positive.")

    if standard not in ("indian", "who"):
        raise ValueError("Standard must be 'indian' or 'who'.")

    if bmi < 18.5:
        return "Underweight"

    if standard == "indian":
        if bmi < 23:
            return "Normal weight"
        elif bmi < 25:
            return "Overweight"
        else:
            return "Obesity"

    else:
        if bmi < 25:
            return "Normal weight"
        elif bmi < 30:
            return "Overweight"
        else:
            return "Obesity"
