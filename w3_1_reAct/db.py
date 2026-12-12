from uuid import UUID

from db_schema import CustomerTable, OrderItemTable, OrderTable
from peewee import SqliteDatabase

DBCONFIG = {"sql_db_name": "customer_s4.db"}
TABLES = [CustomerTable, OrderTable, OrderItemTable]


class SQlStore:
    def __init__(self, config: dict | None = None):
        self._config = config or DBCONFIG
        self._db = SqliteDatabase(
            self._config["sql_db_name"], pragmas={"foreign_keys": 1}
        )
        self._db.bind([CustomerTable, OrderTable, OrderItemTable])

    # --- Connection & Setup ---

    def connect_sql_db(self) -> None:
        self._db.connect(reuse_if_open=True)

    def close_sql_db(self) -> None:
        if not self._db.is_closed():
            self._db.close()

    def create_tables(self) -> None:
        self._db.create_tables(TABLES)

    # --- Customers ---

    def create_customer(self, data: dict) -> CustomerTable:
        return CustomerTable.create(**data)

    def get_customer(self, customer_id: UUID | str) -> CustomerTable | None:
        return CustomerTable.get_or_none(CustomerTable.customer_id == customer_id)

    def get_customers(self) -> list[CustomerTable]:
        return list(
            CustomerTable.select().order_by(
                CustomerTable.first_name, CustomerTable.last_name
            )
        )

    def update_customer(self, customer_id: UUID | str, changes: dict) -> bool:
        if not changes:
            return False
        query = CustomerTable.update(**changes).where(
            CustomerTable.customer_id == customer_id
        )
        return query.execute() > 0

    def delete_customer(self, customer_id: UUID | str) -> bool:
        """Delete a customer along with their orders and items."""
        with self._db.atomic():
            customer = self.get_customer(customer_id)
            if customer is None:
                return False
            customer.delete_instance(recursive=True)
            return True

    # --- Orders ---

    def create_order(
        self, customer_id: UUID | str, order: dict, items: list[dict]
    ) -> OrderTable:
        """Save an order and its items together, or nothing at all."""
        with self._db.atomic():
            row = OrderTable.create(customer=customer_id, **order)
            for item in items:
                OrderItemTable.create(order=row, **item)
            return row

    def get_order(self, order_id: UUID | str) -> OrderTable | None:
        return OrderTable.get_or_none(OrderTable.order_id == order_id)

    def get_orders_by_customer_with_items(
        self, customer_id: UUID | str
    ) -> list[OrderTable]:
        orders = (
            OrderTable.select()
            .where(OrderTable.customer == customer_id)
            .order_by(OrderTable.order_date)
        )
        # prefetch must come last: it runs the queries
        return list(orders.prefetch(OrderItemTable.select()))

    def update_order_status(self, order_id: UUID | str, status: str) -> bool:
        query = OrderTable.update(status=status).where(OrderTable.order_id == order_id)
        return query.execute() > 0

    def delete_order(self, order_id: UUID | str) -> bool:
        with self._db.atomic():
            order = self.get_order(order_id)
            if order is None:
                return False
            order.delete_instance(recursive=True)
            return True
