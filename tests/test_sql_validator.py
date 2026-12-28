import pytest

from modules.policy import Policy
from modules.sql_validator import validate_sql

POLICY = Policy(allowed_tables=("clientes", "pedidos"), max_rows=100)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT nombre FROM clientes",
        "SELECT COUNT(*) AS total FROM pedidos",
        "WITH recientes AS (SELECT total FROM pedidos) SELECT total FROM recientes",
        "SELECT c.nombre, SUM(p.total) AS ventas FROM clientes c "
        "JOIN pedidos p ON p.cliente_id = c.cliente_id GROUP BY c.nombre",
    ],
)
def test_selects_validos(sql):
    result = validate_sql(sql, POLICY)
    assert result.ok, result.reason
    assert "LIMIT" in result.sql.upper()


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM clientes",
        "UPDATE clientes SET nombre = 'x'",
        "INSERT INTO clientes (nombre) VALUES ('x')",
        "ALTER TABLE clientes ADD COLUMN x INT",
        "DROP TABLE clientes",
        "SELECT nombre FROM clientes; DROP TABLE clientes",
        "SELECT * FROM clientes",
        "SELECT password_hash FROM clientes",
        "SELECT nombre FROM usuarios",
        "SELECT nombre INTO OUTFILE '/tmp/x' FROM clientes",
        "SELECT LOAD_FILE('/etc/passwd') FROM clientes",
        "SELECT SLEEP(5) FROM clientes",
        "SELECT nombre FROM otra_db.clientes",
        "",
        "esto no es sql",
    ],
)
def test_bloqueados(sql):
    result = validate_sql(sql, POLICY)
    assert not result.ok, sql


def test_limit_forzado_al_tope():
    result = validate_sql("SELECT nombre FROM clientes LIMIT 99999", POLICY)
    assert result.ok
    assert "LIMIT 100" in result.sql.upper()


def test_limit_menor_se_respeta():
    result = validate_sql("SELECT nombre FROM clientes LIMIT 5", POLICY)
    assert result.ok
    assert "LIMIT 5" in result.sql.upper()
