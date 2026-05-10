"""
Configuración y constantes globales.
"""

import logging


# Logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# LM Studio 

LM_STUDIO_API_URL = "" #colocar la URL de tu instancia de LM Studio aquí
LM_STUDIO_MODEL   = "" #colocar el nombre del modelo que deseas usar aquí
DEFAULT_TIMEOUT   = 60  # segundos


# Seguridad SQL

# Segunda capa de defensa — la primera es la guardia SELECT en database.py
SQL_ALLOWED_STATEMENTS = {"SELECT"}
SQL_DANGEROUS_KEYWORDS = {
    "DROP", "TRUNCATE", "EXEC", "EXECUTE",
}
