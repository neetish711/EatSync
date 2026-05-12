from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
from uuid import UUID, uuid4
from enum import Enum


class CartStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SUBMITTED = "submitted"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class CartItem(BaseModel):
    name: str
    qty_g: Optional[float] = None
    qty_units: Optional[int] = None
    qty_description: str  # "500g" or "1 pack"
    price_inr: float
    category: str  # protein | grain | vegetable | dairy | fruit | spice | other
    instamart_item_id: Optional[str] = None
    alternatives: list[str] = []


class GroceryCart(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    week_start_date: date
    status: CartStatus = CartStatus.DRAFT
    items: list[CartItem] = []
    total_items: int = 0
    estimated_cost_inr: Optional[float] = None
    approval_sent_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    submitted_to_instamart_at: Optional[datetime] = None
    instamart_order_id: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def compute_totals(self) -> None:
        self.total_items = len(self.items)
        self.estimated_cost_inr = sum(item.price_inr for item in self.items)
