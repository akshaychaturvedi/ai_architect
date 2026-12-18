from datetime import datetime, timezone
from uuid import uuid4

from peewee import (
    CharField,
    DateTimeField,
    DecimalField,
    ForeignKeyField,
    IntegerField,
    Model,
    SqliteDatabase,
    TextField,
    UUIDField,
)

db = SqliteDatabase(
    "warehouse.db",
    pragmas={
        "journal_mode": "wal",
        "foreign_keys": 1,
    },
)


class BaseModel(Model):
    class Meta:
        database = db


class Item(BaseModel):
    item_id = UUIDField(primary_key=True, default=uuid4)
    item_name = CharField()
    on_hand_quantity = IntegerField()
    daily_demand = IntegerField()
    safety_stock = IntegerField()
    reorder_point = IntegerField()
    unit_cost = DecimalField(decimal_places=2)

    class Meta:
        table_name = "items"


class Vendor(BaseModel):
    vendor_id = UUIDField(primary_key=True, default=uuid4)
    item_id = ForeignKeyField(
        Item, backref="vendors", column_name="item_id", on_delete="CASCADE"
    )
    vendor_name = CharField()
    lead_time_days = IntegerField()
    unit_price = DecimalField(decimal_places=2)
    reliability_score = DecimalField(decimal_places=2)

    class Meta:
        table_name = "vendors"


class PurchaseOrder(BaseModel):
    po_id = UUIDField(primary_key=True, default=uuid4)
    item_id = ForeignKeyField(
        Item, backref="po", column_name="item_id", on_delete="RESTRICT"
    )
    vendor_name = CharField()
    order_qty = IntegerField()
    total_amount = DecimalField(decimal_places=2)
    reason = TextField()
    created_at = DateTimeField(default=lambda: datetime.now(timezone.utc))

    class Meta:
        table_name = "po"


def init_db() -> None:
    db.connect(reuse_if_open=True)
    db.create_tables([Item, Vendor, PurchaseOrder])
