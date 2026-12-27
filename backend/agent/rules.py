"""What the user's own words mean, decided in code. Only user text goes through here."""
import re

from services.safety import ALLERGENS, normalize_allergens

YES = {"yes", "y", "yeah", "yep", "yup", "ok yes", "yes please", "confirm", "confirmed", "place it",
       "place order", "place the order", "order it", "go ahead", "yes place it", "yes place the order",
       "yes order it", "yes confirm", "yes go ahead", "haan", "ha", "haa", "han", "haan ji", "ji haan",
       "kar do", "haan kar do", "order kar do", "हाँ", "हां"}
NUTS = ["nut", "nuts"]


def is_yes(text: str) -> bool:
    """Deliberately strict: the whole message must be a confirmation ('yes but no onion' is not)."""
    cleaned = re.sub(r"[^\w\u0900-\u097F ]+", " ", text.lower())
    return " ".join(cleaned.split()) in YES


def stated_constraints(text: str) -> dict:
    low = text.lower().replace("’", "'")
    found: dict = {}

    if re.search(r"\bjain\b", low):
        found["diet"] = "jain"
    elif re.search(r"\beggetarian\b", low):
        found["diet"] = "eggetarian"
    elif re.search(r"\b(i'?m|i am|we'?re|we are|only|pure)\s+(a\s+)?(veg|vegetarian)\b|\bveg(etarian)?\s+only\b", low):
        found["diet"] = "veg"

    words = [w for group in ALLERGENS.values() for w in group] + NUTS
    alternation = "|".join(sorted(map(re.escape, words), key=len, reverse=True))
    allergens = []
    # "no peanuts", "without egg or milk", "allergic to cashew and soy", "peanut allergy", "moongfali nahi"
    lead = r"\b(?:no|without|avoid|allergic to|allergy to|can'?t (?:eat|have)|bina)\s+(?:any\s+)?"
    chain = rf"((?:{alternation})(?:\s*(?:,|and|or|&|aur)\s*(?:no\s+)?(?:{alternation}))*)\b"
    for match in re.finditer(lead + chain, low):
        allergens += re.findall(rf"\b(?:{alternation})\b", match.group(1))
    allergens += re.findall(rf"\b({alternation})[ -](?:allergy|free|nahi)\b", low)
    if allergens:
        found["allergens"] = normalize_allergens(allergens)

    money = re.search(r"(?:under|below|less than|within|max(?:imum)?|budget(?: is| of)?|upto|up to)\s*"
                      r"(?:₹|rs\.?|inr)?\s*(\d[\d,]*)(?!\s*(?:min|mins|minutes|km))", low) \
        or re.search(r"(?:₹|rs\.?)?\s*(\d[\d,]*)\s*(?:ke andar|tak)\b", low)
    if money:
        found["max_total"] = int(money.group(1).replace(",", ""))

    minutes = re.search(r"(\d+)\s*(?:min|mins|minutes)\b", low)
    if minutes:
        found["max_eta_min"] = int(minutes.group(1))
    return found


def wants_cancel(text: str) -> bool:
    low = text.lower()
    return bool(re.search(r"\bcancel\b", low)) and not re.search(r"\b(don'?t|do not|mat)\s+cancel\b", low)
