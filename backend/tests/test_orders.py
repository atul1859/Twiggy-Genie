from datetime import timedelta

from app.database import db
from services import orders


def cheap_dish(server, headers, **params):
    result = server.get("/api/restaurants", headers=headers, params=params).json()
    return result[0]["matching_dishes"][0]


def add(server, headers, dish_id, **extra):
    return server.post("/api/cart/items", headers=headers, json={"dish_id": dish_id, **extra})


def test_lifecycle_and_single_use(server, new_user):
    headers, user = new_user()
    add(server, headers, cheap_dish(server, headers)["dish_id"])
    preview = server.post("/api/orders/preview", headers=headers).json()
    body = {"confirmation_id": preview["confirmation_id"]}
    order = server.post("/api/orders", headers=headers, json=body).json()
    assert order["status"] == "PLACED"
    assert server.post("/api/orders", headers=headers, json=body).json()["code"] == "INVALID_CONFIRMATION"
    stored = db().orders.find_one({"_id": order["order_id"]})
    later = stored["placed_at"] + timedelta(seconds=200)
    assert orders.order_status(stored, later) == "DELIVERED"


def test_expired_and_changed_cart(server, new_user):
    headers, _ = new_user()
    dish = cheap_dish(server, headers, max_price=200)["dish_id"]
    add(server, headers, dish)
    cid = server.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    add(server, headers, dish)
    assert server.post("/api/orders", headers=headers, json={"confirmation_id": cid}).json()["code"] == "CART_CHANGED"
    cid = server.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    db().confirmations.update_one({"_id": cid}, {"$set": {"expires_at": orders.now() - timedelta(seconds=1)}})
    reply = server.post("/api/orders", headers=headers, json={"confirmation_id": cid}).json()
    assert reply["code"] == "CONFIRMATION_EXPIRED"


def test_users_are_isolated(server, new_user):
    first, _ = new_user()
    second, _ = new_user()
    add(server, first, cheap_dish(server, first)["dish_id"])
    cid = server.post("/api/orders/preview", headers=first).json()["confirmation_id"]
    assert server.post("/api/orders", headers=second, json={"confirmation_id": cid}).status_code == 409
    order = server.post("/api/orders", headers=first, json={"confirmation_id": cid}).json()
    assert server.get(f"/api/orders/{order['order_id']}", headers=second).status_code == 404
    assert server.get("/api/cart", headers=second).json()["items"] == []


def test_allergen_diet_budget_and_closed(server, new_user):
    headers, _ = new_user(diet="veg", allergens=["peanut"])
    assert add(server, headers, "r00-d5").json()["code"] == "UNSAFE_DISH"   # peanut chaat
    assert add(server, headers, "r00-d11").json()["code"] == "UNSAFE_DISH"  # chicken biryani
    assert add(server, headers, "r00-d0", quantity=3).json()["code"] == "OVER_BUDGET"
    safe = db().dishes.find_one({"restaurant_id": "r05", "diet": "veg", "allergens": []})
    assert add(server, headers, safe["_id"]).json()["code"] == "RESTAURANT_CLOSED"


def test_high_value_needs_second_confirmation(server, new_user):
    headers, _ = new_user(budget=10000)
    add(server, headers, "r00-d0", quantity=10)
    preview = server.post("/api/orders/preview", headers=headers).json()
    body = {"confirmation_id": preview["confirmation_id"]}
    assert server.post("/api/orders", headers=headers, json=body).json()["code"] == "HIGH_VALUE"
    assert server.post("/api/orders", headers=headers, json={**body, "confirm_high_value": True}).status_code == 201


def test_mcp_needs_a_token(server):
    assert server.post("/mcp", json={}).status_code == 401
    assert server.post("/mcp", json={}, headers={"Authorization": "Bearer nope"}).status_code == 401
