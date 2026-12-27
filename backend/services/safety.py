"""Diet and allergen rules. Pure functions, no model involved. Anything unknown is refused."""
import re

# canonical allergen -> words that mean it, in tags, dish names or user text
ALLERGENS = {
    "peanut": ["peanut", "peanuts", "groundnut", "groundnuts", "moongfali"],
    "tree_nut": ["tree nut", "tree nuts", "cashew", "cashews", "kaju", "almond", "almonds", "badam",
                 "walnut", "walnuts", "pistachio", "pista", "hazelnut"],
    "dairy": ["dairy", "milk", "lactose", "paneer", "cheese", "butter", "ghee", "cream", "curd", "yogurt", "doodh"],
    "gluten": ["gluten", "wheat", "maida", "atta"],
    "egg": ["egg", "eggs", "anda", "omelette", "omelet"],
    "soy": ["soy", "soya", "tofu"],
    "sesame": ["sesame"],
    "fish": ["fish"],
    "shellfish": ["shellfish", "prawn", "prawns", "shrimp", "crab", "lobster"],
    "mustard": ["mustard"],
}
STRICTNESS = {"nonveg": 0, "eggetarian": 1, "veg": 2, "jain": 3}


def _mentions(text: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}\b", text) is not None


def normalize_allergens(values) -> list[str]:
    """Map free-form allergen names to canonical keys. Unknown names are kept as-is."""
    result = set()
    for value in values or []:
        text = str(value).strip().lower().replace("_", " ")
        if not text or text in ("none", "nil", "na", "n/a"):
            continue
        if text in ("nut", "nuts"):
            result.update(["peanut", "tree_nut"])
            continue
        found = {key for key, words in ALLERGENS.items()
                 if text == key.replace("_", " ") or text in words}
        result.update(found or {text})
    return sorted(result)


def strictest_diet(*diets) -> str:
    return max((d for d in diets if d in STRICTNESS), key=STRICTNESS.get, default="nonveg")


def diet_allows(diet: str, dish: dict) -> bool:
    kind = dish.get("diet", "unknown")
    if diet == "nonveg":
        return True
    if diet == "eggetarian":
        return kind in ("veg", "egg")
    if diet == "veg":
        return kind == "veg"
    if diet == "jain":
        return kind == "veg" and dish.get("jain") is True
    return False


def violations(dish: dict, diet: str, allergens: list[str]) -> list[str]:
    problems = []
    if not diet_allows(diet, dish):
        problems.append(f"not suitable for a {diet} diet")
    wanted = normalize_allergens(allergens)
    if not wanted:
        return problems
    if dish.get("allergens") is None:
        return problems + ["allergen information is missing"]
    tagged = set(normalize_allergens(dish["allergens"]))
    name = dish.get("name", "").lower()
    for allergen in wanted:
        words = ALLERGENS.get(allergen, [allergen])
        # The name check is a backstop for incomplete tags ("Peanut Chikki" tagged with nothing).
        if allergen in tagged or any(_mentions(name, w) for w in words):
            problems.append(f"contains {allergen.replace('_', ' ')}")
    return problems
