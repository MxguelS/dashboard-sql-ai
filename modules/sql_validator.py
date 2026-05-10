"""
Validación de seguridad de consultas SQL.
"""

from typing import Tuple
from modules.config import SQL_ALLOWED_STATEMENTS, SQL_DANGEROUS_KEYWORDS, logger


def is_sql_safe(sql_query: str, allowed_statements: set[str] | None = None) -> Tuple[bool, str]:
    """
    Valida que la consulta esté permitida y no contenga operaciones peligrosas.
    Retorna (es_segura, mensaje_o_sql_limpio).
    """
    if not sql_query or not sql_query.strip():
        return False, "La consulta SQL está vacía."

    if allowed_statements is None:
        allowed_statements = SQL_ALLOWED_STATEMENTS

    sql_clean = sql_query.strip()
    sql_upper = sql_clean.upper()

    tokens = sql_upper.split()
    if not tokens:
        return False, "La consulta SQL no contiene instrucciones válidas."

    first_token = tokens[0]
    if first_token not in allowed_statements:
        allowed = ", ".join(sorted(allowed_statements))
        return False, f"Operación no permitida: {first_token}. Solo se permiten: {allowed}."

    import re
    for keyword in SQL_DANGEROUS_KEYWORDS:
        if re.search(rf"\b{keyword}\b", sql_upper):
            return False, f"Operación no permitida detectada: {keyword}"

    logger.info("SQL validado como seguro.")
    return True, sql_clean
