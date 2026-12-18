from uuid import uuid4
from datetime import datetime, timezone

from peewee import (
    CharField,
    DateTimeField,
    DecimalField,
    TextField,
    ForeignKeyField,
    IntegerField,
    Model,
    UUIDField,
    FloatField,
)


class Item(Model):
    item_id = UUIDField(primary_key=True, default=uuid4)
    item_name = CharField()
    on_hand_quantity = IntegerField()
    daily_demand = IntegerField()
    safety_stock = IntegerField()
    reorder_point = IntegerField()
    unit_cost = DecimalField(decimal_places=2)

    class Meta:
        table_name = "items"


class Vendor(Model):
    vendor_id = UUIDField(primary_key=True, default=uuid4)
    item = ForeignKeyField(Item, backref="vendors")
    vendor_name = CharField()
    lead_time_days = IntegerField()
    unit_price = DecimalField(decimal_places=2)
    reliability_score = DecimalField(decimal_places=2)

    class Meta:
        table_name = "vendors"


class PurchaseOrder(Model):
    po_id = UUIDField(primary_key=True, default=uuid4)
    item = ForeignKeyField(Item, backref="po")
    vendor_name = CharField()
    order_qty = IntegerField()
    total_amount = DecimalField(decimal_places=2)
    reason = TextField()
    created_at = DateTimeField(default=lambda: datetime.now(timezone.utc))

    class Meta:
        table_name = "po"
