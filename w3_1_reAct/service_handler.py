"""Business logic and database queries."""

from contextlib import contextmanager
from uuid import UUID

import peewee as pw
from db_schema import TABLES, CustomerTable, OrderItemTable, OrderTable
from playhouse.shortcuts import model_to_dict
from schema import Customer, CustomerCreate, Order, OrderCreate, OrderStatus

from decimal import Decimal


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


def to_order(row: OrderTable) -> Order:
    return Order.model_validate(
        model_to_dict(row, recurse=False, backrefs=False)
        | {"items": [model_to_dict(i, recurse=False) for i in row.items]}
    )


def to_customer(row: CustomerTable) -> Customer:
    return Customer.model_validate(
        model_to_dict(row) | {"orders": [to_order(o) for o in row.orders]}
    )


class OrderService:
    def __init__(self, path: str = "sap_orders.db"):
        self.db = pw.SqliteDatabase(path, pragmas={"foreign_keys": 1})
        self.db.bind(TABLES)
        with self.session():
            self.db.create_tables(TABLES)

    @contextmanager
    def session(self, *lock):
        """One connection and one transaction per operation."""
        self.db.connect(reuse_if_open=True)
        try:
            with self.db.atomic(*lock):
                yield
        finally:
            self.db.close()

    def _customer(self, customer_id: UUID) -> CustomerTable:
        row = CustomerTable.get_or_none(CustomerTable.customer_id == customer_id)
        if row is None:
            raise NotFound("Customer not found")
        return row

    def _order(self, order_id: UUID) -> OrderTable:
        row = OrderTable.get_or_none(OrderTable.order_id == order_id)
        if row is None:
            raise NotFound("Order not found")
        return row

    def create_customer(self, data: CustomerCreate) -> Customer:
        customer = Customer(**data.model_dump())
        with self.session():
            CustomerTable.create(
                **customer.model_dump(exclude={"orders", "available_credit"})
            )
        return customer

    def get_customers(self, skip: int, limit: int) -> list[Customer]:
        with self.session():
            query = (
                CustomerTable.select()
                .order_by(CustomerTable.first_name, CustomerTable.last_name)
                .offset(skip)
                .limit(limit)
            )
            return [to_customer(row) for row in query]

    def get_customer(self, customer_id: UUID) -> Customer:
        with self.session():
            return to_customer(self._customer(customer_id))

    def get_customer_by_order(self, order_id: UUID) -> Customer:
        with self.session():
            order = self._order(order_id)  # raises NotFound if missing
            return to_customer(order.customer)  # the foreign key loads the customer

    def increase_credit_limit(self, customer_id: UUID, amount: Decimal) -> Customer:
        with self.session("IMMEDIATE"):
            row = self._customer(customer_id)
            row.total_credit_limit = (
                Decimal(row.total_credit_limit) + amount
            ).quantize(Decimal("0.01"))
            row.save()
            return to_customer(row)

    def delete_customer(self, customer_id: UUID) -> None:
        with self.session():
            self._customer(customer_id).delete_instance(recursive=True)

    def create_order(self, customer_id: UUID, data: OrderCreate) -> Order:
        total = sum(i.quantity * i.unit_price for i in data.items)
        # IMMEDIATE lock: two orders cannot spend the same credit
        with self.session("IMMEDIATE"):
            customer = to_customer(self._customer(customer_id))
            status = (
                OrderStatus.OPEN
                if total <= customer.available_credit
                else OrderStatus.BLOCKED
            )
            order = Order(status=status, items=data.items)
            OrderTable.create(
                customer=customer_id, **order.model_dump(exclude={"items"})
            )
            for item in order.items:
                OrderItemTable.create(order=order.order_id, **item.model_dump())
        return order

    def get_order(self, order_id: UUID) -> Order:
        with self.session():
            return to_order(self._order(order_id))

    def get_blocked_orders(self) -> list[Order]:
        with self.session():
            query = (
                OrderTable.select()
                .where(OrderTable.status == OrderStatus.BLOCKED)
                .order_by(OrderTable.order_date)
            )
            return [to_order(row) for row in query]

    def release_blocked_order(self, order_id: UUID) -> Order:
        with self.session("IMMEDIATE"):
            print("here")
            row = self._order(order_id)
            if row.status != OrderStatus.BLOCKED:
                raise Conflict("Only blocked orders can be released")
            row.status = OrderStatus.RELEASED
            row.save()
            return to_order(row)

    def cancel_order(self, order_id: UUID) -> Order:
        with self.session("IMMEDIATE"):
            row = self._order(order_id)
            if row.status == OrderStatus.CANCELLED:
                raise Conflict("Order is already cancelled")
            row.status = OrderStatus.CANCELLED
            row.save()
            return to_order(row)


# from typing import Annotated
# from fastapi import FastAPI, APIRouter, Depends

# app = FastAPI()
# router = APIRouter(prefix="/sap", tags=["Orders"])

# # ----------- Main Class --------------
# # Create data model for customer and orders, add sql database, query the db for input

# class OrderService:
#     def __init__(self):
#         pass

#     def get_blocked_orders(self):
#         return "Getting blocked orders"

#     def release_blocked_order(self, order_id: int):
#         return f"Releasing blocked order - {order_id}"

#     def get_customer_credit_limit(self, customer_id: int):
#         return f"Customer: {customer_id} credit limit is INR 1000"


# def get_order_service() -> OrderService:
#     return OrderService()


# OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]

# # ----------- Define routes --------------


# @router.get("/")
# def show_metadata():
#     return [
#         {"path": route.path, "methods": sorted(route.methods), "name": route.name}
#         for route in router.routes
#     ]


# @router.get("/orders/blocked")
# def get_blocked_orders(service: OrderServiceDep):
#     return service.get_blocked_orders()


# # Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/sap/orders/release-order/5
# @router.post("/orders/release-order/{order_id}")
# def release_blocked_order(order_id: int, service: OrderServiceDep):
#     return service.release_blocked_order(order_id)


# @router.get("/customers/{customer_id}/credit")
# def get_customer_credit_limit(customer_id: int, service: OrderServiceDep):
#     return service.get_customer_credit_limit(customer_id=customer_id)


# app.include_router(router)
