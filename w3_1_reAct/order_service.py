from functools import lru_cache
from typing import Annotated
from uuid import UUID
from decimal import Decimal

from fastapi import APIRouter, Body, Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse
from schema import CreditSummary, Customer, CustomerCreate, Order, OrderCreate
from service_handler import Conflict, NotFound, OrderService

app = FastAPI(title="SAP Orders")
router = APIRouter(prefix="/sap", tags=["Orders"])


@lru_cache
def get_order_service() -> OrderService:
    return OrderService()  # created once, on first use


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]


@app.exception_handler(NotFound)
def not_found(request: Request, exc: NotFound):
    return JSONResponse({"detail": str(exc)}, status_code=404)


@app.exception_handler(Conflict)
def conflict(request: Request, exc: Conflict):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@router.get("/")
def show_metadata():
    return [
        {"path": route.path, "methods": sorted(route.methods), "name": route.name}
        for route in router.routes
    ]


# ----------- Customers -----------


@router.post("/customers", status_code=201)
def create_customer(data: CustomerCreate, service: OrderServiceDep) -> Customer:
    return service.create_customer(data)


@router.get("/customers")
def get_customers(
    service: OrderServiceDep,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Customer]:
    return service.get_customers(skip, limit)


@router.get("/customers/{customer_id}")
def get_customer(customer_id: UUID, service: OrderServiceDep) -> Customer:
    return service.get_customer(customer_id)


@router.delete("/customers/{customer_id}", status_code=204)
def delete_customer(customer_id: UUID, service: OrderServiceDep):
    service.delete_customer(customer_id)


@router.get("/customers/{customer_id}/credit")
def get_customer_credit_limit(
    customer_id: UUID, service: OrderServiceDep
) -> CreditSummary:
    return CreditSummary.model_validate(service.get_customer(customer_id).model_dump())


@router.get("/customer_by_order/{order_id}")
def get_customer_by_order(order_id: UUID, service: OrderServiceDep) -> UUID:
    return service.get_customer_by_order(order_id=order_id).customer_id


@router.post("/customers/{customer_id}/credit/increase")
def increase_credit_limit(
    customer_id: UUID,
    amount: Annotated[Decimal, Body(embed=True, gt=0, max_digits=12, decimal_places=2)],
    service: OrderServiceDep,
) -> CreditSummary:
    customer = service.increase_credit_limit(customer_id, amount)
    return CreditSummary.model_validate(customer.model_dump())


# ----------- Orders -----------


@router.post("/customers/{customer_id}/orders", status_code=201)
def create_order(
    customer_id: UUID, data: OrderCreate, service: OrderServiceDep
) -> Order:
    return service.create_order(customer_id, data)


@router.get("/orders/blocked")  # must stay above /orders/{order_id}
def get_blocked_orders(service: OrderServiceDep) -> list[Order]:
    return service.get_blocked_orders()


@router.get("/orders/{order_id}")
def get_order(order_id: UUID, service: OrderServiceDep) -> Order:
    return service.get_order(order_id)


# Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/sap/orders/release-order/<order_id>
@router.post("/orders/release-order/{order_id}")
def release_blocked_order(order_id: UUID, service: OrderServiceDep) -> Order:
    return service.release_blocked_order(order_id)


@router.post("/orders/cancel-order/{order_id}")
def cancel_order(order_id: UUID, service: OrderServiceDep) -> Order:
    return service.cancel_order(order_id)


app.include_router(router)
