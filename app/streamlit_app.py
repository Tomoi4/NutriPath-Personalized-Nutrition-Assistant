"""NutriPath: screened INDB recipe discovery for general adult education."""
from base64 import b64encode
import html
import math
import logging
import sys
from pathlib import Path

# Supports the documented streamlit command from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st
from src.nutrition.database import get_connection
from src.nutrition.energy import ACTIVITY_FACTORS
from src.nutrition.personalized_recommendations import calculate_health_assessment, calculate_recipe_contributions
from src.nutrition.recipe_classification import (
    PUBLIC_DIET_OPTIONS, PUBLIC_DIET_LABELS, FOOD_CATEGORIES, ingredient_audit,
    recipe_details, recipe_serving_records,
)
from src.nutrition.recipe_discovery import discover_personalized, explore_recipes, recipe_card_ingredients, explain_recipe
from src.nutrition.assistant_explanations import health_summary, recipe_explanation, EDUCATIONAL_ANSWERS
from src.nutrition.authentication import authenticate, register_account, current_identity, start_session, end_session, AccountStorageUnavailable, DuplicateAccount
from src.nutrition.analytics import load_mysql_analytics, descriptive_statistics, nutrient_ranking, recommendation_analytics, nutrient_correlations, NUTRIENTS, PER_100_G, food_intelligence_summary, dietary_compatibility_counts
from src.nutrition.recipe_classification import filter_by_diet

LOGGER = logging.getLogger(__name__)

st.set_page_config(page_title="NutriPath | Indian Nutrition", page_icon=":herb:", layout="wide")
st.markdown("""<style>
/* Streamlit sets the theme. These rules cover the app's layout and surfaces. */
[data-testid="stMainBlockContainer"]{max-width:1240px;margin-inline:auto;padding:3.5rem clamp(1rem,3vw,2rem) 2rem}
[data-testid="stAppViewContainer"]:not(:has(#health-sidebar-enabled)) [data-testid="stSidebar"],
[data-testid="stAppViewContainer"]:not(:has(#health-sidebar-enabled)) [data-testid="stExpandSidebarButton"]{display:none}
.st-key-auth_panel{max-width:100%;margin-inline:auto;background:#fff;border-radius:14px}
[data-baseweb="input"],[data-baseweb="base-input"]{background-color:#fff;color:#183B32}
[data-baseweb="select"] > div{background:#E1EBE5;color:#174D3D;border-color:#799D8B}
[data-baseweb="select"]:focus-within > div{background:#C4DECF;border-color:#17664D}
[role="listbox"] [role="option"]:hover{background:#D1E5D8;color:#174D3D}
[role="listbox"] [role="option"][aria-selected="true"]{background:#17664D;color:#fff}
[data-testid="stButton"] button[kind="secondary"]:enabled{background:#E1EBE5;color:#174D3D;border-color:#799D8B}
[data-testid="stButton"] button[kind="secondary"]:enabled:hover{background:#D1E5D8;border-color:#17664D}
[data-testid="stButton"] button[kind="primary"]:enabled:hover{background:#104737;color:#fff}
.contribution-bar{accent-color:var(--nutrient-color);width:100%;height:.62rem;display:block;margin:.25rem 0 .75rem}

[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input,
[data-baseweb="input"] input,[data-baseweb="base-input"] input{background-color:#fff;color:#183B32}
[data-baseweb="input"] input::placeholder,[data-baseweb="base-input"] input::placeholder{color:#52675E}
[data-testid="stTextInput"] input:disabled,[data-testid="stNumberInput"] input:disabled,
[data-baseweb="input"] input:disabled,[data-baseweb="base-input"] input:disabled{color:#52675E;background-color:#F2F5F2}
[data-testid="stAppViewContainer"] :focus-visible{outline:2px solid #145C46;outline-offset:2px}
.st-key-analytics_tabs [role="tablist"]{gap:.45rem;padding:.25rem .25rem .45rem}
.st-key-analytics_tabs [role="tab"]{background:#DFEBE3;color:#174D3D;border:1px solid transparent;border-radius:.55rem;padding:.45rem .75rem}
.st-key-analytics_tabs [role="tab"] p{color:inherit}
.st-key-analytics_tabs [role="tab"]:hover{background:#C4DECF}
.st-key-analytics_tabs [role="tab"][aria-selected="true"]{background:#155E4B;color:#FFFFFF;font-weight:650}
.st-key-analytics_tabs [role="tab"]:focus-visible{outline:2px solid #155E4B;outline-offset:2px}
.st-key-analytics_tabs [data-baseweb="tab-highlight"],.st-key-analytics_tabs [data-baseweb="tab-border"]{display:none}
.np-alert{background:#FCEDEB;color:#751F28;border:1px solid #D99B9D;border-left:4px solid #A3323D;border-radius:10px;padding:.7rem .85rem;margin:.3rem 0 .6rem;line-height:1.5}
.np-alert strong{display:block;margin-bottom:.15rem}
.hero{background:#145C46;color:#fff;padding:.95rem 1.2rem;border-radius:14px;margin-bottom:.35rem}
.hero h1{color:#fff;margin:0;font-size:1.65rem}.hero p{color:#fff;margin:.25rem 0 0;font-size:.95rem}
.st-key-welcome_intro h2,.st-key-welcome_intro p{text-align:center}
[data-testid="stCaptionContainer"]{opacity:1}
.st-key-nutrient_references [data-testid="stMetricValue"] > div,
.st-key-bmi_result [data-testid="stMetricValue"] > div,
.st-key-energy_result [data-testid="stMetricValue"] > div{white-space:normal;overflow-wrap:anywhere;font-size:clamp(1.25rem,2.4vw,1.9rem)}
.st-key-recipe_cards [data-testid="stVerticalBlock"]{gap:.55rem}
.st-key-analytics_kpis [data-testid="stMetric"]{background:#E8F2EB;border-radius:12px;padding:.75rem}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#52675E}
.st-key-bmi_result{background:var(--bmi-bg);border-radius:12px;border-inline-start:5px solid var(--bmi-accent)}
.st-key-bmi_result [data-testid="stMetricValue"],.bmi-classification,.bmi-explanation{color:var(--bmi-text)}
.bmi-reference{padding:.4rem .7rem;border-radius:.4rem}
.bmi-reference[aria-current="true"]{outline:2px solid currentColor;outline-offset:-2px}
.st-key-recipe_cards h3{font-size:clamp(1.3rem,2.9vw,2rem);font-weight:700;color:#123F32;line-height:1.18;margin-bottom:.4rem;overflow-wrap:anywhere}
.st-key-recipe_cards [data-testid="stExpander"] summary,
.st-key-about_panel [data-testid="stExpander"] summary{background:#E5F0E8;color:#174D3D;border-radius:.55rem}
.st-key-recipe_cards [data-testid="stExpander"] summary:hover,
.st-key-about_panel [data-testid="stExpander"] summary:hover{background:#D1E5D8}
.st-key-about_panel [data-testid="stHeadingWithActionElements"] h3{color:#155E4B}
.about-heading{background:#155E4B;color:#fff;padding:.75rem 1rem;border-radius:.65rem}
.about-heading h2,.about-heading p{color:inherit;margin:0;padding:0}
.st-key-about_summary [data-testid="stMetric"]{background:#E5F0E8;border:1px solid #B6CDBE;border-radius:.6rem;padding:.65rem}
.st-key-about_summary [data-testid="stMetricValue"] > div{font-size:clamp(1rem,2.3vw,1.5rem);white-space:normal}
.st-key-about_panel [data-testid="stVerticalBlockBorderWrapper"]{background:#F0F6F1;border-radius:.65rem}
.st-key-about_panel [role="alert"]{color:#65430D}
.st-key-energy_result,.st-key-nutrient_references [data-testid="stMetric"]{background:#E8F2EB;border-radius:12px}
.st-key-nutrient_references [data-testid="stMetric"]{padding:.65rem .8rem}
.bmi-classification{font-size:1.55rem;font-weight:750;line-height:1.25;margin:.25rem 0;padding:.35rem .6rem;border-left:4px solid currentColor}
.st-key-recipe_cards [data-testid="stLayoutWrapper"]{min-width:0}
.card-meta{display:inline-block;color:#183B32;background:#E8F2EB;border:1px solid #AEC3B4;border-radius:999px;padding:.18rem .6rem;font-size:.84rem;margin:0 .25rem .25rem 0}
.nutrients{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4rem;margin:.35rem 0}
.nutrients .energy{grid-column:1/-1}.nutrients .energy b{font-size:1.28rem;color:#145C46}
.nutrients div{background:#E8F2EB;border-radius:8px;padding:.55rem;font-size:.9rem;overflow-wrap:anywhere}
.st-key-recipe_cards [data-testid="stVerticalBlockBorderWrapper"],.st-key-bmi_scale{background:#fff;border-radius:12px}
@media(max-width:700px){
  [data-testid="stMainBlockContainer"]{padding-top:3rem}
  .st-key-page_navigation [data-testid="stHorizontalBlock"]{flex-wrap:nowrap}
  .st-key-page_navigation [data-testid="stColumn"]{width:auto!important;flex:1 1 0!important;min-width:0}
}
</style>""", unsafe_allow_html=True)
st.markdown('<header class="hero"><h1>NutriPath</h1><p>Your personal Indian nutrition companion</p></header>', unsafe_allow_html=True)

def compact_alert(title, explanation):
    st.markdown(f'<div class="np-alert" role="alert"><strong>{html.escape(title)}</strong>{html.escape(explanation)}</div>', unsafe_allow_html=True)


def log_failure(operation, error):
    code = error.args[0] if error.args and isinstance(error.args[0], int) else None
    LOGGER.warning("Application action failed: operation=%s error_type=%s mysql_code=%s", operation, type(error).__name__, code)


def account_error_message(error):
    if error.reason == "setup":
        return "The account database setup is incomplete. Please contact the administrator before trying again."
    if error.reason in ("configuration", "permissions"):
        return "The account service cannot access its storage yet. Please contact the administrator to check its connection and permissions."
    return "The account service is temporarily unavailable. Please try again later or contact the administrator."


def registration_validation_message(error):
    message = str(error)
    approved = ("Enter your display name.", "Use a display name", "Use a password", "The two passwords", "Use an email", "Enter a valid email", "Use 3-64", "Enter your email")
    return message if message.startswith(approved) else "Please check the account details and try again."


def fmt(value, unit=""):
    """Attach units only to finite numeric values, never to missing text."""
    try:
        if pd.isna(value) or not math.isfinite(float(value)):
            return "Data unavailable"
        return f"{float(value):,.2f}" + (f" {unit}" if unit else "")
    except (TypeError, ValueError):
        return "Data unavailable"


def public_food_label(value):
    return "" if pd.isna(value) else PUBLIC_DIET_LABELS.get(value, value)


def dietary_chart_label(value):
    return public_food_label(value) or "Compatibility undetermined"


def render_cards(recipes, preference, targets):
    if recipes.empty:
        st.info("No screened recipes match the selected filters. Change one filter to try a different combination.")
        return
    columns_to_export = ["recipe_name", "dietary_status", "food_category",
                         "energy", "protein", "carbohydrates", "fat", "iron", "basis"]
    exported = []
    rows = recipes.to_dict("records")
    card_grid = st.container(key="recipe_cards")
    for offset in range(0, len(rows), 2):
        for column, row in zip(card_grid.columns(2, gap="medium"), rows[offset:offset + 2]):
            details = recipe_details(row["recipe_code"])
            nutrition = details["nutrients"]
            _, featured = recipe_card_ingredients(details)
            serving = row.get("servings_unit")
            named = pd.notna(serving) and bool(str(serving).strip())
            basis = f"Per named serving unit · {serving}" if named else "Per 100 g"
            values = {
                "energy": (row.get("calories_per_serving") if named else nutrition.get("energy_kcal"), "kcal"),
                "protein": (row.get("protein_per_serving_g") if named else nutrition.get("protein_g"), "g"),
                "carbohydrates": (nutrition.get("unit_serving_carb_g" if named else "carb_g"), "g"),
                "fat": (nutrition.get("unit_serving_fat_g" if named else "fat_g"), "g"),
                "iron": (row.get("iron_per_serving_mg") if named else nutrition.get("iron_mg"), "mg"),
            }
            diet_labels = [public_food_label(row.get("dietary_status"))]
            if pd.notna(row.get("dairy_based")) and row["dairy_based"]:
                diet_labels.append("Dairy-Based")
            labels = {"dietary_status": " · ".join(filter(None, diet_labels)),
                      "food_category": public_food_label(row.get("food_category"))}
            exported.append({"recipe_name": row["recipe_name"], **labels,
                             **{field: amount for field, (amount, _) in values.items()}, "basis": basis})
            with column, st.container(border=True):
                st.subheader(str(row["recipe_name"]))
                for value in filter(None, labels.values()):
                    st.markdown(f'<span class="card-meta">{html.escape(value)}</span>', unsafe_allow_html=True)
                metrics = "".join(f'<div class="{field}"><b>{fmt(amount, unit)}</b><br>{field.title()}</div>' 
                                  for field, (amount, unit) in values.items())
                st.markdown(f'<div class="nutrients">{metrics}</div>', unsafe_allow_html=True)
                st.caption(basis)
                if not named:
                    st.caption("Named serving information is unavailable.")
                notice = row.get("ingredient_notice")
                if isinstance(notice, str) and notice:
                    st.caption(notice)
                if featured:
                    chips = "".join(f'<span class="card-meta">{html.escape(item["label"])}</span>' for item in featured[:6])
                    st.markdown(f"<b>Key ingredients</b><br>{chips}", unsafe_allow_html=True)
                with st.expander("Why this recipe?", expanded=False):
                    st.text(explain_recipe(row, featured, preference, targets if named else None))
                if details["link"]:
                    st.link_button("View Original Recipe", details["link"])
                elif details["source"]:
                    st.caption(details["source"])
    st.download_button("Download results (CSV)", pd.DataFrame(exported, columns=columns_to_export)
                       .to_csv(index=False, float_format="%.2f").encode("utf-8-sig"), "nutripath_recipes.csv", "text/csv")


BMI_PRESENTATION = {
    "Underweight": ("#E5F0FA", "#245C8D", "#78AED6", "Below 18.50",
                    "Your BMI is below the Indian reference range of 18.50 to below 23.00."),
    "Normal weight": ("#E4F3E9", "#216B43", "#68BA8C", "18.50 to below 23.00",
                      "Your BMI is within the Indian reference range of 18.50 to below 23.00."),
    "Overweight": ("#FFF2D8", "#92600D", "#E4B34E", "23.00 to below 25.00",
                   "Your BMI is from 23.00 to below 25.00 under the Indian classification."),
    "Obesity": ("#FBE5E2", "#A63F32", "#D77C6D", "25.00 and above",
                "Your BMI is 25.00 or above under the Indian classification."),
}


def render_bmi_chart(result):
    """Responsive SVG range strip: all marks share one explicit numeric scale."""
    bmi = float(result["bmi"])
    maximum = max(35.0, float(math.ceil(bmi + 5)))
    left, width = 24.0, 852.0
    def position(value):
        return left + value / maximum * width
    limits = (0.0, 18.5, 23.0, 25.0, maximum)
    bands = zip(BMI_PRESENTATION.items(), limits, limits[1:])
    rectangles = "".join(
        f'<rect x="{position(start):.3f}" y="55" width="{(end-start)/maximum*width:.3f}" height="30" '
        f'fill="{colors[2]}" data-start="{start:.2f}" data-end="{end:.2f}" />'
        for (_, colors), start, end in bands
    )
    marker = position(bmi)
    label_x = max(100.0, min(800.0, marker))
    category = html.escape(result["bmi_category"])
    thresholds = "".join(f'<text x="{position(value):.3f}" y="120" text-anchor="middle" font-size="15" fill="#52675E">{value:g}</text>'
                         for value in (18.5, 23, 25))
    category_text = result["bmi_category"]
    _, active_ink, _, _, _ = BMI_PRESENTATION[category_text]
    legend = "".join(
        f'<div class="bmi-reference" aria-current="{str(name == category_text).lower()}" '
        f'style="background:{background};color:{ink};border-left:8px solid {accent}">'
        f'<strong>{name}</strong>{" (your category)" if name == category_text else ""}<br>{label}</div>'
        for name, (background, ink, accent, label, _) in BMI_PRESENTATION.items()
    )
    st.html(f'''<div aria-label="Indian BMI classification ranges">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 125" role="img" aria-label="BMI {bmi:.2f}, {category}" style="width:100%;height:auto;display:block" data-bmi="{bmi:.2f}" data-maximum="{maximum:.2f}">
        <title>Your BMI {bmi:.2f}: {category}</title>
        <text x="{label_x:.3f}" y="23" text-anchor="middle" font-size="20" fill="{active_ink}">Your BMI: {bmi:.2f}</text>
        {rectangles}
        <line x1="{marker:.3f}" x2="{marker:.3f}" y1="35" y2="100" stroke="{active_ink}" stroke-width="4" data-role="bmi-marker" />
        <circle cx="{marker:.3f}" cy="55" r="5" fill="{active_ink}" />
        <text x="24" y="120" font-size="15" fill="#526a5c">0.00</text>
        {thresholds}
        <text x="876" y="120" text-anchor="end" font-size="15" fill="#526a5c">{maximum:.2f}</text>
      </svg>
      <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4rem">{legend}</div>
    </div>''')
    st.caption(f"Calculated BMI: {bmi:.2f} kg/m² | Indian category: {result['bmi_category']}. BMI is a screening measure, not a diagnosis. The right edge is a display limit; the obesity range has no upper cutoff here.")


PAGES = ("My Health & Nutrition", "My Food & Recipes", "Nutrition Analytics", "About NutriPath")
DEFAULT_PROFILE = dict(age=25, sex="female", weight_kg=65.0, height_cm=170.0,
                       activity_level="Sedentary")
PROFILE_KEYS = {name: "_profile_" + name for name in DEFAULT_PROFILE}
FIBRE_UNAVAILABLE = "We cannot currently calculate a reliable daily fibre reference from the available information."


def mark_fibre_unavailable(assessment):
    # The legacy API accepts a work category, but Stage E does not infer one.
    # Remove its temporary compatibility value from the saved, displayed result.
    assessment["profile"]["fibre_activity"] = None
    assessment["requirements"]["fibre_activity"] = None
    assessment["requirements"]["nutrients"]["fibre"] = dict(value=None, unit="g/day", type=None, reason=FIBRE_UNAVAILABLE)
    assessment["fibre_reference_policy"] = "unavailable_without_work_category"
    return assessment


def save_profile_draft():
    draft = {name: st.session_state[key] for name, key in PROFILE_KEYS.items()}
    st.session_state["profile_draft"] = draft
    return draft


def submit_profile():
    draft = save_profile_draft()
    try:
        assessment = calculate_health_assessment(**draft, fibre_activity="Sedentary work", dietary_preference="All recipes")
        assessment["profile"].pop("dietary_preference", None)
        assessment = mark_fibre_unavailable(assessment)
    except (ValueError, TypeError) as error:
        log_failure("assessment_validation", error)
        message = str(error).lower()
        if "age" in message:
            notice = ("Please check your age", "Enter a whole-number age from 19 to 78 years, then calculate again.")
        elif "weight" in message:
            notice = ("Please check your weight", "Enter a weight from 1.00 to 300.00 kg, then calculate again.")
        elif "height" in message:
            notice = ("Please check your height", "Enter a height from 50.00 to 250.00 cm, then calculate again.")
        else:
            notice = ("Please check your profile", "We could not calculate a reliable estimate from these details. Check your measurements and activity choice, then try again.")
        st.session_state["assessment_error"] = notice
        return  # Preserve the last valid assessment and independent recipe work.
    st.session_state["assessment"] = assessment
    st.session_state["assessment_revision"] = st.session_state.get("assessment_revision", 0) + 1
    st.session_state.pop("assessment_error", None)
    st.session_state.setdefault("recipe_results", {}).pop("Personalized Recipes", None)


def saved_profile_caption():
    assessment = st.session_state.get("assessment")
    if assessment:
        profile = assessment["profile"]
        st.caption(f"Using saved assessment: age {profile['age']}, {profile['sex']}, {profile['weight_kg']:.2f} kg, {profile['height_cm']:.2f} cm | {profile['activity_level']}. These are the details you last submitted; editing the form does not change your results until you calculate again.")
    return assessment


def profile_page():
    st.header("My Health & Nutrition")
    saved = saved_profile_caption()
    with st.chat_message("assistant", avatar=":material/eco:"):
        st.write("Let's start with a few details about you. When you're ready, choose Calculate My Nutrition Needs. I'll explain the results using the information you submit.")
    st.caption("Your saved results stay the same while you edit. Your edits stay with this session until you calculate again.")
    defaults = st.session_state.get("profile_draft", saved["profile"] if saved else DEFAULT_PROFILE)
    with st.sidebar.container():
        st.subheader("Health profile")
        st.number_input("Age (years)", 19, 78, int(defaults["age"]), key=PROFILE_KEYS["age"], on_change=save_profile_draft)
        st.number_input("Weight (kg)", 1.0, 300.0, float(defaults["weight_kg"]), .5, format="%.2f", key=PROFILE_KEYS["weight_kg"], on_change=save_profile_draft)
        st.selectbox("Physical activity level", list(ACTIVITY_FACTORS), index=list(ACTIVITY_FACTORS).index(defaults["activity_level"]), key=PROFILE_KEYS["activity_level"], on_change=save_profile_draft, format_func=lambda value: {"Sedentary": "Sedentary · little exercise", "Lightly active": "Light · 1–3 days/week", "Moderately active": "Moderate · 3–5 days/week", "Very active": "Very active · 6–7 days/week", "Extra active": "Extra active · demanding work/training"}[value], help="Choose the description that fits your usual week. These are the app's existing energy-estimation activity levels.")
        st.selectbox("Sex used for reference equations", ["female", "male"], index=["female", "male"].index(defaults["sex"]), key=PROFILE_KEYS["sex"], on_change=save_profile_draft)
        st.number_input("Height (cm)", 50.0, 250.0, float(defaults["height_cm"]), .5, format="%.2f", key=PROFILE_KEYS["height_cm"], on_change=save_profile_draft)
        st.caption("For general adult nutrition education, ages 19-78. This assessment does not cover pregnancy, breastfeeding or medical nutrition needs.")
        if "assessment_error" in st.session_state:
            compact_alert(*st.session_state["assessment_error"])
        st.button("Calculate My Nutrition Needs", type="primary", width="stretch", on_click=submit_profile)
    dashboard_page()


def render_daily_panels(result):
    references = result["requirements"]["nutrients"]
    specifications = [
        ("protein", "protein", "g", "Helps your body maintain and repair tissues."),
        ("iron", "iron", "mg", "Helps your body carry oxygen."),
        ("calcium", "calcium", "mg", "Supports bones and normal body functions."),
        ("vitamin_c", "vitamin C", "mg", "Helps make collagen, which supports body tissues."),
        ("vitamin_b12", "vitamin B12", "µg", "Supports nerves and red blood cell formation."),
    ]
    with st.container(key="nutrient_references"):
        st.caption("ICMR-NIN 2020 daily references for the submitted profile.")
        for offset in range(0, len(specifications), 3):
            row = specifications[offset:offset + 3]
            for column, (key, name, unit, purpose) in zip(st.columns(3), row):
                with column, st.container(border=True):
                    st.metric(f"Daily {name} reference", fmt(references[key]["value"], unit))
                    st.write(purpose)
    with st.expander("See the reference charts and scientific details"):
        st.write("Each small chart shows one verified reference amount in its own unit. They are not progress bars for food you have eaten, and different nutrient amounts should not be compared as percentages.")
        for offset in range(0, len(specifications), 2):
            row = specifications[offset:offset + 2]
            for column, (key, name, unit, purpose) in zip(st.columns(len(row)), row):
                ref = references[key]
                with column, st.container(border=True):
                    st.markdown(f"**{name.title()} | {fmt(ref['value'], unit)} per day**")
                    st.caption(purpose)
                    st.vega_lite_chart({"height": 75,
                        "data": {"values": [{"Reference": "Daily reference", "Amount": ref["value"], "Unit": ref["unit"], "Label": fmt(ref["value"], unit)}]},
                        "layer": [
                            {"mark": {"type": "bar", "color": "#367452", "cornerRadiusEnd": 5}},
                            {"mark": {"type": "text", "align": "right", "dx": -10, "color": "white", "fontSize": 13}, "encoding": {"text": {"field": "Label"}}}
                        ],
                        "encoding": {"x": {"field": "Amount", "type": "quantitative", "axis": None},
                                     "y": {"field": "Reference", "type": "nominal", "axis": None},
                                     "tooltip": [{"field": "Label", "type": "nominal"}, {"field": "Unit", "type": "nominal"}]}}, width="stretch")
                    st.caption(f"ICMR-NIN 2020 | {ref['type']} | {ref['unit']}")


def energy_visualization(result):
    daily = result["targets"]["daily_energy_kcal"]
    resting = result["targets"]["bmr_kcal"]
    st.write("Your daily estimate includes the energy used at rest plus the allowance from your selected activity level. It can differ from what you need on a particular day.")
    allowance = daily - resting
    values = [{"Part": "At rest", "Amount": resting, "Position": resting / 2, "Label": fmt(resting)},
              {"Part": "Activity estimate allowance", "Amount": allowance, "Position": resting + allowance / 2, "Label": fmt(allowance)}]
    st.vega_lite_chart({"height": 95, "data": {"values": values},
        "layer": [
            {"mark": {"type": "bar", "height": 38, "cornerRadius": 4},
             "encoding": {"x": {"field": "Amount", "type": "quantitative", "stack": "zero", "axis": None},
                          "color": {"field": "Part", "type": "nominal", "scale": {"domain": ["At rest", "Activity estimate allowance"], "range": ["#256344", "#467956"]}, "legend": {"orient": "bottom", "title": None}},
                          "order": {"field": "Position", "type": "quantitative"}}},
            {"mark": {"type": "text", "color": "white", "fontSize": 12},
             "encoding": {"x": {"field": "Position", "type": "quantitative"}, "text": {"field": "Label", "type": "nominal"}}}
        ], "encoding": {"tooltip": [{"field": "Part", "type": "nominal"}, {"field": "Amount", "type": "quantitative", "format": ".2f"}]}}, width="stretch")
    st.caption(f"Total: {fmt(daily)} calories per day. The activity allowance is a model estimate, not calories measured during exercise.")
    with st.expander("How are my daily calories estimated?"):
        st.write("The existing Mifflin-St Jeor equation estimates resting energy from age, reference sex, height and weight. The selected conventional activity multiplier turns that into one daily energy estimate. This is an international method, not an ICMR-NIN-specific equation.")


def dashboard_page():
    result = st.session_state.get("assessment")
    if result is None:
        st.info("Your nutrition summary will appear here after you submit the form. You can also explore Indian recipes on the next page without completing an assessment.")
        return
    st.subheader("Here's your nutrition summary")
    with st.chat_message("assistant", avatar=":material/eco:"):
        st.write(health_summary(result))
    left, right = st.columns(2)
    with left, st.container(border=True, key="bmi_result"):
        category = result["bmi_category"]
        background, ink, accent, _, explanation = BMI_PRESENTATION[category]
        st.html(f"<style>.st-key-bmi_result{{--bmi-bg:{background};--bmi-text:{ink};--bmi-accent:{accent}}}</style>")
        st.metric("Your BMI", fmt(result["bmi"], "kg/m²"))
        st.markdown(f'<div class="bmi-classification" data-bmi-category="{html.escape(category)}">{html.escape(category)}</div>'
                    f'<p class="bmi-explanation">{html.escape(explanation)}</p>', unsafe_allow_html=True)
        st.caption("BMI is a screening indicator, not a diagnosis. It does not directly measure body fat or individual health.")
    with right, st.container(border=True, key="energy_result"):
        st.metric("Estimated daily energy need", fmt(result["targets"]["daily_energy_kcal"], "kcal/day"))
        st.metric("Estimated resting energy", fmt(result["targets"]["bmr_kcal"], "kcal/day"))
        st.caption("BMR and daily energy use Mifflin-St Jeor and the selected activity multiplier.")
    with st.container(border=True, key="bmi_scale"):
        st.markdown("**BMI classification range**")
        render_bmi_chart(result)
    with st.expander("See energy estimate details"):
        energy_visualization(result)
    st.subheader("Your daily nutrient references")
    render_daily_panels(result)
    st.caption(FIBRE_UNAVAILABLE)
    with st.expander("Why isn't there a fibre number? Other reference details"):
        st.write("The source uses separate work categories for fibre. We do not have a validated way to convert your activity choice into those categories, so I won't guess a fibre target.")
        requirements = result["requirements"]
        table = pd.DataFrame([{"Nutrient": key.replace("_", " ").title(), "Daily reference": fmt(ref["value"], ref["unit"]), "Reference type": ref["type"]} for key, ref in requirements["nutrients"].items() if key != "fibre"])
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption(f"[ICMR-NIN 2020 reference published by FSSAI]({requirements['source_url']}). Source fibre information remains unchanged; it is not assigned to this profile.")
    if st.button("Explore my food recommendations", type="primary"):
        st.session_state["scroll_to_page_top"] = True
        st.switch_page(PAGE_OBJECTS[1])
    st.subheader("A few questions you might have")
    for question, answer in EDUCATIONAL_ANSWERS.items():
        with st.expander(question):
            st.write(answer)
    st.caption("These explanations use fixed educational text and your calculated values. This is not an open-ended AI or medical chatbot.")


def recipe_error(error):
    log_failure("load_recipes", error)
    if isinstance(error, ValueError) and "NUTRITION_DB_PASSWORD" in str(error):
        body = "The recipe service connection has not been configured. Please contact the administrator, then try again."
    else:
        body = "We could not retrieve the recipe information. Please try again later or contact the administrator."
    st.session_state["recipe_error"] = ("Unable to load recipes", body)


RECIPE_NUTRIENTS = {
    "Calories": ("calories_per_serving", "kcal", "#145C46", "meal_energy_kcal"),
    "Protein": ("protein_per_serving_g", "g", "#286584", "meal_protein_g"),
    "Iron": ("iron_per_serving_mg", "mg", "#89590E", "meal_iron_mg"),
}


def reference_layer(value, label):
    return {"data": {"values": [{"Benchmark": value, "Reference": label}]},
            "mark": {"type": "rule", "color": "#89590E", "strokeDash": [6, 4], "size": 2},
            "encoding": {"x": {"field": "Benchmark", "type": "quantitative"},
                         "tooltip": [{"field": "Reference"}, {"field": "Benchmark", "format": ".2f"}]}}


def recipe_comparison_chart(recipes, nutrient, references):
    field, unit, color, _ = RECIPE_NUTRIENTS[nutrient]
    amounts = pd.to_numeric(recipes[field], errors="coerce")
    named = recipes.servings_unit.fillna("").astype(str).str.strip().ne("")
    valid = recipes.loc[named & amounts.between(0, float("inf"), inclusive="left")].copy()
    if valid.empty:
        st.info(f"No usable {nutrient.lower()} values in these results.")
        return
    valid["Amount"] = amounts.loc[valid.index]
    valid["Recipe"] = valid.recipe_name.astype(str) + " (" + valid.recipe_code.astype(str) + ")"
    valid["Serving"] = valid.servings_unit.fillna("Not documented")
    valid["Value"] = valid.Amount.map(lambda amount: f"{amount:,.2f} {unit}")
    layers = [
        {"mark": {"type": "bar", "color": color},
         "encoding": {"tooltip": [{"field": "Recipe"}, {"field": "Serving"}, {"field": "Value"}]}},
        {"mark": {"type": "text", "align": "left", "dx": 5, "color": "#183B32"},
         "encoding": {"text": {"field": "Value"}}},
    ]
    for label, value in references:
        layers.append(reference_layer(value, label))
    # Rules span the chart, while recipe position is scoped to the bar and value labels.
    y = {"field": "Recipe", "type": "nominal", "title": None,
         "sort": valid.Recipe.tolist(), "axis": {"labelLimit": 145}}
    for layer in layers[:2]:
        layer["encoding"]["y"] = y
    upper = max(valid.Amount.max(), *(value for _, value in references), 1)
    height = max(155, 29 * len(valid) + 60)
    st.vega_lite_chart({"title": f"{nutrient} per named serving unit",
        "data": {"values": valid[["Recipe", "Serving", "Amount", "Value"]].to_dict("records")},
        "encoding": {"x": {"field": "Amount", "type": "quantitative", "title": unit,
                           "axis": {"tickCount": 5}, "scale": {"domain": [0, upper * 1.30]}}}, "layer": layers},
                        width="stretch", height=height)
    for caption, amount in references:
        st.caption(f"Dashed line · {caption}: {amount:,.2f} {unit}")
    low, high = valid.Amount.min(), valid.Amount.max()
    def describe(value):
        matches = valid.loc[valid.Amount.eq(value), "recipe_name"].tolist()
        return ", ".join(map(str, matches[:3])) + (f" and {len(matches)-3} more" if len(matches) > 3 else "")
    if low == high:
        insight = f"All {len(valid):,} usable results have {low:,.2f} {unit}."
    else:
        insight = f"Highest: {describe(high)} ({high:,.2f} {unit}). Lowest: {describe(low)} ({low:,.2f} {unit})."
    st.caption(f"{insight} {len(valid):,} of {len(recipes):,} displayed recipes have usable named-serving values.")


def render_recipe_comparisons(recipes, targets):
    if recipes.empty:
        return
    if targets:
        st.subheader("Compare Your Recommended Recipes")
        st.caption("Compare the same recipes shown below, in result order. Each dashed line uses the recommendation engine’s illustrative scoring target. Exceeding a target does not by itself make a recipe better or worse.")
        for column, (nutrient, (_, _, _, key)) in zip(st.columns(3), RECIPE_NUTRIENTS.items()):
            with column:
                recipe_comparison_chart(recipes, nutrient, [("Illustrative recipe target", targets[key])])
    else:
        st.subheader("Explore Recipe Nutrition")
        nutrient = st.selectbox("Nutrient to compare", list(RECIPE_NUTRIENTS), key="explore_recipe_nutrient")
        st.caption("Bars follow the displayed recipe order.")
        recipe_comparison_chart(recipes, nutrient, [])


def recipes_page():
    st.header("My Food & Recipes")
    preferences = st.session_state.setdefault("recipe_preferences", {})
    modes = ["Personalized Recipes", "Explore Indian Recipes"]
    if preferences.get("mode") not in modes:
        preferences["mode"] = modes[0]
    mode = st.radio("Recipe mode", modes, index=modes.index(preferences.get("mode", modes[0])), horizontal=True)
    preferences["mode"] = mode
    diets = PUBLIC_DIET_OPTIONS
    saved_diet = public_food_label(preferences.get("diet", "All Recipes"))
    if saved_diet not in diets:
        saved_diet = "All Recipes"
    diet = st.selectbox("Dietary preference", diets, index=diets.index(saved_diet))
    preferences["diet"] = diet
    category = st.selectbox("Food category", [None, *FOOD_CATEGORIES],
                            format_func=lambda value: value or "All food categories")
    food_filters = {"food_category": category} if category else {}

    assessment = saved_profile_caption() if mode == "Personalized Recipes" else None
    if mode == "Personalized Recipes" and assessment is None:
        st.info("Choose Previous to calculate your nutrition needs first, or switch to Explore Indian Recipes to browse without an assessment.")
        return
    limits = [6, 10, 20, 50]
    limit = st.selectbox("Recipes to display", limits, index=limits.index(preferences.get("limit", 10)))
    preferences["limit"] = limit
    request = ("MySQL", limit, st.session_state.get("assessment_revision") if assessment else None,
               diet, category)
    results = st.session_state.setdefault("recipe_results", {})
    result = results.get(mode)
    if result and result["request"] != request:
        results.pop(mode)
        result = None
    error_slot = st.empty()
    if "recipe_error" in st.session_state:
        with error_slot.container():
            compact_alert(*st.session_state["recipe_error"])
    action = "Find My Recipes" if mode == "Personalized Recipes" else "Explore Recipes"
    if st.button(action, type="primary"):
        st.session_state.pop("recipe_error", None)
        error_slot.empty()
        connection = None
        try:
            with st.spinner("Retrieving screened Indian recipes..."):
                connection = get_connection()
                if connection is None:
                    raise ConnectionError("Recipe database connection is unavailable.")
                if assessment:
                    profile = {key: value for key, value in assessment["profile"].items() if key not in ("fibre_activity", "dietary_preference")}
                    profile["dietary_preference"] = diet
                    targets, recipes = discover_personalized(connection, **profile, **food_filters, limit=limit)
                    matched = None
                else:
                    matched, recipes = explore_recipes(connection, dietary_preference=diet, limit=limit, **food_filters)
                    targets = None
                result = dict(request=request, recipes=recipes, targets=targets, matched=matched)
                results[mode] = result
        except Exception as error:
            results.pop(mode, None)
            result = None
            recipe_error(error)
            with error_slot.container():
                compact_alert(*st.session_state["recipe_error"])
        finally:
            if connection is not None:
                connection.close()
    if result:
        if result["matched"] is not None:
            st.caption(f"{result['matched']} recipes match | Showing {len(result['recipes'])}")
        if result["targets"]:
            target = result["targets"]
            st.caption(f"Illustrative match targets: {target['meal_energy_kcal']:.2f} kcal, {target['meal_protein_g']:.2f} g protein, {target['meal_iron_mg']:.2f} mg iron. Each is 30.00% of a daily reference, an application assumption rather than a prescribed meal split.")
        render_recipe_comparisons(result["recipes"], result["targets"])
        render_cards(result["recipes"], diet, result["targets"])


def count_text(value):
    return f"{int(value):,}" if pd.notna(value) else "Data unavailable"


DIET_COLOURS = {"Vegetarian": "#155E4B", "Non-Vegetarian": "#2563EB",
                "Eggetarian": "#B45309", "Compatibility undetermined": "#64748B", "Dairy-Based": "#9333EA"}
NUTRIENT_COLOURS = {"energy": "#C2410C", "calories": "#C2410C", "protein": "#2563EB",
                    "carbohydrate": "#0F766E", "carb": "#0F766E", "fat": "#B45309",
                    "iron": "#BE123C", "calcium": "#7C3AED", "fibre": "#15803D",
                    "personalized": "#6D28D9"}


def nutrient_colour(field):
    return NUTRIENT_COLOURS.get(field.casefold().split("_", 1)[0], "#155E4B")


def diet_color(field, observed):
    colors = {label: color for label, color in DIET_COLOURS.items() if label in set(observed)}
    return {"field": field, "type": "nominal", "title": "Dietary category",
            "scale": {"domain": list(colors), "range": list(colors.values())}}


def analytics_table(data):
    """Keep numeric types for sorting, with two-decimal display formatting."""
    settings = {column: st.column_config.NumberColumn(format="%d" if pd.api.types.is_integer_dtype(data[column]) else "%.2f")
                for column in data.select_dtypes(include="number").columns}
    st.dataframe(data, hide_index=True, width="stretch", column_config=settings)


def analytics_histogram(data, field, label):
    with st.container(border=True):
        histogram_contents(data, field, label)


def histogram_contents(data, field, label):
    values = data[[field]].dropna()
    if values.empty:
        st.info("No usable values for this chart in the selected recipes.")
        return
    histogram = {"mark": {"type": "bar", "color": nutrient_colour(field)},
        "encoding": {"x": {"field": field, "type": "quantitative", "bin": {"maxbins": 25}, "title": label},
                     "y": {"aggregate": "count", "type": "quantitative", "title": "Recipe count"},
                     "tooltip": [{"field": field, "type": "quantitative", "bin": {"maxbins": 25}, "title": label, "format": ".2f"},
                                 {"aggregate": "count", "type": "quantitative", "title": "Recipe count"}]}}
    layers = [histogram]
    for method, dash in (("mean", [1, 0]), ("median", [7, 4])):
        layers.append({"transform": [{"calculate": f"'{method.title()}'", "as": "Statistic"}],
                       "mark": {"type": "rule", "strokeDash": dash, "size": 3},
                       "encoding": {"x": {"aggregate": method, "field": field, "type": "quantitative", "title": label},
                                    "color": {"field": "Statistic", "type": "nominal", "scale": {
                                        "domain": ["Mean", "Median"], "range": ["#3730A3", "#A45308"]},
                                        "legend": {"orient": "bottom"}},
                                    "tooltip": [{"aggregate": method, "field": field, "type": "quantitative",
                                                 "title": method.title(), "format": ".2f"}]}})
    st.vega_lite_chart({"height": 265, "title": f"{label} - histogram", "data": {"values": values.to_dict("records")},
                        "layer": layers}, width="stretch")
    amounts = values[field]
    mean, median = amounts.mean(), amounts.median()
    relation = "close to" if round(mean, 2) == round(median, 2) else "above" if mean > median else "below"
    st.caption(f"{len(amounts):,} valid recipes. The mean ({fmt(mean)}, solid indigo) is {relation} the median ({fmt(median)}, dashed amber). "
               "Large or small values can pull the mean away from the middle of the sample.")


def analytics_bar_chart(data, category, measure, title, *, extra_tooltip=None, order="-x", count=False):
    with st.container(border=True):
        bar_chart_contents(data, category, measure, title, extra_tooltip, order, count)


def bar_chart_contents(data, category, measure, title, extra_tooltip, order, count):
    tooltip = [{"field": category}, {"field": measure, "type": "quantitative", "title": title, "format": ",d" if count else ",.2f"}]
    if extra_tooltip:
        tooltip.append({"field": extra_tooltip, "title": "Valid recipes" if extra_tooltip == "count" else "Recipe code"})
    st.vega_lite_chart({"title": title,
        "data": {"values": data.to_dict("records")},
        "encoding": {"x": {"field": measure, "type": "quantitative", "title": title},
                     "y": {"field": category, "type": "nominal", "title": None, "sort": order,
                           "axis": {"labelLimit": 270, "labelOverlap": False}},
                     "tooltip": tooltip},
        "layer": [{"mark": {"type": "bar", "color": nutrient_colour(measure), "cornerRadiusEnd": 3}},
                  {"mark": {"type": "text", "align": "left", "dx": 4, "color": "#17382F"},
                   "encoding": {"text": {"field": measure, "type": "quantitative",
                                         "format": ",d" if count else ",.2f"},
                                "x": {"field": measure, "type": "quantitative", "scale": {"padding": 47}}}}]},
                        width="stretch", height=max(155, len(data) * 29 + 50))


def recipe_bars(recipes, measure, title):
    labels = recipes["recipe_name"].astype(str) + " (" + recipes["recipe_code"].astype(str) + ")"
    analytics_bar_chart(recipes.assign(Recipe=labels), "Recipe", measure, title, order=labels.tolist())


def dietary_counts_chart(records, title):
    if records.empty:
        st.info("No recipes match this selection.")
        return
    counts = dietary_compatibility_counts(records)
    total = records.recipe_code.nunique()
    tallies = counts.set_index("Category").RecipeCount
    uncertain = tallies.get("Compatibility undetermined", 0)
    dairy = tallies.get("Dairy-Based", 0)
    st.caption(f"{uncertain:,} of {total:,} recipes excluded from primary dietary comparisons because compatibility is undetermined. "
               f"Dairy-Based overlaps these groups and includes {dairy:,} recipes.")
    counts = counts[counts.Category.isin(("Vegetarian", "Eggetarian", "Non-Vegetarian"))].copy()
    if counts.empty:
        st.info("No supported primary dietary categories in this selection.")
        return
    counts["Share"] = counts.RecipeCount / total
    counts["Label"] = [f"{count:,} ({share:.2%})" for count, share in zip(counts.RecipeCount, counts.Share)]
    st.vega_lite_chart({"title": title,
        "data": {"values": counts.to_dict("records")},
        "encoding": {"x": {"field": "RecipeCount", "type": "quantitative", "title": "Recipes",
                           "axis": {"tickCount": 5}, "scale": {"domain": [0, int(counts.RecipeCount.max()) * 1.28]}},
                     "y": {"field": "Category", "type": "nominal", "title": None, "sort": counts.Category.tolist()}},
        "layer": [{"mark": {"type": "bar", "size": 22}, "encoding": {
                       "color": {**diet_color("Category", counts.Category), "legend": None},
                       "tooltip": [{"field": "Category"}, {"field": "RecipeCount", "title": "Recipes", "format": ",d"},
                                   {"field": "Share", "format": ".2%"}]}},
                  {"mark": {"type": "text", "align": "left", "dx": 5, "color": "#183B32"},
                   "encoding": {"text": {"field": "Label"}}}]}, width="stretch", height=max(195, len(counts)*38 + 50))
    st.caption(f"Shares use all {total:,} unique recipes in this selection.")


def screening_breakdown(snapshot):
    total = snapshot["total_recipes"]
    screened = len(snapshot["screened"])
    if not total:
        st.info("No recipe identifiers were found in the database.")
        return
    outcomes = pd.DataFrame({"Outcome": ["Passed screening", "Excluded"], "Recipes": [screened, total - screened]})
    outcomes["Share (%)"] = outcomes["Recipes"] / total * 100
    st.vega_lite_chart({"title": "Recommendation screening outcomes",
        "data": {"values": outcomes.to_dict("records")},
        "layer": [
            {"mark": {"type": "arc", "innerRadius": 64, "outerRadius": 106},
             "encoding": {"theta": {"field": "Recipes", "type": "quantitative"},
                          "color": {"field": "Outcome", "type": "nominal", "legend": {"orient": "bottom"},
                                    "scale": {"domain": outcomes.Outcome.tolist(), "range": ["#145C46", "#D69A36"]}},
                          "tooltip": [{"field": "Outcome"}, {"field": "Recipes", "format": ",d"},
                                      {"field": "Share (%)", "format": ".2f"}]}},
            {"data": {"values": [{"Screened": f"{screened/total:.2%}"}]},
             "mark": {"type": "text", "fontSize": 24, "fontWeight": "bold", "color": "#183B32"},
             "encoding": {"text": {"field": "Screened"}}}
        ]}, width="stretch", height=275)
    st.caption(f"{screened:,} of {total:,} recipe identifiers passed ({screened / total:.2%}). {total-screened:,} were excluded from rankings and recommendations.")


def render_recipe_contribution(top, assessment):
    with st.container(border=True):
        recipe_contribution_contents(top, assessment)


def recipe_contribution_contents(top, assessment):
    st.markdown("**Estimated contribution to daily references**")
    recipes = top.set_index("recipe_code")
    code = st.selectbox("Recipe for daily contribution", recipes.index, format_func=lambda key: f"{recipes.at[key, 'recipe_name']} ({key})")
    recipe = recipes.loc[code].copy()
    serving = recipe.get("servings_unit")
    if pd.isna(serving) or not str(serving).strip():
        st.info("A named serving unit is unavailable for this recipe.")
        return
    st.caption(f"Estimated contribution for one named serving unit · {serving}.")
    for row in calculate_recipe_contributions(recipe, assessment).itertuples(index=False):
        if pd.isna(row.percentage):
            st.write(f"**{row.nutrient}** · Data unavailable")
        else:
            label = f"{row.nutrient}: {row.percentage:.2f}% · {fmt(row.amount, row.unit)} of {fmt(row.daily_target, row.unit)} daily reference"
            st.markdown(f'{html.escape(label)}<progress class="contribution-bar" max="100" value="{min(100., row.percentage)}" '
                        f'style="--nutrient-color:{nutrient_colour(row.nutrient)}" aria-label="{html.escape(label)}"></progress>',
                        unsafe_allow_html=True)
    st.caption("This shows hypothetical contribution for one named serving unit. It is separate from the match score and does not record intake. A value over 100% does not by itself establish harm.")


def render_food_analytics(selected, fields):
    if selected.empty or "food_category" not in selected:
        return
    with st.expander("Food categories and ingredient patterns"):
        counts = selected.groupby("food_category")["recipe_code"].nunique().rename_axis("Group").reset_index(name="Recipes")
        if not counts.empty:
            analytics_bar_chart(counts, "Group", "Recipes", "Food categories", count=True)
        else:
            st.caption("No food categories are documented for the selected recipes.")
        summary = food_intelligence_summary(selected, ingredient_audit())
        frequently = summary["ingredients"].head(12)
        if not frequently.empty:
            analytics_bar_chart(frequently, "food_name", "Records", "Most frequent ingredient records", count=True)
            st.caption("Repeated source ingredient rows are retained. These bars count records, so a recipe can contribute more than one.")
        usable_fields = [field for field in fields if field in selected and
                         field in ("energy_kcal", "protein_g", "iron_mg", "calories_per_serving", "protein_per_serving_g", "iron_per_serving_mg")]
        if usable_fields:
            compare = st.selectbox("Nutrient by food category", usable_fields, format_func=fields.get)
            group = "food_category"
            groups = selected.dropna(subset=[compare]).groupby(group)[compare].agg(["mean", "median", "count"]).reset_index()
            if not groups.empty:
                for measure in ("mean", "median"):
                    analytics_bar_chart(groups, group, measure, f"{measure.title()} {fields[compare]}", extra_tooltip="count")
                st.caption("The mean and median summarize valid recipe values on the selected basis. Hover for the number of observations.")
            else:
                st.info("No usable values for this comparison.")


def render_food_quality(selected):
    if selected.empty:
        return
    with st.expander("Serving information coverage"):
        serving = recipe_serving_records(selected.recipe_code)
        missing = pd.DataFrame({"Field": ["Recipe serving count", "Units per serving", "Named serving unit"],
                                "Recipes": serving.isna().sum().tolist()})
        analytics_bar_chart(missing, "Field", "Recipes", "Missing serving information", count=True)
        st.caption("A recipe can be missing more than one field.")


def analytics_filters(basis_options):
    state = st.session_state
    applied_key = "analytics_applied_filters"
    diet_key, basis_key = "contextual_analytics_diet", "analytics_draft_basis"
    range_key, low_key, high_key = "analytics_range_enabled", "analytics_draft_min", "analytics_draft_max"
    defaults = ("All Recipes", basis_options[0], False, 0.0, 1000.0)
    widget_keys = (diet_key, basis_key, range_key, low_key, high_key)

    def reset():
        state[applied_key] = defaults
        for key, value in zip(widget_keys, defaults):
            state[key] = value

    def change_basis():
        # Start a fresh range for the new basis without changing applied results.
        for key, value in zip((range_key, low_key, high_key), defaults[2:]):
            state[key] = value

    if state.get(applied_key, defaults)[1] not in basis_options or state.get(basis_key, defaults[1]) not in basis_options:
        reset()
    applied = state.setdefault(applied_key, defaults)
    for key, value in zip(widget_keys, applied):
        state.setdefault(key, value)
    with st.container(border=True):
        st.subheader("Analytics filters")
        left, right = st.columns(2)
        left.selectbox("Analytics dietary preference", PUBLIC_DIET_OPTIONS, key=diet_key)
        right.selectbox("Measurement basis", basis_options, key=basis_key, on_change=change_basis)
        enabled = st.checkbox("Filter charts and rankings by energy range", key=range_key)
        unit = "kcal / 100 g" if state[basis_key] == "Per 100 g" else "kcal / named serving unit"
        low_box, high_box = st.columns(2)
        low_box.number_input(f"Analytics minimum ({unit})", key=low_key, step=10., disabled=not enabled)
        high_box.number_input(f"Analytics maximum ({unit})", key=high_key, step=10., disabled=not enabled)
        draft = tuple(state[key] for key in widget_keys)
        apply_button, reset_button = st.columns(2)
        if apply_button.button("Apply Filters", type="primary"):
            low, high = draft[3:]
            if enabled and (not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (low, high)) or not 0 <= low <= high):
                compact_alert("Please check the energy range", "Enter finite values with 0 ≤ minimum ≤ maximum.")
            else:
                state[applied_key] = applied = draft
        reset_button.button("Reset Filters", on_click=reset)
        if draft[:3] != applied[:3] or (enabled and draft[3:] != applied[3:]):
            st.caption("Unapplied changes. Charts still use the last applied filters.")
        st.caption("Energy bounds apply only to descriptive charts and rankings. Recommendations use the applied dietary preference and the saved assessment.")
    return applied


ANALYTICS_TABS = ("Overview", "Distributions", "Dietary categories", "Relationships",
                  "Rankings", "Data quality", "Recommendations")


def analytics_page():
    st.header("Nutrition Analytics")
    with st.chat_message("assistant", avatar=":material/eco:"):
        st.write("Let's explore the recipe dataset. These are calculated recipe values, not food intake or measured health outcomes. You don't need a health assessment to explore the data.")
    refresh = st.button("Load / refresh MySQL analytics", type="primary")
    if refresh or not any(key in st.session_state for key in ("analytics_snapshot", "analytics_error")):
        connection = None
        try:
            connection = get_connection()
            with st.spinner("Reading recipe analytics from MySQL"):
                snapshot = load_mysql_analytics(connection)
            st.session_state["analytics_snapshot"] = snapshot
            st.session_state.pop("analytics_error", None)
        except Exception as error:
            log_failure("analytics", error)
            st.session_state.pop("analytics_snapshot", None)
            st.session_state["analytics_error"] = True
        finally:
            if connection is not None:
                connection.close()
    if st.session_state.get("analytics_error"):
        compact_alert("Unable to load analytics", "The recipe database could not be read or validated. Please try again or ask the administrator to check its connection, permissions and recipe data.")
    snapshot = st.session_state.get("analytics_snapshot")
    if snapshot is None:
        st.info("Choose Load / refresh to read the existing MySQL recipe tables. No account records are read and no database records are changed.")
        return
    records, screened = snapshot["records"], snapshot["screened"]
    mass_fields = {field: label for field, label in PER_100_G.items() if field in records}
    basis_options = (["Per 100 g"] if "energy_kcal" in mass_fields else []) + ["Per serving unit"]
    dietary, basis, enabled, low, high = analytics_filters(basis_options)
    fields = mass_fields if basis == "Per 100 g" else NUTRIENTS
    energy_field = "energy_kcal" if basis == "Per 100 g" else "calories_per_serving"
    selected = filter_by_diet(records, dietary)
    ranked_pool = filter_by_diet(screened, dietary)
    if enabled:
        selected = selected[selected[energy_field].between(low, high)]
        ranked_pool = ranked_pool[ranked_pool[energy_field].between(low, high)]
    energy_label = "kcal / 100 g" if basis == "Per 100 g" else "kcal / named serving unit"
    applied_range = f"{low:,.2f} to {high:,.2f} {energy_label}" if enabled else "Any energy"
    st.caption(f"Applied filters · {dietary} · {basis} · {applied_range} · {len(selected):,} matching recipes")
    if selected.empty:
        st.info("No recipes match the applied descriptive filters. Adjust the filters or reset them.")
    with st.container(key="analytics_tabs"):
        tabs = st.tabs(ANALYTICS_TABS)
    with tabs[0]:
        st.subheader("Overall dataset · before filters")
        first = st.container(key="analytics_kpis").columns(4)
        first[0].metric("Total recipe identifiers", count_text(snapshot["total_recipes"]))
        first[1].metric("Usable energy, protein and iron", count_text(snapshot["usable_recipes"]))
        first[2].metric("Passed recommendation screening", count_text(len(screened)))
        first[3].metric("Ingredient records", count_text(snapshot.get("ingredient_count")))
        screening, categories = st.columns(2)
        with screening:
            screening_breakdown(snapshot)
        with categories:
            dietary_counts_chart(records, "Overall dietary category counts")
            st.caption(f"{len(records):,} unambiguous recipe identifiers form the denominator. "
                       f"{snapshot['total_recipes']-len(records):,} distinct identifiers were quarantined; "
                       f"{snapshot['missing_id_rows']:,} joined rows lack an identifier. "
                       "Undetermined compatibility reflects gaps or contradictions in ingredient evidence.")
        st.subheader(f"Filtered statistics · {basis}")
        energy = selected[energy_field].dropna() if energy_field in selected else pd.Series(dtype=float)
        summary = st.columns(4)
        summary[0].metric("Matching recipes", count_text(len(selected)))
        summary[1].metric("Valid energy observations", count_text(len(energy)))
        summary[2].metric("Filtered average energy", fmt(energy.mean(), "kcal"))
        summary[3].metric("Filtered median energy", fmt(energy.median(), "kcal"))
        st.caption("Filtered statistics and descriptive charts use the same recipe selection and measurement basis. Recommendation eligibility uses the screening and dietary rules separately.")

    with tabs[1]:
        st.subheader("Nutrient distributions")
        field = st.selectbox("Nutrient distribution", list(fields), format_func=fields.get)
        label = fields[field]
        analytics_histogram(selected, field, label)
        with st.container(border=True):
            values = selected[[field]].dropna()
            if not values.empty:
                st.vega_lite_chart({"height": 105, "title": f"{label} - box plot", "data": {"values": values.to_dict("records")},
                    "mark": {"type": "boxplot", "extent": 1.5, "color": nutrient_colour(field),
                             "size": 24, "median": {"color": "#111827", "size": 3},
                             "outliers": {"filled": True, "color": "#BE123C", "size": 34}},
                    "encoding": {"x": {"field": field, "type": "quantitative", "title": label}}}, width="stretch")
        st.caption("Histograms count recipes in each range. Boxes show the middle half and median. Points beyond the whiskers are potential outliers and remain in the analysis.")
        with st.expander("Descriptive statistics and calculation details"):
            analytics_table(descriptive_statistics(selected, fields))
            st.write("Values are summarized independently for each nutrient. Missing and invalid values are omitted. Standard deviation is the sample statistic and requires at least two usable recipes.")


    with tabs[2]:
        st.subheader("Dietary category analysis")
        with st.container(border=True):
            dietary_counts_chart(selected, "Filtered dietary category counts")
        group_field = st.selectbox("Nutrient to compare across dietary categories", list(fields), format_func=fields.get)
        grouped = selected.loc[selected.dietary_status.isin(("Vegetarian", "Contains Egg", "Non-Vegetarian")),
                               ["dietary_status", group_field]].dropna().assign(
                                   dietary_status=lambda data: data.dietary_status.map(public_food_label))
        if not grouped.empty:
            with st.container(border=True):
                st.vega_lite_chart({"height": 300, "title": f"{fields[group_field]} - category box plot", "data": {"values": grouped.to_dict("records")},
                    "mark": {"type": "boxplot", "extent": 1.5, "size": 26,
                             "median": {"color": "#111827", "size": 3},
                             "outliers": {"filled": True, "stroke": "#111827", "size": 35}},
                    "encoding": {"x": {"field": "dietary_status", "type": "nominal", "title": "Dietary category"},
                                 "y": {"field": group_field, "type": "quantitative", "title": fields[group_field]},
                                 "color": diet_color("dietary_status", grouped.dietary_status)}}, width="stretch")
            summary = grouped.groupby("dietary_status")[group_field].agg(["count", "mean", "median", "min", "max"]).reset_index()
            statistic = st.radio("Category summary", ["median", "mean"], horizontal=True)
            benchmark = grouped[group_field].agg(statistic)
            bar = {"mark": "bar", "encoding": {
                "x": {"field": statistic, "type": "quantitative", "title": fields[group_field]},
                "y": {"field": "dietary_status", "type": "nominal", "title": "Dietary category"},
                "color": diet_color("dietary_status", grouped.dietary_status),
                "tooltip": [{"field": "dietary_status"}, {"field": statistic, "format": ".2f"},
                            {"field": "count", "title": "Valid recipes", "format": ",d"}]}}
            with st.container(border=True):
                st.vega_lite_chart({"title": f"{statistic.title()} by category · {fields[group_field]}",
                    "data": {"values": summary.to_dict("records")},
                    "layer": [bar, reference_layer(benchmark, f"Overall filtered {statistic}")]},
                    width="stretch", height=max(175, len(summary)*36 + 50))
                st.caption(f"Dashed line: {statistic} across supported groups of {benchmark:,.2f} for {fields[group_field]}, "
                           f"using {len(grouped):,} valid recipes. This is a statistical benchmark.")
            st.caption("The box spans the first to third quartile. Its middle line is the median, and points beyond the whiskers are potential outliers.")
            high, low = summary.loc[summary[statistic].idxmax()], summary.loc[summary[statistic].idxmin()]
            if high[statistic] != low[statistic]:
                st.caption(f"{high.dietary_status} has the highest {statistic} ({fmt(high[statistic])}, n={high['count']:,}) and "
                           f"{low.dietary_status} the lowest ({fmt(low[statistic])}, n={low['count']:,}) in this selection.")
            else:
                st.caption(f"The selected categories share the same reported {statistic} ({fmt(high[statistic])}).")
            with st.expander("Valid sample counts and category statistics"):
                analytics_table(summary)
        else:
            st.info("No usable values for this nutrient in the selected categories.")
        st.caption("Dietary labels summarize ingredient evidence. They do not establish allergy safety.")


        render_food_analytics(selected, fields)

    with tabs[3]:
        st.subheader("Nutrient relationships")
        options = list(fields)
        axis_x, axis_y = st.columns(2)
        x_field = axis_x.selectbox("Horizontal nutrient", options, index=options.index(energy_field) if energy_field in options else 0, key="analytics_x_" + basis, format_func=fields.get)
        y_field = axis_y.selectbox("Vertical nutrient", options, index=min(1, len(options)-1), key="analytics_y_" + basis, format_func=fields.get)
        pair_columns = list(dict.fromkeys([x_field, y_field]))
        scatter = selected.dropna(subset=pair_columns)
        with st.container(border=True):
            st.markdown("**Nutrient relationships - scatter plot**")
            if not scatter.empty:
                st.vega_lite_chart({"height": 300, "data": {"values": scatter[["recipe_code", "recipe_name", "dietary_status", *pair_columns]].assign(dietary_status=lambda data: data.dietary_status.map(dietary_chart_label)).to_dict("records")},
                    "mark": {"type": "point", "filled": True, "opacity": .66, "size": 68},
                    "encoding": {"x": {"field": x_field, "type": "quantitative", "title": fields[x_field]},
                                 "y": {"field": y_field, "type": "quantitative", "title": fields[y_field]},
                                 "color": diet_color("dietary_status", scatter.dietary_status.map(dietary_chart_label)),
                                 "shape": {"field": "dietary_status", "type": "nominal", "title": "Dietary category"},
                                 "tooltip": [{"field": "recipe_name"}, {"field": "recipe_code"},
                                             *[{"field": key, "type": "quantitative", "title": fields[key], "format": ".2f"} for key in pair_columns]]}}, width="stretch")
            else:
                st.info("No paired observations for the selected nutrients.")
            st.caption(f"{len(scatter):,} paired recipes. {len(selected)-len(scatter):,} omitted because one or both values are unavailable. Correlation describes association; it cannot establish cause.")
            correlation = nutrient_correlations(selected, fields)
            pair = correlation.loc[(correlation["X"] == fields[x_field]) & (correlation["Y"] == fields[y_field])].iloc[0]
            coefficient = pair["Correlation"]
            if x_field == y_field:
                st.caption("Choose different nutrients to examine their relationship.")
            elif pd.isna(coefficient):
                st.caption("Pearson correlation is unavailable for too few paired observations or a constant nutrient.")
            else:
                direction = "positive" if coefficient > 0 else "negative" if coefficient < 0 else "zero"
                detail = " A value close to zero indicates little linear association." if abs(coefficient) < .3 else ""
                st.caption(f"Pearson r = {fmt(coefficient)} ({direction}), using {int(pair['Paired recipes']):,} paired recipes.{detail}")
        defined = correlation.dropna(subset=["Correlation"])
        with st.container(border=True):
            st.subheader("Pearson correlation - heatmap")
            if defined.empty:
                st.info("No correlation coefficients are available for this selection.")
            else:
                heatmap = defined.assign(
                    Horizontal=defined.X.str.split(" (", regex=False).str[0],
                    Vertical=defined.Y.str.split(" (", regex=False).str[0]
                )
                st.vega_lite_chart({
                    "height": max(225, 35 * len(fields)),
                    "data": {"values": heatmap.to_dict("records")},
                    "encoding": {
                        "x": {"field": "Horizontal", "type": "nominal", "title": None,
                              "axis": {"labelAngle": -40, "labelLimit": 120}},
                        "y": {"field": "Vertical", "type": "nominal", "title": None,
                              "axis": {"labelLimit": 135}},
                    },
                    "layer": [
                        {"mark": "rect", "encoding": {
                            "color": {"field": "Correlation", "type": "quantitative", "title": "Pearson r",
                                      "scale": {"domain": [-1, 0, 1],
                                                "range": ["#991B1B", "#F8FAFC", "#1E40AF"]}},
                            "tooltip": [{"field": "X"}, {"field": "Y"}, {"field": "Correlation", "format": ".2f"},
                                        {"field": "Paired recipes"}, {"field": "Omitted recipes"}]}},
                        {"mark": {"type": "text", "fontSize": 11, "fontWeight": "bold"}, "encoding": {
                            "text": {"field": "Correlation", "type": "quantitative", "format": ".2f"},
                            "color": {"condition": {"test": "abs(datum.Correlation) >= 0.70", "value": "#fff"},
                                      "value": "#0F172A"}}},
                    ],
                }, width="stretch")
                st.caption(f"{basis}. Red indicates negative correlation, blue indicates positive, and light cells indicate values near zero.")
        with st.expander("Correlation sample sizes"):
            analytics_table(correlation)
            st.caption("Blank coefficients mean fewer than two paired values or a constant series.")


    with tabs[4]:
        st.subheader("Nutrient density and top recipes")
        rank_choices = fields | {"protein_density_g_per_100_kcal": "Protein density (g / 100 kcal)"}
        rank_field = st.selectbox("Rank recipes by", list(rank_choices), format_func=rank_choices.get)
        order, size = st.columns(2)
        direction = order.selectbox("Ranking direction", ["Highest", "Lowest"])
        limit = size.selectbox("Recipes to show", [5, 10, 15], index=1)
        ranking = nutrient_ranking(ranked_pool, rank_field, limit, lowest=direction == "Lowest")
        if ranking.empty:
            st.info("No screened recipes have a reliable value for this ranking.")
        else:
            recipe_bars(ranking, rank_field, rank_choices[rank_field])
            st.caption(f"Showing {len(ranking):,} of {ranked_pool[rank_field].notna().sum():,} screened recipes with available values. "
                       f"{ranking.iloc[0].recipe_name} leads this {direction.lower()} ranking at {fmt(ranking.iloc[0][rank_field])}.")
            with st.expander("Ranked recipe values"):
                analytics_table(ranking.rename(columns={rank_field: rank_choices[rank_field]}))
        st.caption("Rankings use screened recipes. Protein density divides grams of protein by positive energy on the same serving basis and scales the result to 100 kcal. It describes a ratio, not overall diet quality.")


    with tabs[5]:
        st.subheader("Data quality")
        quality = snapshot["quality"].loc[snapshot["quality"]["Nutrient"].isin(fields.values())]
        issue_counts = quality.melt(id_vars="Nutrient", value_vars=["Usable", "Missing", "Invalid"],
                                    var_name="Issue", value_name="Recipes")
        with st.container(border=True):
            if not issue_counts.empty:
                issue_counts["Share (%)"] = issue_counts["Recipes"] / len(records) * 100 if len(records) else None
                st.vega_lite_chart({"title": f"Nutrient availability - {basis}", "height": max(190, 31 * len(quality)),
                    "data": {"values": issue_counts.to_dict("records")}, "mark": "bar",
                    "encoding": {"x": {"field": "Recipes", "type": "quantitative"},
                                 "y": {"field": "Nutrient", "type": "nominal", "axis": {"labelLimit": 235}},
                                 "color": {"field": "Issue", "type": "nominal", "legend": {"orient": "bottom"},
                                           "scale": {"domain": ["Usable", "Missing", "Invalid"],
                                                     "range": ["#15803D", "#B45309", "#DC2626"]}},
                                 "tooltip": [{"field": "Nutrient"}, {"field": "Issue"}, {"field": "Recipes", "format": ",d"}, {"field": "Share (%)", "format": ".2f"}]}}, width="stretch")
        with st.container(border=True):
            screening_breakdown(snapshot)
            st.caption("Missing or invalid source values reduce the number of reliable comparisons. Missing values are kept unavailable.")
        with st.expander("Potential outliers after filters"):
            outliers = []
            for nutrient, nutrient_label in fields.items():
                amounts = selected[nutrient].dropna()
                q1, q3 = amounts.quantile([.25, .75])
                spread = 1.5 * (q3 - q1)
                count = int((~amounts.between(q1 - spread, q3 + spread)).sum()) if len(amounts) >= 4 else None
                outliers.append({"Nutrient": nutrient_label, "Usable recipes": len(amounts), "Potential outliers": count})
            analytics_table(pd.DataFrame(outliers))
            st.caption("The 1.5 × IQR rule flags values for review. Counts are shown with at least four usable recipes.")
        with st.expander("Data quality and missing-data percentages", expanded=True):
            st.caption("Each row measures coverage on its labeled basis. Per-100-g values never fill missing named-serving values.")
            analytics_table(snapshot["quality"])
            st.write(f"Duplicate normalized recipe identifiers quarantined: {len(snapshot['duplicate_ids']):,}. Missing-ID rows: {snapshot['missing_id_rows']:,}. Nutrient rows without a recipe-master match: {snapshot['orphan_nutrients']:,}.")
            uncategorized = records.loc[records.food_category.isna(), "recipe_code"].nunique()
            st.write(f"Food category coverage: {len(records) - uncategorized:,} of {len(records):,} recipes. "
                     f"{uncategorized:,} remain available under All food categories without a public label.")
            uncertain = int(records.dietary_status.eq("Needs Review").sum())
            share = uncertain / len(records) if len(records) else 0
            st.write(f"Compatibility undetermined: {uncertain:,} recipes ({share:.2%} of the snapshot).")
            for table, duplicates in snapshot["duplicate_sources"].items():
                st.caption(f"{table}: {len(duplicates):,} duplicate identifier groups reported by SQL.")
                if duplicates:
                    analytics_table(pd.DataFrame(duplicates))
            if snapshot["duplicate_ids"]:
                st.text("Quarantined normalized identifiers: " + ", ".join(snapshot["duplicate_ids"]))
            st.caption("Quality percentages cover the unfiltered, unambiguous-ID snapshot. Missing means SQL NULL; invalid means nonnumeric, infinite, negative, or zero energy. Coverage is usable / snapshot recipes × 100. Valid zero protein/iron/calcium remains zero. Duplicate groups are excluded entirely, never silently averaged.")

        render_food_quality(selected)

    with tabs[6]:
        st.subheader("Recommendation analytics")
        funnel = pd.DataFrame(
            {"Stage": ["Recipe IDs", "Passed screening", "Eligible for selected diet"],
             "Recipes": [snapshot["total_recipes"], len(screened), len(filter_by_diet(screened, dietary))]}
        )
        analytics_bar_chart(funnel, "Stage", "Recipes", "Recipe screening funnel", order=funnel.Stage.tolist(), count=True)
        st.caption("Screening exclusions include missing nutrient rows, duplicate identifiers and existing plausibility or reference checks. Dietary eligibility is counted after screening.")
        assessment = st.session_state.get("assessment")
        if assessment is None:
            st.info("Dataset analytics works without a profile. Submit a health assessment on My Health & Nutrition to see personalized score distributions.")
        else:
            report = recommendation_analytics(snapshot, assessment, dietary)
            columns = st.columns(4)
            for column, key, label in zip(columns, ("evaluated", "excluded", "eligible"), ("Recipe identifiers evaluated", "Excluded before scoring", "Eligible after dietary filter")):
                column.metric(label, count_text(report[key]))
            columns[3].metric("Recipes scored", count_text(len(report["scored"])))
            st.caption("Uses the saved submitted profile and analytics dietary choice. The optional energy-range filter applies to descriptive charts/rankings, not to this unchanged recommendation process. Excluded includes missing, duplicate and canonical screening failures.")
            if len(report["scored"]) >= 2:
                analytics_histogram(report["scored"], "personalized_score", "Nutritional match score (0–100)")
            if not report["top"].empty:
                recipe_bars(report["top"], "personalized_score", "Selected recipe match scores (0–100)")
                render_recipe_contribution(report["top"], assessment)
            else:
                st.info("No screened recommendations match the selected diet.")
            st.caption("Bars count eligible recipes by nutritional match score. Scores are application heuristics: energy 40.00%, protein 35.00%, iron 25.00%, compared with 30.00% of daily targets. They are not clinical ratings or complete-meal guarantees.")
            for _, recipe in report["top"].head(3).iterrows():
                with st.expander(str(recipe["recipe_name"]) + " | " + fmt(recipe["personalized_score"]) + " / 100.00"):
                    st.write(recipe_explanation(recipe, assessment))
            st.caption("Top explanations use the existing deterministic variety selection: a repeated-name penalty of at most 6.00 points changes selection order, not the displayed nutritional match score.")
        with st.expander("Compare two or three screened recipes"):
            options = ranked_pool.recipe_code.tolist()
            names = ranked_pool.set_index("recipe_code").recipe_name.to_dict()
            choices = st.multiselect("Recipes to compare", options, format_func=lambda code: f"{code} | {names[code]}", max_selections=3)
            if len(choices) >= 2:
                comparison = ranked_pool[ranked_pool.recipe_code.isin(choices)][["recipe_code", "recipe_name", "servings_unit", *NUTRIENTS]]
                analytics_table(comparison.rename(columns=NUTRIENTS))
            else:
                st.caption("Choose two or three recipes. Amounts are per named serving unit, not equal weights; missing calcium remains blank.")



def about_page():
    with st.container(key="about_panel"):
        about_contents()


def about_contents():
    st.html('<header class="about-heading"><h2>About NutriPath</h2>'
            '<p>Explore Indian recipes and understand your estimated nutrient needs.</p></header>')
    summary = st.container(key="about_summary").columns(4)
    for column, (label, value) in zip(summary, (
        ("Recipe identifiers", "1,014"), ("Ingredient records", "10,271"),
        ("Analytics sections", len(ANALYTICS_TABS)), ("Indian nutrient references", "ICMR-NIN 2020"),
    )):
        column.metric(label, value)
    st.warning("For general nutrition education. NutriPath cannot diagnose a condition or replace a nutrition professional.",
               icon=":material/info:")

    sections = [
        ("Where do the Indian recipes come from?", "The Indian Nutrient Databank, or INDB, provides calculated nutrition information for 1,014 Indian recipes. Its researchers used two cooking manuals and online recipe sources. We preserve their collection rather than replace it with foreign recipes.", "Sources: Khanna et al., The Art & Science of Cooking, fifth edition (2007); Raina et al., Basic Food Preparation, fourth edition (2011); online links in recipe_links.xlsx. Indian composition sources include Longvah et al., IFCT 2017, and Nutritive Value of Indian Foods (2004)."),
        ("Why are UK and US sources mentioned?", "Some ingredients were missing from the primary Indian composition tables. Researchers used UK and US ingredient records to fill those research needs. These are ingredient nutrient references, not foreign recipe collections.", "The archive contains 144 UK CoFID and 54 US/USDA ingredient-composition entries. Recipe code connects names, nutrients and ingredients. Ingredient food_code connects to composition records. The missing NIN_fct.xlsx prevents a complete independent source-level audit."),
        ("How are recipe nutrients worked out?", "Researchers combine ingredient quantities with food-composition data, then calculate values for each recipe. Some nutrients also use cooking-retention factors. NutriPath keeps the supplied results; it doesn't invent missing nutrient values.", "The research code converts ingredient amounts to grams, computes amount_g * nutrient_per_100g / 100 and sums ingredient contributions. Per-100-g values divide recipe totals by ingredient grams / 100. USDA Release 6 retention factors apply to selected micronutrients. The code contains adjusted and unadjusted processing paths."),
        ("What does one serving mean here?", "A serving unit is the name used in the dataset, such as a cup, bowl or triangle. One unit is not necessarily a complete meal. Always read the unit shown on the recipe card.", "unit_serving_* values divide whole-recipe nutrients by no_of_servings and then size_of_servings. Per-100-g values are a separate basis. Missing serving-unit calcium is never replaced with per-100-g calcium."),
        ("Where do my daily references come from?", "We use the project's existing ICMR-NIN 2020 adult nutrient references. Your daily calorie estimate comes from an international formula using body measurements and activity. These numbers are guides, not a record of intake or a diagnosis.", "The existing Mifflin-St Jeor equation and conventional activity factors estimate resting/daily energy. The FSSAI-published ICMR-NIN summary labels the selected nutrients as RDA and work-category fibre as AI. Fibre is not assigned because a validated activity mapping is unavailable. Pregnancy, lactation and specialized medical nutrition are outside scope."),
        ("How do dietary labels and recipe matches work?", "We check the original ingredient wording, standardized descriptions and recipe name. Recipes with insufficient evidence stay available under All Recipes and receive no unsupported dietary label. Dairy-Based identifies dishes where dairy helps define the preparation. Personalized matches compare selected nutrients with your saved assessment and dietary choice; a high score is not a promise that a recipe is healthier for everyone.", "Screening precedes dietary filtering and scoring. Energy closeness weighs 40.00%, protein 35.00% and iron 25.00%, using illustrative targets of 30.00% of daily values. Deterministic name-similarity selection uses at most a 6.00-point priority penalty. These are fixed rules, not a trained ML model."),
        ("What can NutriPath not determine?", "I can't diagnose a deficiency, certify allergy safety, know what you have eaten or give medical nutrition advice. Some ingredient origins and nutrient values are uncertain, and the cards explain that uncertainty.", "The research archive lacks NIN_fct.xlsx; 82 recipes lack serving data. The current plausibility screening retains 898 recipes and flags 116. A provisional 20.00% macro-energy tolerance is NutriPath QA, not laboratory validation. Original ingredient duplicates remain preserved for review.")
    ]
    for group, entries in (
        (":material/database: Data sources", sections[:2]),
        (":material/calculate: Calculation and screening methods", sections[2:6]),
        (":material/info: Limitations", sections[6:]),
    ):
        with st.container(border=True):
            st.subheader(group)
            for title, friendly, detail in entries:
                with st.expander(title):
                    st.write(friendly)
                    st.caption("Research detail: " + detail)
    st.subheader("References")
    st.markdown("[ICMR-NIN summary published by FSSAI](https://www.fssai.gov.in/upload/advisories/2022/03/62414c50d2342Direction_RDA_03_02_2022.pdf) | [UK CoFID](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid) | [USDA FoodData Central](https://fdc.nal.usda.gov/) | [USDA retention factors](https://agdatacommons.nal.usda.gov/articles/dataset/USDA_Table_of_Nutrient_Retention_Factors_Release_6_2007_/24660888)")
    st.caption("The original ZIP and project README preserve the detailed citations and recipe links.")


def login_submission():
    login, password = st.session_state.get("_login_id", ""), st.session_state.get("_login_password", "")
    st.session_state["_login_password"] = ""
    st.session_state.pop("login_error", None)
    try:
        identity = authenticate(login, password)
        if identity is None:
            st.session_state["login_error"] = ("Unable to log in", "We couldn't sign you in. Check your email or username and password, or try again later if you've made several attempts.")
        else:
            start_session(st.session_state, identity)
    except AccountStorageUnavailable as error:
        st.session_state["login_error"] = ("Unable to log in", account_error_message(error))
    except Exception as error:
        log_failure("login", error)
        st.session_state["login_error"] = ("Unable to log in", "We could not complete sign-in. Please try again later or contact the administrator.")


def registration_submission():
    fields = [st.session_state.get(key, "") for key in ("_register_name", "_register_id", "_register_password", "_register_confirmation")]
    st.session_state["_register_password"] = ""
    st.session_state["_register_confirmation"] = ""
    st.session_state.pop("registration_error", None)
    try:
        identity = register_account(*fields)
        start_session(st.session_state, identity)
    except DuplicateAccount:
        st.session_state["registration_error"] = ("Unable to create account", "An account with that email or username already exists. Try logging in instead.")
    except AccountStorageUnavailable as error:
        st.session_state["registration_error"] = ("Unable to create account", account_error_message(error))
    except ValueError as error:
        st.session_state["registration_error"] = ("Please check your account details", registration_validation_message(error))
    except Exception as error:
        log_failure("registration", error)
        st.session_state["registration_error"] = ("Unable to create account", "We could not complete registration. Please try again later or contact the administrator.")


def welcome_page():
    botanical = Path(__file__).with_name("assets").joinpath("botanical-login.svg").read_bytes()
    background = b64encode(botanical).decode("ascii")
    st.html(f"""<style>
        [data-testid="stAppViewContainer"] {{
            background-color:#F5F7F0;
            background-image:url("data:image/svg+xml;base64,{background}");
            background-position:center top;
            background-repeat:repeat;
            background-size:clamp(400px,55vw,550px) auto;
        }}
        .st-key-auth_panel [role="tab"][aria-selected="true"] {{color:#155E4B;font-weight:700}}
        .st-key-auth_panel [role="tab"]:focus-visible {{outline:2px solid #155E4B;outline-offset:2px}}
    </style>""")
    with st.container(key="welcome_intro"):
        st.header("Welcome to NutriPath")
        st.write("Estimate your daily nutrition needs and find Indian recipes that fit your dietary preferences.")
    with st.container(horizontal_alignment="center"):
        with st.container(key="auth_panel", width=500, border=True):
            login_tab, register_tab = st.tabs(["Log in", "Create account"])
            with login_tab, st.form("login"):
                st.text_input("Email or username", key="_login_id", max_chars=254)
                st.text_input("Password", type="password", key="_login_password", max_chars=128)
                if "login_error" in st.session_state:
                    compact_alert(*st.session_state["login_error"])
                st.form_submit_button("Log in", type="primary", on_click=login_submission, width="stretch")
            with register_tab, st.form("registration"):
                st.text_input("Display name", key="_register_name", max_chars=80)
                st.text_input("Email or username", key="_register_id", max_chars=254)
                st.text_input("Password", type="password", key="_register_password", max_chars=128, help="Use 15-128 characters. Spaces are welcome.")
                st.text_input("Confirm password", type="password", key="_register_confirmation", max_chars=128)
                if "registration_error" in st.session_state:
                    compact_alert(*st.session_state["registration_error"])
                st.form_submit_button("Create my account", type="primary", on_click=registration_submission, width="stretch")
            st.caption("Your assessment stays in your signed-in session; it is not saved as permanent health history. General adult nutrition education, not medical advice.")


for legacy_key in ("auth_error",):
    st.session_state.pop(legacy_key, None)
for notice_key in ("assessment_error", "login_error", "registration_error", "recipe_error"):
    notice = st.session_state.get(notice_key)
    if notice is not None and (not isinstance(notice, (tuple, list)) or len(notice) != 2):
        st.session_state.pop(notice_key, None)

identity = current_identity(st.session_state)
if identity is None:
    st.set_page_config(initial_sidebar_state="collapsed")
    for private_key in ("assessment", "assessment_revision", "profile_draft", "recipe_preferences", "recipe_results"):
        st.session_state.pop(private_key, None)
    st.navigation([st.Page(welcome_page, title="Welcome to NutriPath", default=True)], position="hidden").run()
    st.stop()
name_column, logout_column = st.columns([4, 1])
name_column.text("Signed in as " + identity["display_name"])
logout_column.button("Log out", on_click=end_session, args=(st.session_state,))


# Adapt saved sessions without recalculating existing BMI or energy results.
if st.session_state.get("assessment") and st.session_state["assessment"].get("fibre_reference_policy") != "unavailable_without_work_category":
    import copy
    st.session_state["assessment"] = mark_fibre_unavailable(copy.deepcopy(st.session_state["assessment"]))
for obsolete_key in ("comparison_pool", "comparison_selection", "_comparison_codes"):
    st.session_state.pop(obsolete_key, None)
if st.session_state.get("assessment"):
    st.session_state["assessment"]["profile"].pop("dietary_preference", None)
preferences = st.session_state.get("recipe_preferences", {})
for obsolete_key in ("source", "search"):
    preferences.pop(obsolete_key, None)

PAGE_OBJECTS = [
    st.Page(profile_page, title=PAGES[0], url_path="assessment", default=True),
    st.Page(recipes_page, title=PAGES[1], url_path="recipes"),
    st.Page(analytics_page, title=PAGES[2], url_path="analytics"),
    st.Page(about_page, title=PAGES[3], url_path="about"),
]
selected_page = st.navigation(PAGE_OBJECTS, position="hidden")
if st.session_state.pop("just_signed_in", False):
    st.switch_page(PAGE_OBJECTS[0])
page_index = next(index for index, page in enumerate(PAGE_OBJECTS) if page.url_path == selected_page.url_path)
show_health_sidebar = page_index == 0
entering_health = show_health_sidebar and st.session_state.get("page") != PAGES[0]
st.session_state["page"] = PAGES[page_index]
st.set_page_config(initial_sidebar_state="expanded" if show_health_sidebar else "collapsed")
if show_health_sidebar:
    st.html('<span id="health-sidebar-enabled" hidden></span>')
if entering_health:
    # The browser's saved sidebar preference takes precedence over page config.
    # Use the native control once on entry, without triggering a Streamlit rerun.
    st.html("""<script>
      (() => {
        const view = document.querySelector('[data-testid="stAppViewContainer"]');
        if (!view) return;
        const sync = () => {
          if (!view.querySelector('#health-sidebar-enabled')) return;
          const expand = view.querySelector('[data-testid="stExpandSidebarButton"][aria-expanded="false"]');
          const collapse = view.querySelector('[data-testid="stSidebarCollapseButton"] button');
          if (!expand && !collapse) return;
          observer.disconnect();
          if (expand && !collapse) expand.click();
        };
        const observer = new MutationObserver(sync);
        observer.observe(view, {childList: true, subtree: true, attributes: true,
                                attributeFilter: ['aria-expanded']});
        requestAnimationFrame(sync);
        setTimeout(() => observer.disconnect(), 1500);
      })();
    </script>""", unsafe_allow_javascript=True)
if st.session_state.pop("scroll_to_page_top", False):
    # Supported st.html script execution; progressive enhancement only.
    # Walk actual scrollable ancestors instead of depending on internal CSS classes.
    st.html("""<script>
      (() => {
      const scrollAnchor = document.currentScript;
      const scrollToPageTop = () => {
        window.scrollTo({top: 0, left: 0, behavior: "instant"});
        for (let element = scrollAnchor?.parentElement; element; element = element.parentElement) {
          if (element.scrollHeight > element.clientHeight) element.scrollTop = 0;
        }
      };
      requestAnimationFrame(() => requestAnimationFrame(scrollToPageTop));
      })();
    </script>""", unsafe_allow_javascript=True)
with st.container(key="section_navigation", horizontal=True):
    for index, label in enumerate(("Health & Nutrition", "Food & Recipes", "Analytics", "About")):
        if st.button(label, key=f"section_{index}", type="primary" if index == page_index else "secondary"):
            st.session_state["scroll_to_page_top"] = True
            st.switch_page(PAGE_OBJECTS[index])
selected_page.run()
with st.container(key="page_navigation"):
    st.divider()
    previous_column, status_column, next_column = st.columns([1, 1, 1])
    with previous_column:
        if page_index > 0 and st.button("Previous", key="previous_page", width="stretch"):
            st.session_state["scroll_to_page_top"] = True
            st.switch_page(PAGE_OBJECTS[page_index - 1])
    with status_column:
        st.markdown(f"<p style='text-align:center'>Page {page_index + 1} of {len(PAGES)}</p>", unsafe_allow_html=True)
    with next_column:
        label = "Next" if page_index < len(PAGES) - 1 else "Back to Home"
        if st.button(label, key="next_page", width="stretch", type="primary"):
            st.session_state["scroll_to_page_top"] = True
            st.switch_page(PAGE_OBJECTS[page_index + 1] if page_index < len(PAGES) - 1 else PAGE_OBJECTS[0])
