from uuid import UUID

from peewee import SqliteDatabase
from db_schema import Item, Vendor, PurchaseOrder

DBCONFIG = {"sql_db_name": "warehouse.db"}
TABLES = [Item, Vendor, PurchaseOrder]


class DatabaseStore:
    def __init__(self, config: dict | None = None):
        self._config = config or DBCONFIG
        self._db = SqliteDatabase(
            self._config["sql_db_name"], pragmas={"foreign_keys": 1}
        )
        self._db.bind([Item, Vendor, PurchaseOrder])

    # --- Connection & Setup ---

    def connect_sql_db(self) -> None:
        self._db.connect(reuse_if_open=True)

    def close_sql_db(self) -> None:
        if not self._db.is_closed():
            self._db.close()

    def create_tables(self) -> None:
        self._db.create_tables(TABLES)

    # --- Item ---
    
