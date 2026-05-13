from typing import TypedDict


class GroceryState(TypedDict):
    user_id: str
    wa_phone: str
    cart_id: str | None
    cart_items: list[dict]
    estimated_cost_inr: float
    status: str
    user_message: str
    response: str
