"""Cart, preview/confirm, orders and the status simulator. Every query is scoped by user id."""
import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from app import config
from app.database import db
from services import catalog
from services.errors import CommerceError
from services.safety import normalize_allergens, strictest_diet, violations

STATUSES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
CANCELLABLE = ("PLACED", "ACCEPTED")
MAX_QUANTITY = 50


def now() -> datetime:
    return datetime.now(timezone.utc)


def _cart(user_id: str) -> dict:
    return db().carts.find_one({"_id": user_id}) or {
        "_id": user_id, "restaurant_id": None, "items": {}, "diet": None, "allergens": [], "max_total": None}


def constraints(user: dict, cart: dict | None = None, diet=None, allergens=None) -> tuple[str, list[str]]:
    """Profile rules plus anything stricter said during this order. They can only tighten."""
    cart = cart or _cart(user["id"])
    combined = normalize_allergens(
        list(user.get("allergens", [])) + list(cart.get("allergens", [])) + list(allergens or []))
    return strictest_diet(user.get("diet"), cart.get("diet"), diet), combined


def _lines(cart: dict) -> list[dict]:
    lines = []
    for dish_id, quantity in cart["items"].items():
        dish = db().dishes.find_one({"_id": dish_id})
        if not dish:
            raise CommerceError("NOT_FOUND", "A dish in the cart is no longer available")
        lines.append({"dish": dish, "quantity": quantity})
    return lines


def view_cart(user: dict) -> dict:
    cart = _cart(user["id"])
    cap = cart.get("max_total") or user["budget"]
    empty = {"restaurant_id": None, "restaurant_name": None, "items": [], "total": 0,
             "budget": cap, "eta_min": None}
    if not cart["items"]:
        return empty
    restaurant = catalog.get_restaurant(cart["restaurant_id"])
    lines = _lines(cart)
    items = [{"dish_id": l["dish"]["_id"], "name": catalog.safe_text(l["dish"]["name"]),
              "quantity": l["quantity"], "unit_price": l["dish"]["price"],
              "line_total": l["dish"]["price"] * l["quantity"]} for l in lines]
    prep = max(l["dish"]["prep_time"] for l in lines)
    return {**empty, "restaurant_id": restaurant["_id"],
            "restaurant_name": catalog.safe_text(restaurant["name"]), "items": items,
            "total": sum(i["line_total"] for i in items),
            "eta_min": catalog.eta_minutes(prep, catalog.distance_km(user, restaurant))}


def add_to_cart(user: dict, dish_id: str, quantity: int = 1, *, mode="add", replace_cart=False,
                diet=None, avoid_allergens=None, max_total=None) -> dict:
    """mode="add" adds to the current quantity, mode="set" overwrites it (0 removes the dish)."""
    cart = _cart(user["id"])
    dish = db().dishes.find_one({"_id": str(dish_id)})
    if not dish:
        raise CommerceError("NOT_FOUND", "Dish not found. Use an id from search_restaurants or get_menu")
    if mode not in ("add", "set") or quantity < 0 or (mode == "add" and quantity == 0):
        raise CommerceError("BAD_QUANTITY", "Quantity must be positive (0 is allowed only with mode='set')")

    cart["diet"], cart["allergens"] = (
        strictest_diet(cart.get("diet"), diet),
        normalize_allergens(list(cart.get("allergens", [])) + list(avoid_allergens or [])))
    if max_total is not None:
        if max_total <= 0:
            raise CommerceError("BAD_BUDGET", "Budget must be positive")
        cart["max_total"] = int(max_total)

    current = cart["items"].get(dish["_id"], 0)
    wanted = current + quantity if mode == "add" else quantity

    if wanted > 0:
        if wanted > MAX_QUANTITY:
            raise CommerceError("BAD_QUANTITY", f"At most {MAX_QUANTITY} of one dish")
        rule_diet, rule_allergens = constraints(user, cart)
        problems = violations(dish, rule_diet, rule_allergens)
        if problems:
            raise CommerceError("UNSAFE_DISH", f"{catalog.safe_text(dish['name'])}: {'; '.join(problems)}")
        restaurant = catalog.get_restaurant(dish["restaurant_id"])
        if not catalog.is_open(restaurant):
            raise CommerceError("RESTAURANT_CLOSED", "That restaurant is closed right now")
        if catalog.city_key(restaurant.get("city")) != catalog.city_key(user.get("city")):
            raise CommerceError("OUT_OF_AREA", "That restaurant does not deliver to your city")
        if cart["items"] and cart["restaurant_id"] != restaurant["_id"]:
            if not replace_cart:
                raise CommerceError("DIFFERENT_RESTAURANT",
                                    "The cart has items from another restaurant. Ask the user, then pass replace_cart=true")
            cart["items"] = {}
        cart["restaurant_id"] = restaurant["_id"]
        cart["items"][dish["_id"]] = wanted
    else:
        cart["items"].pop(dish["_id"], None)

    total = sum(l["dish"]["price"] * l["quantity"] for l in _lines(cart))
    cap = cart.get("max_total") or user["budget"]
    if wanted > current and total > cap:
        raise CommerceError("OVER_BUDGET",
                            f"Cart would be ₹{total}, above the budget of ₹{cap}. "
                            "Only raise max_total if the user explicitly agrees")
    if not cart["items"]:
        cart["restaurant_id"] = None
    db().carts.replace_one({"_id": user["id"]}, cart, upsert=True)
    return view_cart(user)


def clear_cart(user: dict) -> None:
    db().carts.delete_one({"_id": user["id"]})


def set_limits(user: dict, diet=None, allergens=None, max_total=None) -> None:
    """Record limits the user stated, so items already in the cart are re-checked at preview and placement."""
    if not (diet or allergens or max_total):
        return
    cart = _cart(user["id"])
    cart["diet"] = strictest_diet(cart.get("diet"), diet)
    cart["allergens"] = normalize_allergens(list(cart.get("allergens", [])) + list(allergens or []))
    cart["max_total"] = max_total or cart.get("max_total")
    db().carts.replace_one({"_id": user["id"]}, cart, upsert=True)


def _fingerprint(view: dict, address: str) -> str:
    payload = [view["restaurant_id"], view["total"], address,
               sorted((i["dish_id"], i["quantity"], i["unit_price"]) for i in view["items"])]
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()


def _check_orderable(user: dict) -> dict:
    cart = _cart(user["id"])
    if not cart["items"]:
        raise CommerceError("EMPTY_CART", "The cart is empty")
    if not catalog.is_open(catalog.get_restaurant(cart["restaurant_id"])):
        raise CommerceError("RESTAURANT_CLOSED", "That restaurant is closed right now")
    diet, allergens = constraints(user, cart)
    for line in _lines(cart):
        problems = violations(line["dish"], diet, allergens)
        if problems:
            raise CommerceError("UNSAFE_DISH",
                                f"{catalog.safe_text(line['dish']['name'])}: {'; '.join(problems)}")
    view = view_cart(user)
    if view["total"] > view["budget"]:
        raise CommerceError("OVER_BUDGET", f"Cart is ₹{view['total']}, above the budget of ₹{view['budget']}")
    return view


def preview_order(user: dict) -> dict:
    view = _check_orderable(user)
    address = user.get("address") or user.get("city", "")
    confirmation_id = "cnf_" + secrets.token_urlsafe(18)
    expires = now() + timedelta(seconds=config.CONFIRMATION_TTL_SECONDS)
    # A new preview cancels older unused ones.
    db().confirmations.delete_many({"user_id": user["id"]})
    db().confirmations.insert_one({"_id": confirmation_id, "user_id": user["id"], "used": False,
                                   "fingerprint": _fingerprint(view, address), "expires_at": expires})
    return {**view, "confirmation_id": confirmation_id, "address": address,
            "expires_at": expires.isoformat(),
            "needs_high_value_confirmation": view["total"] > config.HIGH_VALUE_LIMIT}


def place_order(user: dict, confirmation_id: str, confirm_high_value: bool = False) -> dict:
    record = db().confirmations.find_one({"_id": confirmation_id, "user_id": user["id"]})
    if not record or record["used"]:
        raise CommerceError("INVALID_CONFIRMATION", "Unknown or already used confirmation id. Call preview_order")
    if record["expires_at"] <= now():
        raise CommerceError("CONFIRMATION_EXPIRED", "The confirmation expired. Call preview_order again")
    view = _check_orderable(user)
    address = user.get("address") or user.get("city", "")
    if _fingerprint(view, address) != record["fingerprint"]:
        raise CommerceError("CART_CHANGED", "The cart changed after the preview. Call preview_order again")
    if view["total"] > config.HIGH_VALUE_LIMIT and not confirm_high_value:
        raise CommerceError("HIGH_VALUE",
                            f"Order is ₹{view['total']}, above ₹{config.HIGH_VALUE_LIMIT}. Ask the user to confirm "
                            "a second time, then pass confirm_high_value=true")
    # Single use, atomically: two concurrent calls cannot both place the order.
    claimed = db().confirmations.find_one_and_update(
        {"_id": confirmation_id, "used": False}, {"$set": {"used": True}})
    if not claimed:
        raise CommerceError("INVALID_CONFIRMATION", "This confirmation was already used")
    order = {"_id": "TG" + secrets.token_hex(6).upper(), "user_id": user["id"], "address": address,
             "restaurant_id": view["restaurant_id"], "restaurant_name": view["restaurant_name"],
             "items": view["items"], "total": view["total"], "eta_min": view["eta_min"],
             "placed_at": now(), "cancelled": False}
    db().orders.insert_one(order)
    clear_cart(user)
    return order_view(order)


def order_status(order: dict, at: datetime | None = None) -> str:
    """The simulator: status is derived from elapsed time, so it survives restarts."""
    if order["cancelled"]:
        return "CANCELLED"
    elapsed = ((at or now()) - order["placed_at"]).total_seconds()
    step = int(elapsed // max(config.ORDER_STEP_SECONDS, 1))
    return STATUSES[min(max(step, 0), len(STATUSES) - 1)]


def order_view(order: dict) -> dict:
    return {"order_id": order["_id"], "status": order_status(order),
            "restaurant_id": order["restaurant_id"], "restaurant_name": order["restaurant_name"],
            "items": order["items"], "total": order["total"], "eta_min": order["eta_min"],
            "placed_at": order["placed_at"].isoformat()}


def _order(user: dict, order_id: str | None) -> dict:
    query = {"user_id": user["id"]}
    if order_id:
        query["_id"] = order_id
    found = list(db().orders.find(query).sort("placed_at", -1).limit(1))
    if not found:
        raise CommerceError("NOT_FOUND", "Order not found")
    return found[0]


def track_order(user: dict, order_id: str | None = None) -> dict:
    return order_view(_order(user, order_id))


def cancel_order(user: dict, order_id: str) -> dict:
    order = _order(user, order_id)
    status = order_status(order)
    if status not in CANCELLABLE:
        raise CommerceError("CANNOT_CANCEL", f"An order that is {status} cannot be cancelled")
    db().orders.update_one({"_id": order["_id"], "user_id": user["id"]}, {"$set": {"cancelled": True}})
    return order_view({**order, "cancelled": True})


def history(user: dict, limit: int = 10) -> list[dict]:
    rows = db().orders.find({"user_id": user["id"]}).sort("placed_at", -1).limit(limit)
    return [order_view(o) for o in rows]
