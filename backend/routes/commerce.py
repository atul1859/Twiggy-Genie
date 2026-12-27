import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from routes.auth import current_user
from services import catalog, orders
from services.errors import CommerceError

router = APIRouter(prefix="/api", tags=["Commerce"])


class CartChange(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=0, le=50)
    mode: str = "add"
    replace_cart: bool = False


class PlaceOrder(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False


@router.get("/restaurants")
def restaurants(q: str | None = None, cuisine: str | None = None, veg: bool = False,
                max_price: int | None = None, min_rating: float | None = None,
                max_eta: int | None = None, limit: int = 12, user: dict = Depends(current_user)):
    diet, allergens = orders.constraints(user)
    return catalog.search(user, diet, allergens, query=q, cuisine=cuisine, veg_only=veg,
                          max_price=max_price, min_rating=min_rating, max_eta_min=max_eta, limit=limit)


@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user: dict = Depends(current_user)):
    diet, allergens = orders.constraints(user)
    return catalog.menu(user, restaurant_id, diet, allergens)


@router.get("/cart")
def cart(user: dict = Depends(current_user)):
    return orders.view_cart(user)


@router.post("/cart/items")
def change_cart(body: CartChange, user: dict = Depends(current_user)):
    return orders.add_to_cart(user, body.dish_id, body.quantity, mode=body.mode,
                              replace_cart=body.replace_cart)


@router.delete("/cart")
def empty_cart(user: dict = Depends(current_user)):
    orders.clear_cart(user)
    return orders.view_cart(user)


@router.post("/orders/preview")
def preview(user: dict = Depends(current_user)):
    return orders.preview_order(user)


@router.post("/orders", status_code=201)
def place(body: PlaceOrder, user: dict = Depends(current_user)):
    return orders.place_order(user, body.confirmation_id, body.confirm_high_value)


@router.get("/orders")
def history(user: dict = Depends(current_user)):
    return orders.history(user)


@router.get("/orders/{order_id}")
def track(order_id: str, user: dict = Depends(current_user)):
    return orders.track_order(user, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: str, user: dict = Depends(current_user)):
    return orders.cancel_order(user, order_id)


@router.get("/orders/{order_id}/events")
async def events(order_id: str, user: dict = Depends(current_user)):
    """Live tracking over server-sent events. Ends at DELIVERED or CANCELLED."""
    try:
        orders.track_order(user, order_id)
    except CommerceError as error:
        raise HTTPException(status_code=404, detail=error.message)

    async def stream():
        last = None
        while True:
            order = orders.track_order(user, order_id)
            if order["status"] != last:
                last = order["status"]
                yield f"data: {json.dumps(order)}\n\n"
            if last in ("DELIVERED", "CANCELLED"):
                return
            await asyncio.sleep(1)

    return StreamingResponse(stream(), media_type="text/event-stream")
