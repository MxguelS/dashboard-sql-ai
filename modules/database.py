"""
Operaciones con MySQL.
"""

import mysql.connector
import pandas as pd
from typing import Optional, Tuple
from modules.config import logger


def _connect(host: str, user: str, password: str, database: str):
    """Abre y retorna una conexión MySQL."""
    return mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        connection_timeout=5,
        autocommit=False,
    )


def test_mysql_connection(
    host: str, user: str, password: str, database: str
) -> Tuple[bool, str]:
    """Verifica que la conexión a MySQL sea válida."""
    try:
        conn = _connect(host, user, password, database)
        conn.close()
        logger.info(f"Conexión exitosa: {host}/{database}")
        return True, "Conexión exitosa"

    except mysql.connector.Error as e:
        logger.error(f"Error MySQL: {e.msg}")
        return False, f"Error MySQL: {e.msg}"

    except Exception as e:
        logger.error(f"Error inesperado: {e}")
        return False, f"Error: {e}"


def execute_sql_query(
    query: str,
    host: str,
    user: str,
    password: str,
    database: str,
) -> Tuple[bool, Optional[pd.DataFrame], str]:
    """
    Ejecuta una consulta SQL y retorna (éxito, DataFrame opcional, mensaje).
    Usa pandas para SELECT y ejecuta mutaciones para otros comandos permitidos.
    """
    try:
        query_type = query.strip().split()[0].upper()
        conn = _connect(host, user, password, database)

        if query_type == "SELECT":
            df = pd.read_sql(query, conn)
            conn.close()
            msg = f"Consulta exitosa — {len(df)} fila{'s' if len(df) != 1 else ''} encontrada{'s' if len(df) != 1 else ''}"
            logger.info(msg)
            return True, df, msg

        cursor = conn.cursor()
        cursor.execute(query)
        conn.commit()
        affected = cursor.rowcount if cursor.rowcount >= 0 else 0
        cursor.close()
        conn.close()

        if query_type in {"INSERT", "UPDATE", "DELETE"}:
            msg = f"Consulta ejecutada con éxito — {affected} fila{'s' if affected != 1 else ''} afectada{'s' if affected != 1 else ''}."
        else:
            msg = "Consulta ejecutada con éxito."

        logger.info(msg)
        return True, None, msg

    except mysql.connector.Error as e:
        logger.error(f"Error MySQL: {e.msg}")
        return False, None, f"Error MySQL: {e.msg}"

    except Exception as e:
        logger.error(f"Error ejecutando query: {e}")
        return False, None, f"Error al ejecutar consulta: {e}"


def get_tables_list(
    host: str, user: str, password: str, database: str
) -> list:
    """Retorna la lista de tablas de la base de datos."""
    try:
        conn = _connect(host, user, password, database)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """, (database,))
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        return tables

    except Exception as e:
        logger.error(f"Error obteniendo tablas: {e}")
        return []