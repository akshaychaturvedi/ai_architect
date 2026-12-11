from uuid import uuid4
from peewee import (
    CharField,
    IntegerField,
    UUIDField,
    Model,
    ForeignKeyField,
    DateTimeField,
    DecimalField,
)


class CustomerTable(Model):
    customer_id = UUIDField(primary_key=True, default=uuid4)
    first_name = CharField()
    last_name = CharField()
    country = CharField(null=True)
    email = CharField(null=True)
    total_credit_limit = DecimalField(decimal_places=2)
    current_credit_limit = DecimalField(decimal_places=2)
    created_at = DateTimeField()

    class Meta:
        table_name = "customers"


class OrderTable(Model):
    order_id = UUIDField(primary_key=True, default=uuid4)
    customer = ForeignKeyField(CustomerTable, backref="orders")
    order_date = DateTimeField()
    status = CharField()

    class Meta:
        table_name = "orders"


class OrderItemTable(Model):
    order = ForeignKeyField(OrderTable, backref="items")
    product_id = UUIDField()
    product_name = CharField()
    quantity = IntegerField()
    unit_price = DecimalField(decimal_places=2)

    class Meta:
        table_name = "order_items"
