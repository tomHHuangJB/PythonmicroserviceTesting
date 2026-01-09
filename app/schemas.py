from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class OrderStatus(str, Enum):
    created = "CREATED"
    cancelled = "CANCELLED"


class ItemCreate(BaseModel):
    # SKU is a product identifier; qty must be at least 1.
    sku: str = Field(..., min_length=1)
    qty: int = Field(..., ge=1)

    @field_validator("sku")
    @classmethod
    def sku_no_nul(cls, value: str) -> str:
        if "\x00" in value:
            raise ValueError("sku cannot contain NUL")
        return value


class OrderCreate(BaseModel):
    # customer_id identifies who placed the order.
    customer_id: str = Field(..., min_length=1)
    # At least one item is required for an order.
    items: list[ItemCreate] = Field(..., min_length=1)

    @field_validator("customer_id")
    @classmethod
    def customer_id_not_blank(cls, value: str) -> str:
        # Reject strings that are only whitespace.
        if not value.strip():
            raise ValueError("customer_id cannot be blank")
        if "\x00" in value:
            raise ValueError("customer_id cannot contain NUL")
        return value


class OrderItemResponse(BaseModel):
    # This mirrors the persisted order item shape for API responses.
    sku: str
    qty: int


class OrderResponse(BaseModel):
    # The response includes order metadata and all items.
    id: int
    customer_id: str
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]


class OrderUpdate(BaseModel):
    # Allow updating status for now (e.g., cancel).
    status: OrderStatus


class OrderListResponse(BaseModel):
    # Paginated list response.
    items: list[OrderResponse]
    total: int
    limit: int
    offset: int
