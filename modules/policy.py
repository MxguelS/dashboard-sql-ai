"""Política de acceso: qué puede ver y pedir la IA.

La política vive en un archivo TOML local (nunca en el repo con datos
reales) y es la segunda capa de defensa tras el usuario MySQL de solo
lectura. Si no hay archivo, se usa una política conservadora por defecto.
"""

from __future__ import annotations

import fnmatch
import tomllib
from dataclasses import dataclass
from pathlib import Path

# Patrones de columnas sensibles: se enmascaran en el esquema y se
# rechazan en consultas. Es por patrón, no por nombre exacto, para que
# `password_hash` o `api_token` también queden fuera.
DEFAULT_MASKED_PATTERNS = (
    "*password*",
    "*passwd*",
    "*token*",
    "*secret*",
    "*hash*",
    "*api_key*",
    "*private_key*",
    "*credit_card*",
    "*card_number*",
    "*cvv*",
    "*ssn*",
)


@dataclass(frozen=True)
class Policy:
    """Reglas de acceso para el cliente IA."""

    # Vacío = todas las tablas salvo las denegadas.
    allowed_tables: tuple[str, ...] = ()
    denied_tables: tuple[str, ...] = ()
    masked_column_patterns: tuple[str, ...] = DEFAULT_MASKED_PATTERNS
    max_rows: int = 500
    query_timeout_seconds: int = 10

    def table_allowed(self, table: str) -> bool:
        name = table.lower()
        if any(fnmatch.fnmatch(name, p.lower()) for p in self.denied_tables):
            return False
        if not self.allowed_tables:
            return True
        return any(fnmatch.fnmatch(name, p.lower()) for p in self.allowed_tables)

    def column_masked(self, column: str) -> bool:
        name = column.lower()
        return any(
            fnmatch.fnmatch(name, p.lower()) for p in self.masked_column_patterns
        )


def load_policy(path: str | Path | None) -> Policy:
    """Carga la política desde TOML; sin ruta devuelve la conservadora."""
    if not path:
        return Policy()
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    section = data.get("policy", data)
    patterns = section.get("masked_column_patterns")
    return Policy(
        allowed_tables=tuple(section.get("allowed_tables", ())),
        denied_tables=tuple(section.get("denied_tables", ())),
        masked_column_patterns=(
            tuple(patterns) if patterns is not None else DEFAULT_MASKED_PATTERNS
        ),
        max_rows=int(section.get("max_rows", 500)),
        query_timeout_seconds=int(section.get("query_timeout_seconds", 10)),
    )
