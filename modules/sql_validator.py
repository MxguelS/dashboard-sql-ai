"""Validación SQL con parser real (sqlglot), no por palabras clave.

Reglas v1:
- Una sola sentencia, solo SELECT (CTEs de lectura incluidas).
- Sin INTO OUTFILE/DUMPFILE, sin funciones peligrosas (LOAD_FILE,
  SLEEP, BENCHMARK, etc.), sin comentarios que escondan payloads.
- Solo tablas permitidas por la política; columnas enmascaradas fuera.
- LIMIT forzado al tope de la política.
"""

from __future__ import annotations

from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from modules.policy import Policy

DANGEROUS_FUNCTIONS = {
    "LOAD_FILE",
    "SLEEP",
    "BENCHMARK",
    "GET_LOCK",
    "RELEASE_LOCK",
    "MASTER_POS_WAIT",
    "LOAD_DATA",
    "OUTFILE",
    "DUMPFILE",
}

# Nodos que nunca deben aparecer en una consulta de lectura.
FORBIDDEN_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.TruncateTable,
    exp.Into,
    exp.LoadData,
    exp.Cache,
    exp.Set,
    exp.Use,
    exp.Grant,
)


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    sql: str = ""
    reason: str = ""
    tables: tuple[str, ...] = ()


def validate_sql(sql: str, policy: Policy) -> ValidationResult:
    if not sql or not sql.strip():
        return ValidationResult(False, reason="La consulta SQL está vacía.")

    try:
        statements = [s for s in sqlglot.parse(sql, read="mysql") if s is not None]
    except sqlglot.errors.ParseError as exc:
        return ValidationResult(False, reason=f"SQL no parseable: {exc}")

    if len(statements) != 1:
        return ValidationResult(
            False, reason="Solo se permite una sentencia por consulta."
        )

    tree = statements[0]

    # La raíz debe ser SELECT o una CTE/UNION de SELECTs.
    root = tree
    if isinstance(root, exp.With):
        root = root.this
    if not isinstance(root, (exp.Select, exp.Union)):
        return ValidationResult(
            False,
            reason=f"Operación no permitida: {type(tree).__name__}. "
            "Solo lectura (SELECT).",
        )

    for expr in tree.walk(bfs=False):
        if isinstance(expr, FORBIDDEN_NODES):
            return ValidationResult(
                False, reason=f"Construcción no permitida: {type(expr).__name__}."
            )
        if isinstance(expr, exp.Anonymous) and expr.name.upper() in DANGEROUS_FUNCTIONS:
            return ValidationResult(
                False, reason=f"Función no permitida: {expr.name.upper()}."
            )
        fname = ""
        if isinstance(expr, exp.Func):
            fname = expr.sql(dialect="mysql").split("(")[0].strip().upper()
        if fname in DANGEROUS_FUNCTIONS:
            return ValidationResult(False, reason="Función no permitida en la consulta.")

    # Tablas referenciadas (excluye nombres de CTE).
    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    tables: list[str] = []
    for table in tree.find_all(exp.Table):
        name = table.name
        if not name or name.lower() in cte_names:
            continue
        if table.db and table.db.lower() not in ("",):
            # Sin saltos a otras bases de datos.
            return ValidationResult(
                False, reason=f"Acceso a otra base de datos no permitido: {table.db}."
            )
        tables.append(name)

    for name in tables:
        if not policy.table_allowed(name):
            return ValidationResult(
                False, reason=f"Tabla no permitida por la política: {name}."
            )

    # Columnas enmascaradas: rechazo explícito y también vía SELECT *.
    for column in tree.find_all(exp.Column):
        if column.name and policy.column_masked(column.name):
            return ValidationResult(
                False,
                reason=f"Columna protegida por la política: {column.name}.",
            )
    # SELECT * prohibido, pero COUNT(*) es legítimo.
    for node in tree.walk(bfs=False):
        if isinstance(node, exp.Star) and not isinstance(node.parent, exp.Count):
            return ValidationResult(
                False,
                reason="SELECT * no está permitido: nombra las columnas explícitamente.",
            )

    # LIMIT forzado.
    limit = tree.args.get("limit")
    current = None
    if limit is not None and isinstance(limit.expression, exp.Literal):
        try:
            current = int(limit.expression.name)
        except ValueError:
            current = None
    if current is None or current > policy.max_rows:
        tree.set("limit", exp.Limit(expression=exp.Literal.number(policy.max_rows)))

    return ValidationResult(
        True, sql=tree.sql(dialect="mysql"), tables=tuple(sorted(set(tables)))
    )


def is_sql_safe(sql: str, policy: Policy | None = None) -> tuple[bool, str]:
    """Compatibilidad con la interfaz anterior: (segura, sql o motivo)."""
    result = validate_sql(sql, policy or Policy())
    return (True, result.sql) if result.ok else (False, result.reason)
