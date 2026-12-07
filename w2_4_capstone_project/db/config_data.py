from dataclasses import dataclass

from config.params import SQL_DB_NAME, SQL_DB_PATH


@dataclass(frozen=True)
class DBConfig:
    sql_db_name: int = SQL_DB_NAME
    sql_db_path: int = SQL_DB_PATH
