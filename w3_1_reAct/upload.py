"""Add 10 sample customers with orders. Run once: python seed.py"""
from uuid import NAMESPACE_DNS, uuid5

from models import CustomerCreate, OrderCreate, OrderItem
from service import OrderService

PRODUCTS = {"Pump": "5000.00", "Valve": "1200.00", "Motor": "15000.00", "Bearing": "350.00"}

# first name, last name, country, credit limit, orders as (product, quantity)
CUSTOMERS = [
    ("Asha", "Rao", "IN", "100000", [("Pump", 4), ("Valve", 10)]),
    ("Ravi", "Kumar", "IN", "20000", [("Motor", 2)]),
    ("Meera", "Nair", "IN", "50000", [("Bearing", 40)]),
    ("John", "Smith", "US", "75000", [("Motor", 3), ("Motor", 3)]),
    ("Emma", "Brown", "GB", "30000", [("Valve", 5)]),
    ("Lukas", "Weber", "DE", "60000", [("Pump", 6), ("Motor", 3)]),
    ("Sofia", "Garcia", "ES", "10000", [("Pump", 3)]),
    ("Kenji", "Sato", "JP", "90000", [("Motor", 4), ("Bearing", 20)]),
    ("Fatima", "Ali", "AE", "40000", []),
    ("Chen", "Wei", "SG", "25000", [("Valve", 8), ("Pump", 5)]),
]


def item(product: str, quantity: int) -> OrderItem:
    return OrderItem(
        product_id=uuid5(NAMESPACE_DNS, product),  # same ID per product
        product_name=product,
        quantity=quantity,
        unit_price=PRODUCTS[product],
    )


def seed(service: OrderService) -> None:
    if service.get_customers(skip=0, limit=1):
        print("Database already has customers; nothing added.")
        return
    for first, last, country, limit, orders in CUSTOMERS:
        customer = service.create_customer(CustomerCreate(
            first_name=first,
            last_name=last,
            country=country,
            email=f"{first}.{last}@example.com".lower(),
            total_credit_limit=limit,
        ))
        for product, quantity in orders:  # one order per entry
            service.create_order(
                customer.customer_id, OrderCreate(items=[item(product, quantity)])
            )
    print(f"Added {len(CUSTOMERS)} customers.")
    print(f"Blocked orders: {len(service.get_blocked_orders())}")


if __name__ == "__main__":
    seed(OrderService())