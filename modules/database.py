"""Adaptador MySQL de solo lectura.

La IA nunca toca esto: solo el servidor MCP, con credenciales locales
que jamás salen del proceso. Se recomienda un usuario MySQL con grants
SELECT mínimos como última capa de defensa.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from modules.config import Settings, logger


class DatabaseError(RuntimeError):
    pass


class MySQLAdapter:
    def __init__(self, settings: Settings):
        self.settings = settings

    @contextmanager
    def _connect(self) -> Iterator:
        if not self.settings.mysql_configured:
            raise DatabaseError(
                "MySQL no configurado: define MYSQL_USER y MYSQL_DATABASE "
                "(ver .env.example)."
            )
        import mysql.connector

        kwargs = dict(
            host=self.settings.mysql_host,
            port=self.settings.mysql_port,
            user=self.settings.mysql_user,
            password=self.settings.mysql_password,
            database=self.settings.mysql_database,
            connection_timeout=5,
            autocommit=True,
        )
        if self.settings.mysql_ssl_ca:
            kwargs["ssl_ca"] = self.settings.mysql_ssl_ca
            kwargs["ssl_verify_cert"] = True
        conn = mysql.connector.connect(**kwargs)
        try:
            yield conn
        finally:
            conn.close()

    def _fetch(self, sql: str, params: tuple = ()) -> list[dict]:
        import mysql.connector

        try:
            with self._connect() as conn:
                cursor = conn.cursor(dictionary=True)
                try:
                    # Timeout de ejecución del lado del servidor.
                    timeout_ms = self.settings.policy.query_timeout_seconds * 1000
                    cursor.execute(f"SET SESSION MAX_EXECUTION_TIME = {int(timeout_ms)}")
                    cursor.execute(sql, params)
                    return cursor.fetchall()
                finally:
                    cursor.close()
        except DatabaseError:
            raise
        except mysql.connector.Error as exc:
            logger.error("Error MySQL: %s", exc.msg)
            raise DatabaseError(f"Error MySQL: {exc.msg}") from exc

    def test_connection(self) -> tuple[bool, str]:
        try:
            self._fetch("SELECT 1 AS ok")
            return True, "Conexión exitosa"
        except DatabaseError as exc:
            return False, str(exc)

    def list_tables(self) -> list[str]:
        rows = self._fetch(
            "SELECT TABLE_NAME AS name FROM INFORMATION_SCHEMA.TABLES "
            "WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE' "
            "ORDER BY TABLE_NAME",
            (self.settings.mysql_database,),
        )
        return [r["name"] for r in rows]

    def describe_table(self, table: str) -> dict:
        columns = self._fetch(
            "SELECT COLUMN_NAME AS name, COLUMN_TYPE AS type, "
            "IS_NULLABLE AS nullable, COLUMN_KEY AS col_key "
            "FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s "
            "ORDER BY ORDINAL_POSITION",
            (self.settings.mysql_database, table),
        )
        relations = self._fetch(
            "SELECT COLUMN_NAME AS column_name, "
            "REFERENCED_TABLE_NAME AS ref_table, "
            "REFERENCED_COLUMN_NAME AS ref_column "
            "FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s "
            "AND REFERENCED_TABLE_NAME IS NOT NULL",
            (self.settings.mysql_database, table),
        )
        return {"table": table, "columns": columns, "relations": relations}

    def run_select(self, sql: str, max_rows: int) -> tuple[list[str], list[dict]]:
        rows = self._fetch(sql)
        rows = rows[:max_rows]
        columns = list(rows[0].keys()) if rows else []
        clean = [
            {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in r.items()}
            for r in rows
        ]
        return columns, clean

    def explain(self, sql: str) -> list[dict]:
        return self._fetch(f"EXPLAIN {sql}")
