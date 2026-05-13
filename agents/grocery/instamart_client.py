import random
import string


class InstamartMockClient:
    """
    Mock Instamart client for Week 1 development.
    Real Swiggy Instamart API integration is planned for Month 2.
    """

    async def search_item(self, query: str) -> dict | None:
        return {
            "item_id": f"IMK_{''.join(random.choices(string.digits, k=6))}",
            "name": query,
            "price_inr": round(random.uniform(40, 300), 0),
            "available": True,
        }

    async def create_order(self, items: list[dict], address_id: str) -> dict:
        order_id = (
            "ORD_"
            + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        )
        total = sum(item.get("price_inr", 0) for item in items)
        return {
            "order_id": order_id,
            "status": "confirmed",
            "estimated_delivery": "45-60 minutes",
            "total_inr": total,
        }


instamart_client = InstamartMockClient()
