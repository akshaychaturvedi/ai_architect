from typing import Annotated
from fastapi import FastAPI, APIRouter, Depends

app = FastAPI()
router = APIRouter(prefix="/sap", tags=["Orders"])

# ----------- Main Class --------------
# Create data model for customer and orders, add sql database, query the db for input

class OrderService:
    def __init__(self):
        pass

    def get_blocked_orders(self):
        return "Getting blocked orders"

    def release_blocked_order(self, order_id: int):
        return f"Releasing blocked order - {order_id}"

    def get_customer_credit_limit(self, customer_id: int):
        return f"Customer: {customer_id} credit limit is INR 1000"


def get_order_service() -> OrderService:
    return OrderService()


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]

# ----------- Define routes --------------


@router.get("/")
def show_metadata():
    return [
        {"path": route.path, "methods": sorted(route.methods), "name": route.name}
        for route in router.routes
    ]


@router.get("/orders/blocked")
def get_blocked_orders(service: OrderServiceDep):
    return service.get_blocked_orders()


# Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/sap/orders/release-order/5
@router.post("/orders/release-order/{order_id}")
def release_blocked_order(order_id: int, service: OrderServiceDep):
    return service.release_blocked_order(order_id)


@router.get("/customers/{customer_id}/credit")
def get_customer_credit_limit(customer_id: int, service: OrderServiceDep):
    return service.get_customer_credit_limit(customer_id=customer_id)


app.include_router(router)
