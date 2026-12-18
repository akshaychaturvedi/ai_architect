from decimal import Decimal
from uuid import UUID, uuid4

from db_schema import Item, PurchaseOrder, Vendor, db
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Warehouse Peewee Procurement Service")


class CreatePORequest(BaseModel):
    item_id: UUID
    vendor_id: UUID
    order_qty: int
    reason: str

@app.get("/")
def root():
    return 'Warehouse Service'

@app.get("/items")
def list_items():
    rows = []
    for item in Item.select():
        days_cover = round(item.on_hand_quantity / max(item.daily_demand, 1), 2)
        rows.append(
            {
                "item_id": str(item.item_id),
                "item_name": item.item_name,
                "on_hand_quantity": item.on_hand_quantity,
                "daily_demand": item.daily_demand,
                "safety_stock": item.safety_stock,
                "reorder_point": item.reorder_point,
                "unit_cost": str(item.unit_cost),
                "days_of_cover": days_cover,
                "needs_reorder": item.on_hand_quantity <= item.reorder_point,
            }
        )
    return rows


@app.get("/items/{item_id}/stock")
def get_item_stock(item_id: UUID):
    item = Item.get_or_none(Item.item_id == item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    days_cover = round(item.on_hand_quantity / max(item.daily_demand, 1), 2)
    return {
        "item_id": str(item.item_id),
        "item_name": item.item_name,
        "on_hand_quantity": item.on_hand_quantity,
        "daily_demand": item.daily_demand,
        "safety_stock": item.safety_stock,
        "reorder_point": item.reorder_point,
        "unit_cost": str(item.unit_cost),
        "days_of_cover": days_cover,
        "needs_reorder": item.on_hand_quantity <= item.reorder_point,
    }


@app.get("/items/{item_id}/vendors")
def get_vendors_for_item(item_id: UUID):
    vendors = Vendor.select().where(Vendor.item_id == item_id)
    return [
        {
            "vendor_id": str(v.vendor_id),
            "item_id": str(v.item_id_id),
            "vendor_name": v.vendor_name,
            "lead_time_days": v.lead_time_days,
            "unit_price": str(v.unit_price),
            "reliability_score": str(v.reliability_score),
        }
        for v in vendors
    ]


@app.post("/purchase-orders")
def create_purchase_order(req: CreatePORequest):
    if req.order_qty <= 0:
        raise HTTPException(status_code=400, detail="order_qty must be positive")

    with db.atomic():
        item = Item.get_or_none(Item.item_id == req.item_id)
        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        vendor = Vendor.get_or_none(
            (Vendor.vendor_id == req.vendor_id) & (Vendor.item_id == req.item_id)
        )
        if not vendor:
            raise HTTPException(
                status_code=404, detail="Vendor not valid for this item"
            )

        total_amount = (
            Decimal(req.order_qty) * Decimal(str(vendor.unit_price))
        ).quantize(Decimal("0.01"))
        po = PurchaseOrder.create(
            po_id=uuid4(),
            item_id=item,
            vendor_name=vendor.vendor_name,
            order_qty=req.order_qty,
            total_amount=total_amount,
            reason=req.reason,
        )
        Item.update(on_hand_quantity=Item.on_hand_quantity + req.order_qty).where(
            Item.item_id == item.item_id
        ).execute()
        refreshed = Item.get(Item.item_id == item.item_id)

    return {
        "po_id": str(po.po_id),
        "item_id": str(item.item_id),
        "vendor_id": str(vendor.vendor_id),
        "vendor_name": vendor.vendor_name,
        "order_qty": po.order_qty,
        "total_amount": str(po.total_amount),
        "reason": po.reason,
        "updated_on_hand_quantity": refreshed.on_hand_quantity,
    }
