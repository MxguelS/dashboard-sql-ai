"""
Integración con LM Studio — optimizado para Qwen2.5-Coder-7B-Instruct.
"""

import re
import requests
import traceback
from typing import Tuple
from modules.config import LM_STUDIO_API_URL, LM_STUDIO_MODEL, DEFAULT_TIMEOUT, logger


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_sql(raw: str) -> str:
    """
    Extrae el SQL de la respuesta del modelo.
    Qwen2.5-Coder suele devolver el SQL dentro de bloques ```sql ... ```
    o directamente como texto plano.
    """
    # Intentar extraer bloque ```sql ... ```
    match = re.search(r"```sql\s*(.*?)```", raw, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # Intentar extraer bloque ``` ... ```
    match = re.search(r"```\s*(.*?)```", raw, re.DOTALL)
    if match:
        return match.group(1).strip()

    return raw.strip()


# Validación básica de SQL generado (solo SELECT, no vacío)
def _clean_sql(sql: str) -> str:
    sql = sql.strip()
    if not sql.endswith(";"):
        sql += ";"
    return sql


def _is_valid_sql(sql: str, allowed_verbs: set[str] | None = None) -> bool:
    """Verifica que el SQL tenga contenido real y comience con una operación permitida."""
    if allowed_verbs is None:
        allowed_verbs = {"SELECT"}

    core = sql.strip().rstrip(";").strip()
    if not core:
        return False

    tokens = core.upper().split()
    if not tokens:
        return False

    return tokens[0] in allowed_verbs and len(tokens) >= 2


# Conexión

def test_lm_studio_connection() -> Tuple[bool, str]:
    """Verifica que LM Studio esté corriendo y el modelo cargado."""
    try:
        response = requests.get(f"{LM_STUDIO_API_URL}/models", timeout=5)
        if response.status_code == 200:
            models = response.json().get("data", [])
            loaded = [m["id"] for m in models]
            logger.info(f"Modelos disponibles: {loaded}")
            if any(LM_STUDIO_MODEL in m for m in loaded):
                logger.info("Conexión con LM Studio exitosa")
                return True, "LM Studio conectado"
            return True, f"Conectado — modelo activo: {loaded[0] if loaded else 'ninguno'}"
        return False, f"LM Studio respondió con status {response.status_code}"

    except requests.exceptions.ConnectionError:
        return False, "No se pudo conectar a LM Studio (¿está corriendo en localhost:1234?)"
    except Exception as e:
        return False, f"Error: {e}"


# Generación SQL

def generate_sql_with_onesql(
    user_question: str,
    schema_create_statements: str,
    allowed_verbs: set[str] | None = None,
) -> Tuple[bool, str, str]:
    """
    Genera SQL usando Qwen2.5-Coder-7B-Instruct.
    Este modelo usa formato chat estándar
    con system prompt + pregunta del usuario.
    """
    if allowed_verbs is None:
        allowed_verbs = {"SELECT"}

    allowed_text = ", ".join(sorted(allowed_verbs))
    system_prompt = f"""Eres un experto en bases de datos MySQL. Tu única tarea es generar consultas SQL precisas.

ESQUEMA DE LA BASE DE DATOS:
{schema_create_statements}

REGLAS ESTRICTAS:
- Responde ÚNICAMENTE con la consulta SQL dentro de un bloque ```sql
- La consulta DEBE ser un SQL válido para MySQL/MariaDB
- Solo puedes usar estas operaciones: {allowed_text}
- Usa solo las tablas y columnas que existen en el esquema
- Usa JOINs explícitos cuando necesites combinar tablas
- No añadas explicaciones, comentarios ni texto fuera del bloque SQL"""

    logger.info(f"Pregunta: {user_question}")
    logger.info(f"Longitud del schema: {len(schema_create_statements)} chars")

    try:
        response = requests.post(
            f"{LM_STUDIO_API_URL}/chat/completions",
            json={
                "model": LM_STUDIO_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_question},
                ],
                "temperature": 0.1,
                "max_tokens": 1024, #quen2.5-coder-7b-instruct tiene una capacidad maxima de 32k tokens
                "top_p": 0.95,
            },
            timeout=DEFAULT_TIMEOUT,
        )

        if response.status_code != 200:
            msg = f"Error LM Studio: HTTP {response.status_code} — {response.text[:200]}"
            logger.error(msg)
            return False, "", msg

        raw = response.json()["choices"][0]["message"]["content"].strip()
        logger.info(f"Respuesta cruda: '{raw[:400]}'")

        if not raw:
            logger.warning("El modelo devolvió respuesta vacía.")
            return False, "", "El modelo no generó ninguna respuesta."

        sql = _clean_sql(_extract_sql(raw))
        logger.info(f"SQL extraído: '{sql}'")

        if not _is_valid_sql(sql, allowed_verbs):
            logger.warning(f"SQL inválido: '{sql}'")
            return False, f"SQL generado no válido: '{sql}'"

        return True, sql, ""

    except requests.exceptions.Timeout:
        msg = f"El modelo tardó más de {DEFAULT_TIMEOUT}s en responder."
        logger.error(msg)
        return False, "", msg

    except Exception as e:
        logger.error(traceback.format_exc())
        return False, "", f"Error al generar SQL: {e}"


def generate_sql_fallback(
    user_question: str,
    schema_description: str,
    allowed_verbs: set[str] | None = None,
) -> Tuple[bool, str, str]:
    """
    Fallback con temperatura más alta y prompt más explícito.
    Se activa cuando el intento principal falla.
    """
    if allowed_verbs is None:
        allowed_verbs = {"SELECT"}

    allowed_text = ", ".join(sorted(allowed_verbs))
    system_prompt = f"""Genera SOLO una consulta SQL válida para MySQL.
No escribas nada más que el SQL.
Solo puedes usar estas operaciones: {allowed_text}

Esquema:
{schema_description[:1500]}"""

    logger.info("Usando fallback para generar SQL.")

    try:
        response = requests.post(
            f"{LM_STUDIO_API_URL}/chat/completions",
            json={
                "model": LM_STUDIO_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": f"SQL para: {user_question}"},
                ],
                "temperature": 0.3,
                "max_tokens": 1024,
            },
            timeout=DEFAULT_TIMEOUT,
        )

        if response.status_code != 200:
            return False, "", f"Error HTTP {response.status_code}"

        raw = response.json()["choices"][0]["message"]["content"].strip()
        logger.info(f"Respuesta cruda del fallback: '{raw[:300]}'")

        if not raw:
            return False, "", "El fallback no generó ninguna respuesta."

        sql = _clean_sql(_extract_sql(raw))

        if not _is_valid_sql(sql, allowed_verbs):
            return False, f"Fallback generó SQL inválido: '{sql}'"

        logger.info(f"SQL del fallback: '{sql}'")
        return True, sql, ""

    except Exception as e:
        logger.error(f"Error en fallback: {e}")
        return False, "", str(e)