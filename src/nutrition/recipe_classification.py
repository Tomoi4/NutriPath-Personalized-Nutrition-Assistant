"""Conservative dietary labels from original and standardized INDB descriptions."""
from pathlib import Path
from functools import lru_cache
from io import BytesIO
import re
import json
import unicodedata
from urllib.parse import urlsplit
from zipfile import ZipFile
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INGREDIENT_FILE = PROJECT_ROOT / "data" / "processed" / "ingredients.csv"
MEAT = re.compile(r"\b(?:chicken|mutton|meat|keema|fish|prawns?|shrimps?|crabs?|lobster|bacon|ham|salami|sausages?|pork|beef|lamb|goat|duck|turkey|anchov(?:y|ies)|oysters?|sardines?|tuna|pomfret|rohu|surmai|salmon|seafood|lard|tallow)\b", re.I)
EGG = re.compile(r"\beggs?\b|\b(?:omelette|omelet)\b", re.I)
DAIRY = re.compile(r"\b(?:milk|paneer|curd|yogh?urt|cheese|cream|butter|ghee|whey|khoya|mawa|buttermilk)\b", re.I)
UNCERTAIN = re.compile(r"\b(?:gelatin|gelatine|rennet|shortening|stock|broth|fat|mayonnaise)\b", re.I)
ALTERNATIVE = re.compile(r"\b(?:or)\b|/", re.I)
PUBLIC_DIET_OPTIONS = ("All Recipes", "Vegetarian", "Non-Vegetarian", "Eggetarian", "Dairy-Based")
DIET_OPTIONS = (*PUBLIC_DIET_OPTIONS, "All recipes", "Vegetarian + Egg", "Needs Review")
PUBLIC_DIET_LABELS = {"Contains Egg": "Eggetarian", "Needs Review": ""}
FOOD_RULES = (
    ("Bakery products", "Cake", r"\b(?:sandwich cake|cake|muffins?|biscuits?|cookies?)\b"),
    ("Beverages", "Coffee or tea", r"\b(?:coffee|chai|tea|espresso)\b"),
    ("Beverages", "Shake", r"\b(?:milkshakes?|smoothies?|lassi)\b"),
    ("Soups and salads", "Chicken stock", r"\bchicken (?:stock|broth)\b"),
    ("Soups and salads", "Vegetable stock", r"\b(?:vegetable|veggie) (?:stock|broth)\b"),
    ("Soups and salads", "Soup or stock", r"\b(?:soups?|stocks?|broths?|consomme|shorba)\b"),
    ("Chutneys and condiments", "Condiment", r"\b(?:rasam powder|sambar powder|sambhar powder|sauce|chutney|pickle|achar|dressing|dip)\b"),
    ("Curries and gravies", "South Indian vegetable preparation", r"\b(?:avial|aviyal|kootu|kuzhambu|kulambu|pulusu|theeyal)\b"),
    ("Curries and gravies", "Stew", r"\b(?:chicken stew|veg paneer stew|vegetable stew|mutton stew|fish stew)\b"),
    ("Vegetable dishes", "Yogurt preparation", r"\b(?:raita|pachadi)\b"),
    ("Soups and salads", "Rasam", r"\b(?:rasam|charu|saaru)\b"),
    ("Snacks and sandwiches", "Sandwich or toast", r"\b(?:sandwich(?:es)?|toast)\b"),
    ("Breakfast dishes", "Pancake or crepe", r"\b(?:pancakes?|crepes?|chillas?|cheelas?|dosa|dosai)\b"),
    ("Breakfast dishes", "Porridge or cereal", r"\b(?:porridge|oatmeal|daliya|dalia|cornflakes|muesli)\b"),
    ("Rice dishes", "Rice preparation", r"\b(?:rice|biryani|pulao|pilaf|khichdi|pongal|vangi bhat)\b"),
    ("Breads and flatbreads", "Flatbread", r"\b(?:roti|chapati|parathas?|paranthas?|naan|flatbread|bread|poori|puri|bhakri|kulcha)\b"),
    ("Dals and pulses", "Dal or pulses", r"\b(?:dal|dhal|sambar|sambhar|rajma|chole)\b"),
    ("Soups and salads", "Salad", r"\bsalad\b"),
    ("Desserts and sweets", "Dessert", r"\b(?:ice cream|halwa|kheer|payasam|puddings?|jell(?:y|ies)|custard|mousse|souffle|ladoo|laddu|barfi|burfi|jalebi|gulab jamun|fruit cream|shrikhand|rasmalai|rasgulla|kulfi|mishti doi|sandesh|rabri|basundi)\b"),
    ("Beverages", "Juice or other drink", r"\b(?:juice|drink|lemonade|cooler|punch|sharbat)\b"),
    ("Breakfast dishes", "Breakfast dish", r"\b(?:idli|idly|poha|upma|uppuma|uttapam|omelettes?|omelets?|scrambled egg|boiled egg|fried egg)\b"),
    ("Snacks and sandwiches", "Snack", r"\b(?:samosas?|pakoras?|tikkis?|cutlets?|kebabs?|chaat|dhokla|kachori|pattice)\b"),
    ("Curries and gravies", "Curry or gravy", r"\b(?:curry|gravies|gravy|korma|kofta|masala)\b"),
    ("Vegetable dishes", "Vegetable preparation", r"\b(?:sabzi|subzi|sabji|thoran|avial|bhaji|poriyal|vegetables?|bharta|stuffed brinjal)\b"),
)
ADDITIONAL_FOOD_RULES = (
    ("Pasta and savoury baked dishes", r"\b(?:pasta|macaroni|macroni|spaghetti|penne|noodles?|"
     r"chow ?mein|lasagn[ae]|casserole|pizza|shepherd s pie|au gratin|(?:meat|fish|cheese) pie)\b"),
    ("Breads and flatbreads", r"\b(?:bhatura|appam|khakhra|thepla)\b"),
    ("Dals and pulses", r"\b(?:dalma|urad|channa|chana|chickpeas?|black beans|dhansak)\b"),
    ("Breakfast dishes", r"\b(?:poached egg|baked egg|devil(?:ed|led) egg|egg bhujia|egg in a pepper|"
     r"wheat flakes|puffed wheat|handvo)\b"),
    ("Rice dishes", r"\b(?:tahar|kesari bath)\b"),
    ("Soups and salads", r"\bcoleslaw\b"),
    ("Beverages", r"\b(?:thandai|hot cocoa|hot chocolate|egg nog|mintade|infused water|"
     r"saffron milk|jal jeera|(?:lemon(?: and ginger)?|orange|mango|lichi|pineapple|plum) squash)\b"),
    ("Chutneys and condiments", r"\b(?:mayonnaise|ketchup|puree|tadka|baghar|marmalade|"
     r"preserves|jam|murabba|frosting|icing|spice blend|pickled|lemon curd filling)\b"),
    ("Desserts and sweets", r"\b(?:phirni|pavlova|malpua|mal pua|chikki|brittle|candy|"
     r"cheesecake|fruit fool|apricot fool|stewed (?:fruit|apple)|chum chum|rajbogh|"
     r"putharekulu|chhena poda|chenna murki|shahi tukre|nuts ladoos|apple snowballs|"
     r"(?:apple(?: cinnamon| banana)?|lemon meringue|chocolate meringue|date and nut) pie)\b"),
    ("Bakery products", r"\b(?:pastr(?:y|ies)|tarts?|eclairs?|gateau|swiss roll|"
     r"fruit loaf|cream buns|flan|cream puffs|cream horns|choux|cheese straws|"
     r"savoury (?:puffs|cheese horns))\b"),
    ("Snacks and sandwiches", r"\b(?:spring roll|kaathi roll|mathri|namak paras|"
     r"vadas?|bhalla|bonda|sev|papdi|patties|fish fingers?|scotch egg|banana chips|"
     r"cheese balls|muthias|paneer shaslik)\b"),
)
FOOD_CATEGORIES = tuple(dict.fromkeys(
    [rule[0] for rule in FOOD_RULES] + [rule[0] for rule in ADDITIONAL_FOOD_RULES]
    + ["Meat, poultry and seafood dishes"]
))
VEGETABLE_CUE = re.compile(
    r"\b(?:spinach|palak|mushrooms?|potato(?:es)?|aloo|okra|gourds?|bhindi|"
    r"cauliflower|gobi|cabbage|turnips?|radishes|yam|jackfruit|kathal|"
    r"brinjal|bhartha|broccoli|arbi|sarson|saag|methi|peas|capsicum|bittergourd|"
    r"karela|radish(?:es)?|mooli|bathua|beans|tomato(?:es)?|lady s fingers?)\b"
)
GRAVY_STYLE = re.compile(
    r"\b(?:kadhi|dum aloo|shahi paneer|kadhai paneer|paneer lababdar|"
    r"roghan? josh|yakhni|yakhani|do pi[ay]a?za|butter chicken|handi chicken)\b"
)
INDICATOR_RULES = {
    "Dairy": DAIRY, "Egg": EGG,
    "Meat or poultry": re.compile(r"\b(?:chicken|mutton|keema|meat|beef|pork|bacon|ham|lamb|goat|duck|turkey|salami|lard|tallow)\b", re.I),
    "Fish or shellfish": re.compile(r"\b(?:fish|prawns?|shrimps?|crabs?|lobster|anchov\w*|oysters?|sardines?|tuna|rohu|pomfret|surmai|salmon|seafood)\b", re.I),
    "Wheat": re.compile(r"\b(?:wheat|maida|atta|semolina|suji|sooji)\b", re.I),
    "Peanut": re.compile(r"\b(?:peanuts?|groundnuts?|moongfali)\b", re.I),
    "Tree nuts": re.compile(r"\b(?:almonds?|cashews?|walnuts?|pistachios?|hazelnuts?|pecans?)\b", re.I),
    "Soy": re.compile(r"\b(?:soy|soya|soybeans?|tofu)\b", re.I),
}

INGREDIENT_ALIASES = (
    (r"\b(?:aubergines?|eggplants?|brinjals?)\b", "brinjal"),
    (r"\b(?:dahi|curds|yogh?urt)\b", "curd"),
    (r"\b(?:murgh|murg)\b", "chicken"),
    (r"\b(?:anda|ande)\b", "egg"),
    (r"\bindian cottage cheese\b", "paneer"),
    (r"\bchann?a\b", "chana"),
    (r"\bchick\s*peas?\b", "chickpea"),
    (r"\b(?:gelatine|gelatins|gelatines)\b", "gelatin"),
    (r"\bagar\s+agar\b", "agar"),
)
STOCK = re.compile(r"\b(?:stock|broth|bouillon|soup|consomme|meat extract)\b")
PLANT_STOCK = re.compile(r"\b(?:vegetables?|veggie|mushrooms?) (?:stock|broth|bouillon|soup)\b|\bstock cubes? vegetables?\b")
ANIMAL_STOCK = re.compile(r"\b(?:chicken|poultry|meat|beef|mutton|lamb|fish|seafood) (?:stock|broth|bouillon|soup|extract)\b|\bstock cubes? (?:chicken|beef|fish)\b")
FLAVOUR = re.compile(r"\b(?:flavou?red|flavou?ring|artificial|imitation)\b")
GELLING = re.compile(r"\b(?:gelatin|agar|pectin)\b")
PLANT_GELLING = re.compile(r"\b(?:agar|pectin|(?:vegetarian|plant based) gelatin (?:substitute|alternative))\b")
INGREDIENT_GROUPS = {
    "Vegetables": r"\b(?:brinjal|potato|tomato|onion|carrots?|spinach|pumpkin|cabbage)\b",
    "Fruits": r"\b(?:apple|banana|mango|orange|lemon|pineapple|pear|grapes?)\b",
    "Cereals and grains": r"\b(?:rice|wheat|maida|barley|oats|millet|semolina|flour)\b",
    "Pulses and legumes": r"\b(?:dal|lentils?|chana|chickpea|bengal gram|beans?|peas?|rajma)\b",
    "Nuts and seeds": r"\b(?:nuts?|seeds?|almonds?|cashews?|peanuts?|sesame|coconut)\b",
    "Dairy": DAIRY.pattern, "Eggs": EGG.pattern, "Meat": r"\b(?:meat|mutton|beef|pork|lamb)\b",
    "Poultry": r"\b(?:chicken|duck|turkey)\b", "Fish and seafood": INDICATOR_RULES["Fish or shellfish"].pattern,
    "Oils and fats": r"\b(?:oil|fat|butter|ghee|margarine)\b",
    "Herbs and spices": r"\b(?:cumin|coriander|turmeric|pepper|cardamom|leaves|chilli)\b",
    "Sweeteners": r"\b(?:sugar|jaggery|honey|syrup)\b",
    "Gelling agents": GELLING.pattern, "Stocks and broths": STOCK.pattern,
    "Processed and composite ingredients": r"\b(?:mayonnaise|margarine|seasoning|sauce|custard powder)\b",
}


def _normalize(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w/]+", " ", value).strip()
    for pattern, alias in INGREDIENT_ALIASES:
        value = re.sub(pattern, alias, value)
    return value


def _contextual_status(original, standard, reference):
    sources = [_normalize(value) for value in (original, standard, reference.partition(": ")[2])]
    text = " ".join(sources)
    if FLAVOUR.search(text) and MEAT.search(text) and not any(ANIMAL_STOCK.search(s) and not FLAVOUR.search(s) for s in sources):
        return "needs_review", "Flavour wording does not establish animal-derived ingredients"
    if re.search(r"\b(?:soya?|soybean|vegetable|veggie|plant based) (?:keema|mince|minced meat)\b", sources[0]):
        explicit_animal = re.search(r"\b(?:chicken|mutton|beef|lamb|pork|fish)\b", text)
        return ("needs_review", "Plant mince wording conflicts with animal evidence") if explicit_animal else ("vegetarian", "Explicit plant mince")
    if re.search(r"\b(?:eggless|egg free|without eggs?) mayonnaise\b", sources[0]):
        return ("needs_review", "Mayonnaise descriptions disagree about egg") if any(EGG.search(value) for value in sources[1:]) else ("vegetarian", "Explicit eggless mayonnaise")
    if "mayonnaise" in sources[0] and re.search(r"\b(?:with eggs?|egg yolks?|egg mayonnaise)\b", sources[0]):
        if ALTERNATIVE.search(sources[0]):
            return "needs_review", "Mayonnaise alternatives do not establish egg content"
        return "egg", "Explicit egg-containing mayonnaise"
    if re.fullmatch(r"(?:melted )?fat(?: for [a-z ]+)?", sources[0]):
        documented_fats = {
            "oil sunflower": "sunflower oil", "oil coconut": "coconut oil",
            "ghee butter": "butter ghee",
        }
        if sources[1] == sources[2] and sources[1] in documented_fats:
            return "vegetarian", f"Matching standardized and composition-code fat: {documented_fats[sources[1]]}"
    if re.fullmatch(r"bacon(?:/| or )ham|ham(?:/| or )bacon", sources[0]):
        return "non_vegetarian", "Both specified alternatives are meat"
    if STOCK.search(text):
        explicit, mapped, corroborated = sources
        if ALTERNATIVE.search(explicit) and MEAT.search(explicit):
            return "needs_review", "Original stock alternatives include an animal source"
        animal = [bool(ANIMAL_STOCK.search(value)) for value in sources]
        plant = [bool(PLANT_STOCK.search(value)) for value in sources]
        if any(animal) and any(plant):
            return "needs_review", "Animal and vegetable stock descriptions conflict"
        if any(animal):
            return "non_vegetarian", "Documented animal stock or broth"
        if plant[0] or (not explicit and plant[2]) or (plant[1] and plant[2] and explicit in ("stock", "broth", "stock cube", "stock cubes")):
            return "vegetarian", "Documented vegetable or mushroom preparation"
        if explicit == "vegetable chicken stock":
            return "needs_review", "Stock wording does not resolve the vegetable/chicken preparation"
        if STOCK.fullmatch(explicit) or re.search(r"\b(?:brown|white) stock\b", explicit) or "water" in explicit:
            return "needs_review", "The original stock source remains unspecified"
    if GELLING.search(text):
        if re.search(r"\b(?:bovine|porcine|animal derived|fish|beef|pork)\b", text) and "gelatin" in text:
            return "non_vegetarian", "Explicit animal-derived gelatin"
        if PLANT_GELLING.search(sources[0] or sources[1] or sources[2]) and not re.search(r"\bor gelatin\b|/gelatin\b", sources[0]):
            return "vegetarian", "Explicit plant or algae gelling agent"
        if "gelatin" in text:
            return "needs_review", "Gelatin composition evidence does not identify its origin"
    if "mayonnaise" in text:
        return "needs_review", "Mayonnaise formulation does not identify its ingredients"
    status = _diet_status(_ingredient_wording(*sources[:2]) if any(sources[:2]) else sources[2])
    return status, "Normalized ingredient wording"


def _text(value):
    return "" if pd.isna(value) else str(value).strip()


@lru_cache(maxsize=1)
def _research_tables():
    directory = INGREDIENT_FILE.parent
    tables = {}
    for name, filename in (("names", "recipe_names"), ("serving", "servings"),
                           ("links", "recipe_links"), ("nutrients", "nutrients")):
        path = directory / f"{filename}.csv"
        if path.exists():
            frame = pd.read_csv(path, dtype={"recipe_code": "string"}).set_index("recipe_code")
            if not frame.index.is_unique:
                raise ValueError(f"{path.name} contains duplicate recipe identifiers")
            tables[name] = frame.to_dict("index")
        else:
            tables[name] = {}
    return tables


@lru_cache(maxsize=1)
def _composition_lookup():
    archive = PROJECT_ROOT / "research_reference" / "Indian-Nutrient-Databank-INDB--main.zip"
    if not archive.exists():
        return {}
    matches = {}
    with ZipFile(archive) as source:
        for table in ("UK_fct.xlsx", "US_fct.xlsx"):
            member = next((name for name in source.namelist() if name.rsplit("/", 1)[-1] == table), None)
            if member:
                frame = pd.read_excel(BytesIO(source.read(member)))
                frame.columns = frame.columns.str.strip().str.lower()
                for code, name in frame[["food_code", "food_name"]].itertuples(index=False, name=None):
                    matches.setdefault(_text(code), []).append(f"{table}: {_text(name)}")
    return {code: values[0] for code, values in matches.items() if code and len(values) == 1}


def _ingredient_evidence(original, standard, code, reference, status, rule="Normalized ingredient wording"):
    wording = " ; ".join((original, standard, reference.partition(": ")[2]))
    cleaned = _clean(re.sub(r"\b(?:coconut|soy|soya|almond|oat|cashew)\s+curd\b",
                            "plant ingredient", _normalize(wording)))
    indicators = [label for label, pattern in INDICATOR_RULES.items()
                  if pattern.search(cleaned if label in ("Dairy", "Egg") else wording)]
    direct = bool(indicators)
    optional_dairy = ("Dairy" in indicators and ALTERNATIVE.search(original)
                      and "plant ingredient" in _clean(original))
    if status == "needs_review":
        indicators = [label for label in indicators if label not in ("Egg", "Meat or poultry", "Fish or shellfish")]
    if optional_dairy:
        indicators.remove("Dairy")
    groups = [label for label, pattern in INGREDIENT_GROUPS.items() if re.search(pattern, cleaned)]
    return {"original": original, "standard": standard, "code": code, "composition": reference,
            "groups": groups, "rule": rule,
            "diet_evidence": status, "indicators": indicators, "optional_dairy": bool(optional_dairy),
            "coverage": "Source ambiguity" if status == "needs_review" or optional_dairy else
            "Evidence rule matched" if direct or status in ("egg", "non_vegetarian") else "No indicator rule matched"}


def _food_type(name, evidence):
    name = _normalize(name)
    if re.search(r"\b(?:curr(?:y|ies)|grav(?:y|ies))\b", name):
        return "Curries and gravies", "Curry or gravy", "Prepared dish named as curry or gravy"
    if re.search(r"\b(?:cake|cookies?|biscuits?|muffins?)\b", name):
        return "Bakery products", "Cake or baked food", "Prepared dish named as a baked food"
    if re.search(r"\bcoffee with ice cream\b", name):
        return "Beverages", "Coffee or tea", "Coffee drink with ice cream"
    if "souffle" in name and re.search(r"\b(?:spinach|paneer|cheese|potato|mushroom)\b", name):
        return "Pasta and savoury baked dishes", "Savoury souffle", "Savoury ingredients named in a baked dish"
    if re.search(r"\b(?:ice cream|kulfi|fruit jell(?:y|ies)|kheer|milk puddings?|custard|"
                 r"charlotte rousse|chiffon pie|bavarian cream|souffle|mousse|"
                 r"chocolate sundae|chocholate sunday|coffee pear alaska|"
                 r"crunchy butterscotch|honey banana cream)\b", name):
        return "Desserts and sweets", "Dessert", "Prepared dish named as a dessert"
    for category, subtype, pattern in FOOD_RULES:
        match = re.search(pattern, name, re.I)
        if match:
            if subtype == "Soup or stock" and re.search(r"\b(?:stock|broth)\b", name, re.I):
                flags = {flag for item in evidence for flag in item["indicators"]}
                if "Meat or poultry" in flags:
                    return category, "Meat stock", "Stock name and identified meat or poultry ingredient"
                if "Fish or shellfish" in flags:
                    return category, "Fish stock", "Stock name and identified fish or shellfish ingredient"
            return category, subtype, f"Recipe-name phrase: {match.group()}"
    if re.search(r"\b(?:sweet couscous dessert|murabba candy)\b", name):
        return "Desserts and sweets", "Sweet preparation", "Specific dessert phrase"
    for category, pattern in ADDITIONAL_FOOD_RULES:
        if match := re.search(pattern, name):
            return category, "Named preparation", f"Recipe-name phrase: {match.group()}"
    animal = any(item["diet_evidence"] == "non_vegetarian" for item in evidence)
    words = [_normalize(item["original"] + " " + item["standard"]) for item in evidence]
    sauce_ingredients = sum(bool(re.search(r"\b(?:onion|tomato|curd|coconut milk)\b", word)) for word in words)
    if GRAVY_STYLE.search(name) or ("palak mutton" in name and animal and sauce_ingredients >= 2
                                    and any(VEGETABLE_CUE.search(word) for word in words)):
        return "Curries and gravies", "Sauced preparation", "Dish terminology corroborated by recorded ingredients"
    if MEAT.search(name) and animal:
        return "Meat, poultry and seafood dishes", "Meat, poultry or seafood preparation", "Named protein confirmed by ingredients"
    vegetable_rows = [item for item, word in zip(evidence, words) if VEGETABLE_CUE.search(word)]
    grams = sum(item["amount"] for item in evidence if item["unit"] == "g" and item["amount"] > 0)
    vegetable_grams = sum(item["amount"] for item in vegetable_rows if item["unit"] == "g" and item["amount"] > 0)
    produce_preparation = re.search(r"\b(?:creamed|stuffed|roasted|sauteed|crispy|veg manchurian)\b", name)
    if vegetable_rows and not animal and (VEGETABLE_CUE.search(name) or
                                           (produce_preparation and grams and vegetable_grams > grams / 2)):
        return "Vegetable dishes", "Vegetable preparation", "Vegetable named in the dish and confirmed by ingredients"
    return None, None, "No sufficiently specific preparation evidence"


DEFINING_DAIRY = re.compile(
    r"\b(?:milk ?shakes?|lassi|kheer|payasam|milk pudding|custard|ice cream|kulfi|paneer|"
    r"raita|shrikhand|rasmalai|rasgulla|mishti doi|sandesh|rabri|basundi|"
    r"(?:milk|curd|yogurt|dahi|buttermilk|cheese) (?:drink|pudding|shake|curry|rice|soup|dessert))\b"
)
CORE_DAIRY = re.compile(r"\b(?:milk|paneer|curd|cheese|buttermilk|khoya|mawa)\b")
GELATIN_NOTICE = "The source of gelatin used in this recipe is not specified."


def _dairy_based(recipe_name, category, evidence):
    name = _normalize(recipe_name)
    if MEAT.search(_clean(name)) or any(item["diet_evidence"] == "non_vegetarian" for item in evidence):
        return False
    core = [item for item in evidence if "Dairy" in item["indicators"]
            and any(CORE_DAIRY.search(_clean(_normalize(item[field]))) for field in ("original", "standard"))
            and not ALTERNATIVE.search(item["original"])]
    if not core:
        return False
    if DEFINING_DAIRY.search(name):
        return True
    if category not in {"Beverages", "Desserts and sweets"}:
        return False
    # In generic drinks or desserts, evidence of predominance is required.
    # Compare only positive amounts standardized to the same mass or volume unit.
    for unit in ("g", "ml"):
        amounts = [item for item in evidence if item["unit"] == unit and item["amount"] > 0]
        dairy = sum(item["amount"] for item in amounts if item in core)
        other = sum(item["amount"] for item in amounts if item not in core)
        if other and dairy > other:
            return True
    return False


def _ingredient_notice(evidence):
    if any(item["rule"].startswith("Gelatin composition evidence") for item in evidence):
        return GELATIN_NOTICE
    for item in evidence:
        if item["diet_evidence"] != "needs_review":
            continue
        ingredient = (item["original"] or item["standard"]).strip()
        if ingredient:
            return f"Dietary suitability of {ingredient} is unspecified."
    return ""


def _clean(value):
    value = value.lower()
    value = re.sub(r"\b(?:coconut|almond|soy|soya|oat|cashew|peanut)\s+(?:milk|cream|butter)\b", "plant ingredient", value)
    value = re.sub(r"\b(?:cocoa|peanut)\s+butter\b", "plant ingredient", value)
    value = re.sub(r"\b(?:low|full|reduced|non)[ -]?fat\b", "", value)
    value = re.sub(r"\b(?:vegetable|veggie)\s+(?:stock|broth|fat)\b", "plant ingredient", value)
    value = re.sub(r"\b(?:eggless|egg-free|without eggs?)\b", "", value)
    return value


def classify_ingredient(name):
    """An unidentified gelatin source or optional animal ingredient needs review."""
    if pd.isna(name) or not str(name).strip():
        return "needs_review"
    value = _clean(str(name).lower())
    if re.search(r"\bgelatin|\bgelatine", value):
        return "non_vegetarian" if re.search(r"\b(?:bovine|porcine|fish|beef|pork)\b", value) else "needs_review"
    if ALTERNATIVE.search(value) and (MEAT.search(value) or EGG.search(value)):
        return "needs_review"
    if MEAT.search(value):
        return "non_vegetarian"
    if UNCERTAIN.search(value):
        return "needs_review"
    if EGG.search(value):
        return "egg"
    return "vegetarian"


def _ingredient_wording(original, standard):
    if re.search(r"\b(?:vegetable|veggie)\s+(?:stock|broth)\b", original, re.I):
        standard = re.sub(r"\b(?:stock|broth)\b", "vegetable stock", standard, flags=re.I)
    return original + " ; " + standard


def _diet_status(text, *, legacy=False):
    status = classify_ingredient(text)
    if not legacy and status in ("vegetarian", "egg") and re.search(r"\bmargarine\b", text, re.I):
        return "needs_review"
    return status


def load_recipe_classifications(path=None, *, legacy=False):
    if path is None:
        return _cached_classifications(legacy).copy()
    return _classify_recipe_file(path, legacy=legacy)


@lru_cache(maxsize=2)
def _cached_classifications(legacy):
    return _classify_recipe_file(None, legacy=legacy)


def _classify_recipe_file(path, *, legacy):
    source = Path(path) if path is not None else INGREDIENT_FILE
    df = pd.read_csv(source, dtype={"recipe_code": "string"}, low_memory=False)
    required = {"recipe_code", "ingredient_name_org", "food_name", "recipe_name"}
    if not required.issubset(df.columns):
        raise ValueError(f"Ingredient CSV missing columns: {sorted(required - set(df.columns))}")
    df["recipe_code"] = df["recipe_code"].str.strip().str.upper()
    if df["recipe_code"].isna().any() or df["recipe_code"].eq("").any():
        raise ValueError("Ingredient rows require recipe codes.")
    recipe_names = _research_tables()["names"] if path is None and not legacy else {}
    composition = _composition_lookup() if path is None and not legacy else {}
    results = []
    for code, group in df.groupby("recipe_code", sort=True):
        names = list(dict.fromkeys(group["recipe_name"].dropna().astype(str)))
        recipe_name = " / ".join(names)
        statuses, descriptions, ambiguous, review_details = [], [], [], []
        evidence = []
        for _, row in group.iterrows():
            original = str(row["ingredient_name_org"]) if pd.notna(row["ingredient_name_org"]) else ""
            standard = str(row["food_name"]) if pd.notna(row["food_name"]) else ""
            source_standard = standard
            text = _ingredient_wording(original, standard)
            food_code = _text(row.get("food_code"))
            reference = composition.get(food_code, "")
            status, rule = (_diet_status(text, legacy=True), "") if legacy else _contextual_status(original, source_standard, reference)
            if not original.strip() and not standard.strip() and not reference:
                status = "needs_review"
            statuses.append(status)
            if not legacy:
                item = _ingredient_evidence(original, source_standard, food_code, reference, status, rule)
                amount = pd.to_numeric(row.get("amount"), errors="coerce")
                item.update(amount=0.0 if pd.isna(amount) else float(amount),
                            unit=_text(row.get("unit")).lower())
                evidence.append(item)
                if item["optional_dairy"]:
                    detail = dict(original_name=original, standard_name=source_standard, food_code=food_code,
                                  composition_reference=reference, reason_type="optional_dairy",
                                  reason="The source lists a dairy or plant alternative. It does not establish which was used.")
                    if detail not in review_details:
                        review_details.append(detail)
            descriptions.append(original.strip() or standard.strip() or "Unidentified ingredient")
            if status == "needs_review":
                ambiguous.append(original or standard or "Missing ingredient description")
                if not original.strip() or not source_standard.strip():
                    kind = "missing_data"
                    explanation = "An original or standardized ingredient description is missing, so its identity cannot be confirmed."
                else:
                    kind = "ambiguous_identity"
                    value = _clean(text)
                    if not legacy and re.search(r"\bmargarine\b", value):
                        explanation = "The margarine formulation and any animal-derived ingredients are unspecified."
                    elif re.search(r"\bgelatin|\bgelatine|\brennet", value):
                        explanation = "Its plant or animal source is not established in the available descriptions."
                    elif re.search(r"\bstock\b|\bbroth\b", value):
                        explanation = "The stock or broth source cannot be established confidently from the original wording and standardized description."
                    elif re.search(r"\bfat\b|\bshortening\b", value):
                        explanation = "The type or origin of the fat is unclear in the available wording."
                    elif ALTERNATIVE.search(value):
                        explanation = "The wording includes ingredient alternatives whose dietary origins are not resolved."
                    else:
                        explanation = "The available ingredient wording does not establish its dietary origin confidently."
                detail = dict(original_name=original if original.strip() else None,
                              standard_name=source_standard if source_standard.strip() else None,
                              reason_type=kind, reason=explanation)
                if not legacy:
                    detail.update(food_code=food_code or None, composition_reference=reference or None)
                    if rule != "Normalized ingredient wording":
                        detail["reason"] = rule + "."
                if detail not in review_details:
                    review_details.append(detail)
        name_status = classify_ingredient(recipe_name) if legacy else _contextual_status(recipe_name, "", "")[0]
        known_meat = "non_vegetarian" in statuses or name_status == "non_vegetarian"
        if known_meat:
            status, reason = "Non-Vegetarian", "Identified meat, poultry, fish or seafood in ingredients or recipe name."
        elif "needs_review" in statuses or name_status == "needs_review":
            status, reason = "Needs Review", "Ambiguous source or optional ingredient: " + "; ".join(dict.fromkeys(ambiguous))
        elif "egg" in statuses or name_status == "egg":
            status, reason = "Contains Egg", "Egg identified; no identified meat, poultry, fish or seafood."
        else:
            status, reason = "Vegetarian", "No animal flesh or egg identified in original/standardized ingredients and recipe name."
        text = _clean(" ; ".join(group["ingredient_name_org"].fillna("").astype(str)) + " ; " + " ; ".join(group["food_name"].fillna("").astype(str))).lower()
        if status == "Needs Review" and not review_details:
            review_details.append(dict(original_name=None, standard_name=None, reason_type="missing_data",
                                       reason="The recipe name suggests uncertainty, but a specific ingredient cannot be established from its ingredient rows."))
        ingredients = list(dict.fromkeys(descriptions))
        result = dict(recipe_code=code, classification_recipe_name=recipe_name,
                            dietary_status=status, contains_dairy=bool(DAIRY.search(text)),
                            classification_reason=reason, review_details=json.dumps(review_details, ensure_ascii=True), review_status="Needs Review" if status == "Needs Review" else "Rule classified",
                            ingredient_list="; ".join(ingredients), ingredient_count=len(ingredients))
        if not legacy:
            metadata = recipe_names.get(code, {})
            type_name = " ; ".join(filter(None, (recipe_name, _text(metadata.get("recipe_name_org")))))
            category, subtype, food_rule = _food_type(type_name, evidence)
            indicators = sorted({flag for item in evidence for flag in item["indicators"]})
            result["contains_dairy"] = "Dairy" in indicators
            result.update(dairy_based=_dairy_based(type_name, category, evidence),
                          ingredient_notice=_ingredient_notice(evidence),
                          food_category=category, food_subcategory=subtype, food_rule=food_rule,
                          ingredient_indicators=", ".join(indicators),
                          evidence_level="Needs Review" if review_details else
                          "Confirmed by available records" if {"Egg", "Meat or poultry", "Fish or shellfish"}.intersection(indicators)
                          and status in ("Contains Egg", "Non-Vegetarian") else "Inferred")
        results.append(result)
    return pd.DataFrame(results)


def add_dietary_information(recipes, classifications):
    result = recipes.copy()
    result["recipe_code"] = result["recipe_code"].astype("string").str.strip().str.upper()
    result = result.merge(classifications, how="left", on="recipe_code", validate="many_to_one")
    result["dietary_status"] = result["dietary_status"].fillna("Needs Review")
    result["review_status"] = result["review_status"].fillna("Needs Review")
    result["classification_reason"] = result["classification_reason"].fillna("Missing ingredient records.")
    if "review_details" not in result:
        result["review_details"] = None
    result["review_details"] = result["review_details"].fillna(json.dumps([dict(original_name=None, standard_name=None, reason_type="missing_data", reason="No matching ingredient records are available for this recipe code.")]))
    if "dairy_based" in result:
        result["dairy_based"] = result["dairy_based"].eq(True)
    result["ingredient_list"] = result["ingredient_list"].fillna("Ingredient records unavailable")
    return result


def filter_by_diet(recipes, preference):
    allowed = {"All recipes": None, "All Recipes": None, "Vegetarian": {"Vegetarian"},
               "Contains Egg": {"Contains Egg"},
               "Vegetarian + Egg": {"Vegetarian", "Contains Egg"},
               "Eggetarian": {"Contains Egg"}, "Others": {"Needs Review"},
               "Non-Vegetarian": {"Non-Vegetarian"}, "Non-vegetarian": {"Non-Vegetarian"},
               "Needs Review": {"Needs Review"}, "Needs review": {"Needs Review"}}
    if preference == "Dairy-Based":
        return recipes[recipes["dairy_based"].eq(True)].copy() if "dairy_based" in recipes else recipes.iloc[:0].copy()
    if preference not in allowed:
        raise ValueError(f"Unsupported dietary preference: {preference}")
    if allowed[preference] is None:
        return recipes.copy()
    return recipes[recipes["dietary_status"].isin(allowed[preference])].copy()


@lru_cache(maxsize=1)
def ingredient_audit():
    """One row per original ingredient record, including repeated rows."""
    ingredients = pd.read_csv(INGREDIENT_FILE, dtype={"recipe_code": "string"}, keep_default_na=False)
    references = _composition_lookup()
    rows = []
    for excel_row, row in enumerate(ingredients.to_dict("records"), start=2):
        original, standard, code = row["ingredient_name_org"], row["food_name"], row["food_code"]
        reference = references.get(code, "")
        status, rule = _contextual_status(original, standard, reference)
        evidence = _ingredient_evidence(original, standard, code, reference, status, rule)
        original_status, standard_status = classify_ingredient(original), classify_ingredient(standard)
        rows.append({**row, **evidence, "indicators": ", ".join(evidence["indicators"]),
                     "groups": ", ".join(evidence["groups"]),
                     "source_row": excel_row, "original_rule_result": original_status,
                     "standard_rule_result": standard_status,
                     "wording_rule_difference": original_status != standard_status})
    return pd.DataFrame(rows)


@lru_cache(maxsize=1)
def classification_audit():
    """Compare every ID against the former rules, retaining review evidence."""
    previous = load_recipe_classifications(legacy=True).set_index("recipe_code")
    current = load_recipe_classifications().set_index("recipe_code")
    audit = current[["classification_recipe_name", "dietary_status", "food_category", "food_subcategory",
                     "food_rule", "dairy_based", "ingredient_notice", "evidence_level", "ingredient_indicators",
                     "classification_reason", "review_details"]].copy()
    audit = audit.rename(columns={"dietary_status": "new_category"})
    audit["previous_category"] = previous.dietary_status.reindex(audit.index)
    audit["changed"] = audit.previous_category.ne(audit.new_category)
    return audit.reset_index()


def _source_url(value):
    url = _text(value)
    if re.search(r"[\s\x00-\x1f\x7f\\]", url):
        return ""
    try:
        parsed = urlsplit(url)
        return url if parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password else ""
    except ValueError:
        return ""


def recipe_details(recipe_code):
    """Return source metadata and ingredient rows for one canonical recipe ID."""
    tables = _research_tables()
    recipe_code = _text(recipe_code).upper()
    names = tables["names"].get(recipe_code, {})
    link = _source_url(tables["links"].get(recipe_code, {}).get("recipe_url")) if names else ""
    manuals = {"asc_manual": "ASC", "bfp_manual": "BFP"}
    manual = manuals.get(names.get("primarysource"))
    source = f"Source: INDB cooking manual ({manual})" if manual else ""
    ingredients = ingredient_audit()
    columns = ["ingredient_name_org", "food_name", "food_code", "amount_org", "unit_org", "amount", "unit",
               "composition", "indicators", "coverage", "diet_evidence", "original", "standard"]
    return {"names": names, "source": source, "serving": tables["serving"].get(recipe_code, {}),
            "nutrients": tables["nutrients"].get(recipe_code, {}), "link": link,
            "ingredients": ingredients.loc[ingredients.recipe_code.eq(recipe_code), columns].copy()}


def recipe_serving_records(recipe_codes):
    servings = _research_tables()["serving"]
    columns = ["no_of_servings", "size_of_servings", "servings_unit"]
    return pd.DataFrame([servings.get(code, {}) for code in recipe_codes], columns=columns)


def scale_ingredients(ingredients, original_servings, requested_servings):
    """Scale standardized numeric amounts in their existing documented units."""
    scale = pd.to_numeric(pd.Series([original_servings, requested_servings]), errors="coerce")
    if (scale.isna() | scale.le(0) | scale.ge(float("inf"))).any():
        raise ValueError("Both recipe serving counts must be positive and finite.")
    result = ingredients.copy()
    amounts = pd.to_numeric(result["amount"], errors="coerce")
    documented = result["unit"].fillna("").astype(str).str.strip().ne("")
    if "amount_org" in result:
        original = result["amount_org"].astype("string").str.strip()
        documented &= original.str.fullmatch(r"(?:\d+(?:\.\d+)?|(?:\d+ )?\d+/[1-9]\d*)", na=False)
    result["Scaled quantity"] = amounts.where(documented & amounts.gt(0) & amounts.lt(float("inf"))) * (scale.iloc[1] / scale.iloc[0])
    return result
