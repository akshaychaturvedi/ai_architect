from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from db_schema import Item, PurchaseOrder, Vendor, db, init_db

now = datetime.now(timezone.utc)

ITEMS_DATA = [
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111101"),
        "item_name": "High-Pressure Relief Valve",
        "on_hand_quantity": 12,
        "daily_demand": 4,
        "safety_stock": 20,
        "reorder_point": 28,
        "unit_cost": Decimal("450.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111102"),
        "item_name": "PTFE Flange Gasket",
        "on_hand_quantity": 140,
        "daily_demand": 10,
        "safety_stock": 50,
        "reorder_point": 80,
        "unit_cost": Decimal("25.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111103"),
        "item_name": "Heavy-Duty Ball Bearing 6208",
        "on_hand_quantity": 18,
        "daily_demand": 6,
        "safety_stock": 24,
        "reorder_point": 36,
        "unit_cost": Decimal("120.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111104"),
        "item_name": "24V Industrial Control Relay",
        "on_hand_quantity": 85,
        "daily_demand": 5,
        "safety_stock": 25,
        "reorder_point": 40,
        "unit_cost": Decimal("65.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111105"),
        "item_name": "Optical Proximity Sensor",
        "on_hand_quantity": 9,
        "daily_demand": 3,
        "safety_stock": 15,
        "reorder_point": 22,
        "unit_cost": Decimal("190.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111106"),
        "item_name": "Braided Hydraulic Hose 1/2in",
        "on_hand_quantity": 64,
        "daily_demand": 8,
        "safety_stock": 30,
        "reorder_point": 50,
        "unit_cost": Decimal("80.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111107"),
        "item_name": "Compressed Air Line Filter",
        "on_hand_quantity": 14,
        "daily_demand": 3,
        "safety_stock": 12,
        "reorder_point": 20,
        "unit_cost": Decimal("140.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111108"),
        "item_name": "Solenoid Coil 230V AC",
        "on_hand_quantity": 52,
        "daily_demand": 4,
        "safety_stock": 18,
        "reorder_point": 28,
        "unit_cost": Decimal("95.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111109"),
        "item_name": "Conveyor Timing Belt XL",
        "on_hand_quantity": 7,
        "daily_demand": 2,
        "safety_stock": 10,
        "reorder_point": 16,
        "unit_cost": Decimal("210.00"),
    },
    {
        "item_id": UUID("11111111-1111-4111-8111-111111111110"),
        "item_name": "3-Pole Circuit Breaker 63A",
        "on_hand_quantity": 95,
        "daily_demand": 5,
        "safety_stock": 20,
        "reorder_point": 35,
        "unit_cost": Decimal("160.00"),
    },
]

VENDORS_DATA = [
    {
        "vendor_id": UUID("22222222-2222-4222-8222-222222222201"),
        "item_id": UUID("11111111-1111-4111-8111-111111111101"),
        "vendor_name": "Apex Industrial Valves",
        "lead_time_days": 3,
        "unit_price": Decimal("450.00"),
        "reliability_score": Decimal("0.94"),
    },
    {
        "vendor_id": UUID("22222222-2222-4222-8222-222222222202"),
        "item_id": UUID("11111111-1111-4111-8111-111111111103"),
        "vendor_name": "Budget Bearings Corp",
        "lead_time_days": 11,
        "unit_price": Decimal("105.00"),
        "reliability_score": Decimal("0.68"),
    },
    {
        "vendor_id": UUID("22222222-2222-4222-8222-222222222203"),
        "item_id": UUID("11111111-1111-4111-8111-111111111102"),
        "vendor_name": "SealPro Components",
        "lead_time_days": 4,
        "unit_price": Decimal("25.00"),
        "reliability_score": Decimal("0.92"),
    },
    {
        "vendor_id": UUID("22222222-2222-4222-8222-222222222204"),
        "item_id": UUID("11111111-1111-4111-8111-111111111105"),
        "vendor_name": "MechHub Automation",
        "lead_time_days": 5,
        "unit_price": Decimal("185.00"),
        "reliability_score": Decimal("0.89"),
    },
    {
        "vendor_id": UUID("22222222-2222-4222-8222-222222222205"),
        "item_id": UUID("11111111-1111-4111-8111-111111111109"),
        "vendor_name": "Gridline Power Drives",
        "lead_time_days": 6,
        "unit_price": Decimal("205.00"),
        "reliability_score": Decimal("0.87"),
    },
]

PURCHASE_ORDERS_DATA = [
    {
        "po_id": UUID("33333333-3333-4333-8333-333333333301"),
        "item_id": UUID("11111111-1111-4111-8111-111111111102"),
        "vendor_name": "SealPro Components",
        "order_qty": 100,
        "total_amount": Decimal("2500.00"),
        "reason": "Routine replenishment ahead of scheduled line maintenance",
        "created_at": now - timedelta(days=18),
    },
    {
        "po_id": UUID("33333333-3333-4333-8333-333333333302"),
        "item_id": UUID("11111111-1111-4111-8111-111111111101"),
        "vendor_name": "Apex Industrial Valves",
        "order_qty": 15,
        "total_amount": Decimal("6750.00"),
        "reason": "Safety stock top-up after high-pressure line surge",
        "created_at": now - timedelta(days=14),
    },
    {
        "po_id": UUID("33333333-3333-4333-8333-333333333303"),
        "item_id": UUID("11111111-1111-4111-8111-111111111103"),
        "vendor_name": "Budget Bearings Corp",
        "order_qty": 30,
        "total_amount": Decimal("3150.00"),
        "reason": "Batch order for bearing assembly line",
        "created_at": now - timedelta(days=10),
    },
    {
        "po_id": UUID("33333333-3333-4333-8333-333333333304"),
        "item_id": UUID("11111111-1111-4111-8111-111111111105"),
        "vendor_name": "MechHub Automation",
        "order_qty": 20,
        "total_amount": Decimal("3700.00"),
        "reason": "Replenish proximity sensors below reorder point",
        "created_at": now - timedelta(days=6),
    },
    {
        "po_id": UUID("33333333-3333-4333-8333-333333333305"),
        "item_id": UUID("11111111-1111-4111-8111-111111111109"),
        "vendor_name": "Gridline Power Drives",
        "order_qty": 12,
        "total_amount": Decimal("2460.00"),
        "reason": "Conveyor timing belt restock with HITL approval",
        "created_at": now - timedelta(days=2),
    },
]


def seed() -> None:
    init_db()
    with db.atomic():
        for row in ITEMS_DATA:
            Item.get_or_create(item_id=row["item_id"], defaults=row)
        for row in VENDORS_DATA:
            Vendor.get_or_create(vendor_id=row["vendor_id"], defaults=row)
        for row in PURCHASE_ORDERS_DATA:
            PurchaseOrder.get_or_create(po_id=row["po_id"], defaults=row)


if __name__ == "__main__":
    seed()
    print(
        f"Seeded: {Item.select().count()} items, {Vendor.select().count()} vendors, {PurchaseOrder.select().count()} POs"
    )
