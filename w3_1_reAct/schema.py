from datetime import UTC, datetime, timezone
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, computed_field


class OrderItem(BaseModel):
    product_id: UUID = Field(description="Unique identifier of the product")
    product_name: str = Field(description="Name of the product")
    quantity: int = Field(gt=0, description="Quantity ordered")
    unit_price: float = Field(ge=0, description="Price per unit")


class Order(BaseModel):
    order_id: UUID = Field(
        default_factory=uuid4, description="Unique identifier of the order"
    )
    order_date: datetime = Field(
        default_factory=datetime.now(UTC),
        description="Date and time when the order was created",
    )
    status: str = Field(description="Status of the order")
    items: list[OrderItem] = Field(
        default_factory=list, description="Items within the order"
    )


class Customer(BaseModel):
    customer_id: UUID = Field(
        default_factory=uuid4, description="Unique identifier of the customer"
    )
    first_name: str = Field(description="First name of the customer")
    last_name: str = Field(description="Last name of the customer")
    country: str = Field(default=None, description="Country the customer is from")
    email: str = Field(default=None, description="Email address of the customer")
    orders: list[Order] = Field(
        default_factory=list, description="Orders created by the customer"
    )
    created_at: datetime = Field(default_factory=datetime.now(timezone.utc))