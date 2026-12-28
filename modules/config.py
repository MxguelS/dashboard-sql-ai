"""Configuración por variables de entorno. Sin credenciales en código."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

from modules.policy import Policy, load_policy

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dashboard-sql-ai")


@dataclass(frozen=True)
class Settings:
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = ""
    mysql_password: str = ""
    mysql_database: str = ""
    mysql_ssl_ca: str = ""
    store_path: Path = Path("data/dashboard.db")
    policy: Policy = field(default_factory=Policy)

    @property
    def mysql_configured(self) -> bool:
        return bool(self.mysql_user and self.mysql_database)


def load_settings() -> Settings:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:  # python-dotenv es opcional en runtime
        pass
    return Settings(
        mysql_host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        mysql_port=int(os.getenv("MYSQL_PORT", "3306")),
        mysql_user=os.getenv("MYSQL_USER", ""),
        mysql_password=os.getenv("MYSQL_PASSWORD", ""),
        mysql_database=os.getenv("MYSQL_DATABASE", ""),
        mysql_ssl_ca=os.getenv("MYSQL_SSL_CA", ""),
        store_path=Path(os.getenv("DASHBOARD_STORE_PATH", "data/dashboard.db")),
        policy=load_policy(os.getenv("DASHBOARD_POLICY_PATH") or None),
    )
