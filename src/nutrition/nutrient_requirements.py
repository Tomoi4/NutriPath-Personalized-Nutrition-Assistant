
"""
Indian adult nutrient requirements.

Reference:
ICMR-NIN 2020 RDA summary, published by FSSAI.

Scope:
General adults aged 19-78 in this application.
Excludes pregnancy, lactation and special
medical nutrition requirements.

Values are reference intakes, not diagnoses.
"""

SOURCE_NAME = "ICMR-NIN 2020"

SOURCE_URL = (
    "https://fssai.gov.in/upload/advisories/"
    "2022/03/62414c50d2342Direction_RDA_03_02_2022.pdf"
)

FIBRE_ACTIVITY_LEVELS = (
    "Sedentary work",
    "Moderate work",
    "Heavy work",
)

NUTRIENT_REFERENCES = {
    "male": {
        "protein": {
            "value": 54.0,
            "unit": "g/day",
            "type": "RDA",
        },
        "calcium": {
            "value": 1000,
            "unit": "mg/day",
            "type": "RDA",
        },
        "iron": {
            "value": 19,
            "unit": "mg/day",
            "type": "RDA",
        },
        "vitamin_c": {
            "value": 80,
            "unit": "mg/day",
            "type": "RDA",
        },
        "vitamin_b12": {
            "value": 2.2,
            "unit": "µg/day",
            "type": "RDA",
        },
        "fibre": {
            "Sedentary work": 30,
            "Moderate work": 40,
            "Heavy work": 50,
        },
    },
    "female": {
        "protein": {
            "value": 46.0,
            "unit": "g/day",
            "type": "RDA",
        },
        "calcium": {
            "value": 1000,
            "unit": "mg/day",
            "type": "RDA",
        },
        "iron": {
            "value": 29,
            "unit": "mg/day",
            "type": "RDA",
        },
        "vitamin_c": {
            "value": 65,
            "unit": "mg/day",
            "type": "RDA",
        },
        "vitamin_b12": {
            "value": 2.2,
            "unit": "µg/day",
            "type": "RDA",
        },
        "fibre": {
            "Sedentary work": 25,
            "Moderate work": 30,
            "Heavy work": 40,
        },
    },
}


def get_nutrient_requirements(
    age,
    sex,
    fibre_activity="Sedentary work",
):
    """
    Return selected Indian adult nutrient references.

    Age is validated but does not change these
    particular adult reference table values.

    Fibre activity is selected separately because
    its categories are not identical to the
    generic TDEE activity multipliers.
    """

    if (
        isinstance(age, bool)
        or not isinstance(age, int)
        or not 19 <= age <= 78
    ):
        raise ValueError(
            "Age must be an integer from 19 to 78."
        )

    if not isinstance(sex, str):
        raise ValueError(
            "Reference sex must be male or female."
        )

    sex = sex.lower()

    if sex not in NUTRIENT_REFERENCES:
        raise ValueError(
            "Reference sex must be male or female."
        )

    if fibre_activity not in FIBRE_ACTIVITY_LEVELS:
        raise ValueError(
            "Invalid fibre activity category."
        )

    references = NUTRIENT_REFERENCES[sex]

    results = {}

    for nutrient in (
        "protein",
        "calcium",
        "iron",
        "vitamin_c",
        "vitamin_b12",
    ):
        results[nutrient] = references[nutrient].copy()

    results["fibre"] = {
        "value": references["fibre"][fibre_activity],
        "unit": "g/day",
        "type": "AI",
    }

    return {
        "age": age,
        "sex": sex,
        "fibre_activity": fibre_activity,
        "source": SOURCE_NAME,
        "source_url": SOURCE_URL,
        "nutrients": results,
    }
