from datetime import UTC, datetime, timezone
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, computed_field


class OrderStatus(StrEnum):
    OPEN = "open"
    PENDING = "pending"
    BLOCKED = "blocked"
    RELEASED = "released"
    CANCELLED = "cancelled"


class OrderItem(BaseModel):
    product_id: UUID = Field(description="Unique identifier of the product")
    product_name: str = Field(description="Name of the product")
    quantity: int = Field(gt=0, description="Quantity ordered")
    unit_price: Decimal = Field(ge=0, decimal_places=2)


class OrderCreate(BaseModel):
    items: list[OrderItem] = Field(min_length=1)


class Order(BaseModel):
    order_id: UUID = Field(
        default_factory=uuid4, description="Unique identifier of the order"
    )
    order_date: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Date and time when the order was created",
    )
    status: OrderStatus = Field(description="Status of the order")
    items: list[OrderItem] = Field(
        default_factory=list, description="Items within the order"
    )


class CustomerCreate(BaseModel):
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    country: str | None = None
    email: str | None = None
    total_credit_limit: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=12, decimal_places=2
    )


class Customer(BaseModel):
    customer_id: UUID = Field(
        default_factory=uuid4, description="Unique identifier of the customer"
    )
    first_name: str = Field(description="First name of the customer")
    last_name: str = Field(description="Last name of the customer")
    country: str = Field(description="Country the customer is from")
    email: str = Field(default=None, description="Email address of the customer")
    total_credit_limit: Decimal = Field(default=Decimal("0"), ge=0, decimal_places=2)

    orders: list[Order] = Field(
        default_factory=list, description="Orders created by the customer"
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @computed_field
    @property
    def available_credit(self) -> Decimal:
        used = sum(
            (
                item.quantity * item.unit_price
                for order in self.orders
                if order.status != OrderStatus.CANCELLED
                for item in order.items
            ),
            Decimal("0"),
        )
        return self.total_credit_limit - used


class CreditSummary(BaseModel):
    customer_id: UUID
    total_credit_limit: Decimal
    available_credit: Decimal
