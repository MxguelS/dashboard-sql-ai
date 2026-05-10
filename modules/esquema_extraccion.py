"""
Extracción del esquema de base de datos para Text-to-SQL.
Optimizado para modelos como Qwen2.5-Coder y OneSQL.
"""

import mysql.connector
from modules.config import logger


# Columnas sensibles que no necesita ver el LLM
EXCLUDED_COLUMNS = {
    "password", "token", "access_token",
    "refresh_token", "image", "photo",
    "avatar", "blob", "hash"
}


def get_schema_as_create_statements(
    host: str,
    user: str,
    password: str,
    database: str
) -> str:
    """
    Retorna el esquema completo en formato CREATE TABLE,
    con FKs, sample rows limpias e instrucciones para el LLM.
    """
    try:
        conn = mysql.connector.connect(
            host=host, user=user,
            password=password, database=database
        )
        cursor = conn.cursor(dictionary=True)

        # Obtener tablas
        cursor.execute("""
            SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """, (database,))

        tables = [row["TABLE_NAME"] for row in cursor.fetchall()]

        if not tables:
            return "No se encontraron tablas en la base de datos."

        schema_parts = []
        relationships = []

        for table in tables:

            # Columnas
            cursor.execute("""
                SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY, EXTRA
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                ORDER BY ORDINAL_POSITION
            """, (database, table))

            columns = cursor.fetchall()
            valid_cols = []
            col_defs = []

            for col in columns:
                if col["COLUMN_NAME"].lower() in EXCLUDED_COLUMNS:
                    continue

                valid_cols.append(col["COLUMN_NAME"])
                definition = f"    {col['COLUMN_NAME']} {col['COLUMN_TYPE']}"

                if col["IS_NULLABLE"] == "NO":
                    definition += " NOT NULL"
                if col["COLUMN_KEY"] == "PRI":
                    definition += " PRIMARY KEY"
                if col["EXTRA"] == "auto_increment":
                    definition += " AUTO_INCREMENT"

                col_defs.append(definition)

            # Foreign Keys
            cursor.execute("""
                SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                AND REFERENCED_TABLE_NAME IS NOT NULL
            """, (database, table))

            for fk in cursor.fetchall():
                col_defs.append(
                    f"    FOREIGN KEY ({fk['COLUMN_NAME']}) "
                    f"REFERENCES {fk['REFERENCED_TABLE_NAME']}({fk['REFERENCED_COLUMN_NAME']})"
                )
                relationships.append(
                    f"-- {table}.{fk['COLUMN_NAME']} → "
                    f"{fk['REFERENCED_TABLE_NAME']}.{fk['REFERENCED_COLUMN_NAME']}"
                )

            create_stmt = f"CREATE TABLE {table} (\n"
            create_stmt += ",\n".join(col_defs)
            create_stmt += "\n);"

            # Sample rows (solo primeras 2, solo primeras 4 columnas)
            try:
                if valid_cols:
                    sample_cols = ", ".join(valid_cols[:4])
                    cursor.execute(f"SELECT {sample_cols} FROM {table} LIMIT 2")

                    rows = cursor.fetchall()
                    if rows:
                        samples = []
                        for row in rows:
                            values = []
                            for v in row.values():
                                if v is None:
                                    values.append("NULL")
                                elif isinstance(v, str):
                                    values.append(f"'{v[:40].replace(chr(10), ' ')}'")
                                else:
                                    values.append(str(v))
                            samples.append("-- (" + ", ".join(values) + ")")

                        create_stmt += "\n-- Sample rows:\n" + "\n".join(samples)

            except Exception as e:
                logger.warning(f"Sin samples para {table}: {e}")

            schema_parts.append(create_stmt)

        # Relaciones
        rel_block = ""
        if relationships:
            rel_block = "\n\n-- Relationships:\n" + "\n".join(relationships)

        # Instrucciones para el LLM
        instructions = """

-- Instructions for the model:
-- · Return ONLY valid MySQL SQL, no explanations
-- · Use only the tables and columns listed above
-- · Never invent columns or tables
-- · Use explicit JOINs, never implicit
-- · Use aliases when joining multiple tables
"""

        result = (
            f"-- Database: {database} (MySQL)\n\n"
            + "\n\n".join(schema_parts)
            + rel_block
            + instructions
        )

        logger.info(f"Schema generado: {len(tables)} tablas")
        conn.close()
        return result

    except Exception as e:
        logger.error(f"Error obteniendo schema: {e}")
        return f"Error al obtener esquema: {e}"