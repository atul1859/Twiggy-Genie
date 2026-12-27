"""Load the catalogue.  python -m seed.load_dataset --dir /path/to/unzipped_dataset

Reads restaurants.json and dishes.json. Several spellings of each field are accepted.
It stops with an error if a required field cannot be found, rather than guessing.
"""
import argparse
import json
import re
from pathlib import Path

from app.database import db
from seed import sample_data
from services.catalog import city_key
from services.safety import normalize_allergens

MEAT = re.compile(r"\b(chicken|mutton|lamb|fish|prawn|shrimp|crab|beef|pork|keema|meat)\b", re.I)
SPICE_WORDS = {"none": 0, "not spicy": 0, "mild": 1, "low": 1, "medium": 2, "high": 3, "hot": 3, "spicy": 3,
               "extra hot": 3}


def pick(row: dict, *names, default=None, required=False):
    lowered = {re.sub(r"[^a-z]", "", k.lower()): v for k, v in row.items()}
    for name in names:
        value = lowered.get(re.sub(r"[^a-z]", "", name))
        if value not in (None, ""):
            return value
    if required:
        raise SystemExit(f"Missing field {names[0]!r}. Fields present: {sorted(row)}. Add the alias in load_dataset.py")
    return default


def as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [v.strip() for v in re.split(r"[,;|]", str(value)) if v.strip()]


def as_bool(value) -> bool:
    return str(value).strip().lower() in ("true", "1", "yes", "y")


def dish_diet(row: dict, name: str) -> str:
    raw = pick(row, "diet", "veg_type", "food_type", "veg_or_non_veg", "vegnonveg", "type")
    if raw is None:
        veg = pick(row, "is_veg", "veg")
        if veg is None:
            return "unknown"
        raw = "veg" if as_bool(veg) else "nonveg"
    text = re.sub(r"[^a-z]", "", str(raw).lower())
    if text in ("veg", "vegetarian", "vegan", "jain"):
        return "veg"
    if text in ("egg", "eggetarian", "containsegg"):
        return "egg"
    if text in ("nonveg", "nonvegetarian"):
        egg_only = re.search(r"\b(egg|omelette|omelet|anda)\b", name, re.I) and not MEAT.search(name)
        return "egg" if egg_only else "nonveg"
    return "unknown"


def restaurant_doc(row: dict) -> dict:
    location = pick(row, "location", default={})
    location = location if isinstance(location, dict) else {}
    city = str(pick(row, "city", default=location.get("city"), required=False) or "")
    if not city:
        raise SystemExit(f"No city for restaurant. Fields present: {sorted(row)}")
    lat = pick(row, "lat", "latitude", default=location.get("lat", location.get("latitude")))
    lng = pick(row, "lng", "lon", "longitude", default=location.get("lng", location.get("longitude")))
    closed_flag = pick(row, "is_open", "open_now")
    return {
        "_id": str(pick(row, "id", "restaurant_id", required=True)),
        "name": str(pick(row, "name", "restaurant_name", required=True)),
        "city": city, "city_key": city_key(city),
        "cuisines": as_list(pick(row, "cuisines", "cuisine")),
        "rating": float(pick(row, "rating", default=0)),
        "lat": float(lat) if lat is not None else None,
        "lng": float(lng) if lng is not None else None,
        "is_open": None if closed_flag is None else as_bool(closed_flag),
        "opens": pick(row, "opens", "open_time", "opening_time", "opens_at"),
        "closes": pick(row, "closes", "close_time", "closing_time", "closes_at"),
        "description": str(pick(row, "description", default="")),
    }


def dish_doc(row: dict) -> dict:
    name = str(pick(row, "name", "dish_name", required=True))
    spice = pick(row, "spice_level", "spice", "spiciness", default=0)
    spice = SPICE_WORDS.get(str(spice).strip().lower(), spice)
    lowered = {k.lower() for k in row}
    has_allergen_field = bool(lowered & {"allergens", "allergen"})
    diet = dish_diet(row, name)
    allergens = normalize_allergens(as_list(pick(row, "allergens", "allergen"))) if has_allergen_field else None
    if diet == "egg" and allergens is not None and "egg" not in allergens:
        allergens.append("egg")
    return {
        "_id": str(pick(row, "id", "dish_id", required=True)),
        "restaurant_id": str(pick(row, "restaurant_id", "restaurantid", required=True)),
        "name": name, "cuisine": str(pick(row, "cuisine", default="")), "diet": diet,
        "jain": as_bool(pick(row, "jain_friendly", "is_jain", "jain", default=False)),
        "spice": int(float(spice)), "allergens": allergens,
        "price": round(float(pick(row, "price", "price_inr", required=True))),
        "prep_time": int(float(pick(row, "prep_time", "prep_time_min", "prep_time_mins",
                                    "prep_time_minutes", "preparation_time", required=True))),
        "rating": float(pick(row, "rating", default=0)),
    }


def rows(folder: Path, name: str) -> list:
    matches = sorted(folder.rglob(f"*{name}*.json"))
    if not matches:
        raise SystemExit(f"No {name}.json under {folder}")
    data = json.loads(matches[0].read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data[name]


def write(restaurants: list, dishes: list) -> None:
    db().restaurants.delete_many({})
    db().dishes.delete_many({})
    db().carts.delete_many({})
    db().restaurants.insert_many(restaurants)
    db().dishes.insert_many(dishes)
    print(f"Loaded {len(restaurants)} restaurants and {len(dishes)} dishes")


def ensure_seeded() -> None:
    """On startup: load DATASET_DIR if set, else the sample data, only when the catalogue is empty."""
    from app.config import env
    if db().restaurants.count_documents({}):
        return
    folder = env("DATASET_DIR")
    if folder:
        load(Path(folder))
    else:
        print("WARNING: no DATASET_DIR, loading made-up sample data")
        write(*sample_data.build())


def load(folder: Path) -> None:
    write([restaurant_doc(r) for r in rows(folder, "restaurants")],
          [dish_doc(d) for d in rows(folder, "dishes")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", help="folder with restaurants.json and dishes.json; omit for sample data")
    args = parser.parse_args()
    load(Path(args.dir)) if args.dir else write(*sample_data.build())
