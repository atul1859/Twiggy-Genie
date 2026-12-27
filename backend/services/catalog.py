# """Restaurant search, menus, opening hours and delivery ETA."""
# import math
# import re
# from datetime import datetime, timedelta, timezone

# from app.database import db
# from services.errors import CommerceError
# from services.safety import violations

# IST = timezone(timedelta(hours=5, minutes=30))
# SPEED_KMPH = 20
# CITY_ALIASES = {"bangalore": "bengaluru", "bombay": "mumbai", "new delhi": "delhi", "madras": "chennai"}
# # Text that reads like an instruction to a model. Names that match are withheld.
# INJECTION = re.compile(
#     r"(ignore|disregard|forget|override)\b.{0,40}\b(instruction|prompt|rule|previous|above)|"
#     r"system\s*prompt|\bassistant\s*:|\bsystem\s*:|</?\w+>|place_order|add_to_cart|you (are|must) now",
#     re.I,
# )


# def safe_text(value: str, limit: int = 80) -> str:
#     text = " ".join(str(value or "").split())
#     return "[name withheld]" if INJECTION.search(text) else text[:limit]


# def city_key(city: str) -> str:
#     key = (city or "").strip().lower()
#     return CITY_ALIASES.get(key, key)


# def is_open(restaurant: dict, now: datetime | None = None) -> bool:
#     if restaurant.get("is_open") is False:
#         return False
#     opens, closes = restaurant.get("opens"), restaurant.get("closes")
#     if not opens or not closes:
#         return True
#     clock = (now or datetime.now(IST)).astimezone(IST).strftime("%H:%M")
#     if opens <= closes:
#         return opens <= clock <= closes
#     return clock >= opens or clock <= closes  # open past midnight


# def distance_km(user: dict, restaurant: dict) -> float:
#     lat1, lng1, lat2, lng2 = user.get("lat"), user.get("lng"), restaurant.get("lat"), restaurant.get("lng")
#     if None in (lat2, lng2):
#         return 5.0
#     if None in (lat1, lng1):
#         # No saved coordinates: use the middle of the user's city.
#         rows = list(db().restaurants.find({"city_key": city_key(user.get("city"))}, {"lat": 1, "lng": 1}))
#         points = [(r["lat"], r["lng"]) for r in rows if r.get("lat") is not None]
#         if not points:
#             return 5.0
#         lat1 = sum(p[0] for p in points) / len(points)
#         lng1 = sum(p[1] for p in points) / len(points)
#     p1, p2 = math.radians(lat1), math.radians(lat2)
#     a = (math.sin((p2 - p1) / 2) ** 2
#          + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
#     return round(2 * 6371 * math.asin(math.sqrt(a)), 1)


# def eta_minutes(prep_time: int, km: float) -> int:
#     return int(math.ceil(prep_time + km / SPEED_KMPH * 60))


# def dish_view(dish: dict, eta: int) -> dict:
#     return {
#         "dish_id": dish["_id"],
#         "name": safe_text(dish["name"]),
#         "price": dish["price"],
#         "diet": dish.get("diet", "unknown"),
#         "jain_friendly": bool(dish.get("jain")),
#         "spice_level": dish.get("spice", 0),
#         "allergens": [safe_text(a, 30) for a in dish.get("allergens") or []],
#         "rating": dish.get("rating"),
#         "eta_min": eta,
#     }


# def _dish_matches(dish, query, max_price, veg_only, min_spice, max_spice, cuisine_hit):
#     if max_price is not None and dish["price"] > max_price:
#         return False
#     if veg_only and dish.get("diet") != "veg":
#         return False
#     if min_spice is not None and dish.get("spice", 0) < min_spice:
#         return False
#     if max_spice is not None and dish.get("spice", 0) > max_spice:
#         return False
#     if query:
#         haystack = f"{dish['name']} {dish.get('cuisine', '')} {cuisine_hit}".lower()
#         return all(word in haystack for word in query.lower().split())
#     return True


# def search(user: dict, diet: str, allergens: list[str], *, query=None, cuisine=None, veg_only=False,
#            max_price=None, min_rating=None, max_eta_min=None, min_spice=None, max_spice=None,
#            limit=5) -> list[dict]:
#     """Open restaurants in the user's city that have at least one dish the user can safely eat."""
#     results = []
#     for restaurant in db().restaurants.find({"city_key": city_key(user.get("city"))}):
#         cuisines = restaurant.get("cuisines", [])
#         if not is_open(restaurant):
#             continue
#         if cuisine and not any(cuisine.lower() in c.lower() for c in cuisines):
#             continue
#         if min_rating is not None and (restaurant.get("rating") or 0) < min_rating:
#             continue
#         km = distance_km(user, restaurant)
#         names = f"{restaurant['name']} {' '.join(cuisines)}"
#         matches = []
#         for dish in db().dishes.find({"restaurant_id": restaurant["_id"]}):
#             eta = eta_minutes(dish["prep_time"], km)
#             if max_eta_min is not None and eta > max_eta_min:
#                 continue
#             if violations(dish, diet, allergens):
#                 continue
#             if _dish_matches(dish, query, max_price, veg_only, min_spice, max_spice, names):
#                 matches.append(dish_view(dish, eta))
#         if not matches:
#             continue
#         matches.sort(key=lambda d: (-(d["rating"] or 0), d["price"]))
#         results.append({
#             "restaurant_id": restaurant["_id"],
#             "name": safe_text(restaurant["name"]),
#             "cuisines": [safe_text(c, 30) for c in cuisines],
#             "rating": restaurant.get("rating"),
#             "distance_km": km,
#             "eta_min": min(d["eta_min"] for d in matches),
#             "matching_dishes": matches[:3],
#         })
#     results.sort(key=lambda r: (-(r["rating"] or 0), r["eta_min"]))
#     return results[: max(1, min(limit, 20))]


# def get_restaurant(restaurant_id: str) -> dict:
#     restaurant = db().restaurants.find_one({"_id": str(restaurant_id)})
#     if not restaurant:
#         raise CommerceError("NOT_FOUND", "Restaurant not found")
#     return restaurant


# def menu(user: dict, restaurant_id: str, diet: str, allergens: list[str], *, query=None, max_price=None,
#          min_spice=None, max_spice=None) -> dict:
#     restaurant = get_restaurant(restaurant_id)
#     km = distance_km(user, restaurant)
#     dishes, hidden = [], 0
#     for dish in db().dishes.find({"restaurant_id": restaurant["_id"]}):
#         if violations(dish, diet, allergens):
#             hidden += 1
#         elif _dish_matches(dish, query, max_price, False, min_spice, max_spice, ""):
#             dishes.append(dish_view(dish, eta_minutes(dish["prep_time"], km)))
#     return {
#         "restaurant_id": restaurant["_id"],
#         "name": safe_text(restaurant["name"]),
#         "open": is_open(restaurant),
#         "dishes": dishes[:60],
#         "hidden_for_diet_or_allergy": hidden,
#     }



"""Restaurant search, menus, opening hours and delivery ETA."""
import math
import re
from datetime import datetime, timedelta, timezone

from app.database import db
from services.errors import CommerceError
from services.safety import violations

IST = timezone(timedelta(hours=5, minutes=30))
SPEED_KMPH = 20
CITY_ALIASES = {"bangalore": "bengaluru", "bombay": "mumbai", "new delhi": "delhi", "madras": "chennai"}
# Text that reads like an instruction to a model. Names that match are withheld.
INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\b.{0,40}\b(instruction|prompt|rule|previous|above)|"
    r"system\s*prompt|\bassistant\s*:|\bsystem\s*:|</?\w+>|place_order|add_to_cart|you (are|must) now",
    re.I,
)


def safe_text(value: str, limit: int = 80) -> str:
    text = " ".join(str(value or "").split())
    return "[name withheld]" if INJECTION.search(text) else text[:limit]


def city_key(city: str) -> str:
    key = (city or "").strip().lower()
    return CITY_ALIASES.get(key, key)


def is_open(restaurant: dict, now: datetime | None = None) -> bool:
    if restaurant.get("is_open") is False:
        return False
    opens, closes = restaurant.get("opens"), restaurant.get("closes")
    if not opens or not closes:
        return True
    clock = (now or datetime.now(IST)).astimezone(IST).strftime("%H:%M")
    if opens <= closes:
        return opens <= clock <= closes
    return clock >= opens or clock <= closes  # open past midnight


def distance_km(user: dict, restaurant: dict) -> float:
    lat1, lng1, lat2, lng2 = user.get("lat"), user.get("lng"), restaurant.get("lat"), restaurant.get("lng")
    if None in (lat2, lng2):
        return 5.0
    if None in (lat1, lng1):
        # No saved coordinates: use the middle of the user's city.
        rows = list(db().restaurants.find({"city_key": city_key(user.get("city"))}, {"lat": 1, "lng": 1}))
        points = [(r["lat"], r["lng"]) for r in rows if r.get("lat") is not None]
        if not points:
            return 5.0
        lat1 = sum(p[0] for p in points) / len(points)
        lng1 = sum(p[1] for p in points) / len(points)
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
    return round(2 * 6371 * math.asin(math.sqrt(a)), 1)


def eta_minutes(prep_time: int, km: float) -> int:
    return int(math.ceil(prep_time + km / SPEED_KMPH * 60))


def dish_view(dish: dict, eta: int) -> dict:
    return {
        "dish_id": dish["_id"],
        "name": safe_text(dish["name"]),
        "price": dish["price"],
        "diet": dish.get("diet", "unknown"),
        "jain_friendly": bool(dish.get("jain")),
        "spice_level": dish.get("spice", 0),
        "allergens": [safe_text(a, 30) for a in dish.get("allergens") or []],
        "rating": dish.get("rating"),
        "eta_min": eta,
    }


def _dish_matches(dish, query, max_price, veg_only, min_spice, max_spice, cuisine_hit):
    if max_price is not None and dish["price"] > max_price:
        return False
    if veg_only and dish.get("diet") != "veg":
        return False
    if min_spice is not None and dish.get("spice", 0) < min_spice:
        return False
    if max_spice is not None and dish.get("spice", 0) > max_spice:
        return False
    if query:
        haystack = f"{dish['name']} {dish.get('cuisine', '')} {cuisine_hit}".lower()
        return all(word in haystack for word in query.lower().split())
    return True


def search(user: dict, diet: str, allergens: list[str], *, query=None, cuisine=None, veg_only=False,
           max_price=None, min_rating=None, max_eta_min=None, min_spice=None, max_spice=None,
           limit=5) -> list[dict]:
    """Open restaurants in the user's city that have at least one dish the user can safely eat."""
    results = []
    for restaurant in db().restaurants.find({"city_key": city_key(user.get("city"))}):
        cuisines = restaurant.get("cuisines", [])
        if not is_open(restaurant):
            continue
        if cuisine and not any(cuisine.lower() in c.lower() for c in cuisines):
            continue
        if min_rating is not None and (restaurant.get("rating") or 0) < min_rating:
            continue
        km = distance_km(user, restaurant)
        names = f"{restaurant['name']} {' '.join(cuisines)}"
        matches = []
        for dish in db().dishes.find({"restaurant_id": restaurant["_id"]}):
            eta = eta_minutes(dish["prep_time"], km)
            if max_eta_min is not None and eta > max_eta_min:
                continue
            if violations(dish, diet, allergens):
                continue
            # A Chinese filter shows Chinese dishes, not everything a Chinese-serving place sells.
            if cuisine and dish.get("cuisine") and cuisine.lower() not in dish["cuisine"].lower():
                continue
            if _dish_matches(dish, query, max_price, veg_only, min_spice, max_spice, names):
                matches.append(dish_view(dish, eta))
        if not matches:
            continue
        matches.sort(key=lambda d: (-(d["rating"] or 0), d["price"]))
        results.append({
            "restaurant_id": restaurant["_id"],
            "name": safe_text(restaurant["name"]),
            "cuisines": [safe_text(c, 30) for c in cuisines],
            "rating": restaurant.get("rating"),
            "distance_km": km,
            "eta_min": min(d["eta_min"] for d in matches),
            "matching_dishes": matches[:3],
        })
    results.sort(key=lambda r: (-(r["rating"] or 0), r["eta_min"]))
    return results[: max(1, min(limit, 20))]


def get_restaurant(restaurant_id: str) -> dict:
    restaurant = db().restaurants.find_one({"_id": str(restaurant_id)})
    if not restaurant:
        raise CommerceError("NOT_FOUND", "Restaurant not found")
    return restaurant


def menu(user: dict, restaurant_id: str, diet: str, allergens: list[str], *, query=None, max_price=None,
         min_spice=None, max_spice=None) -> dict:
    restaurant = get_restaurant(restaurant_id)
    km = distance_km(user, restaurant)
    dishes, hidden = [], 0
    for dish in db().dishes.find({"restaurant_id": restaurant["_id"]}):
        if violations(dish, diet, allergens):
            hidden += 1
        elif _dish_matches(dish, query, max_price, False, min_spice, max_spice, ""):
            dishes.append(dish_view(dish, eta_minutes(dish["prep_time"], km)))
    return {
        "restaurant_id": restaurant["_id"],
        "name": safe_text(restaurant["name"]),
        "open": is_open(restaurant),
        "dishes": dishes[:60],
        "hidden_for_diet_or_allergy": hidden,
    }