"""Global configuration for zx_flow.

Loads settings from environment variables and YAML config files.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

import yaml

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
CONFIG_DIR = PACKAGE_ROOT / "config"

# HX_PC-PRCS-DATA project root (adjust via env if needed)
DATA_PROJECT_ROOT = Path(
    os.environ.get(
        "ZX_DATA_ROOT",
        str(PROJECT_ROOT.parent / "HX_PC-PRCS-DATA"),
    )
)


def _ensure_in_sys_path(p: Path) -> None:
    import sys
    s = str(p.resolve())
    if s not in sys.path:
        sys.path.insert(0, s)


# Make DATA project importable
_ensure_in_sys_path(DATA_PROJECT_ROOT)

# ---------------------------------------------------------------------------
# DB connection (loaded from config/database.yaml, env overrides)
# ---------------------------------------------------------------------------

def _load_db_config() -> dict:
    path = CONFIG_DIR / "database.yaml"
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def get_db_conn_str() -> str:
    """Build DB connection string from database.yaml, with env overrides.

    Priority: ZX_FLOW_DB (full string) > individual ZX_DB_* env vars > YAML.
    """
    full_override = os.environ.get("ZX_FLOW_DB")
    if full_override:
        return full_override

    cfg = _load_db_config().get("source", {})
    host = os.environ.get("ZX_DB_HOST", cfg.get("host", "localhost"))
    port = os.environ.get("ZX_DB_PORT", str(cfg.get("port", 3306)))
    user = os.environ.get("ZX_DB_USER", cfg.get("user", "root"))
    password = os.environ.get("ZX_DB_PASSWORD", cfg.get("password", ""))
    database = os.environ.get("ZX_DB_NAME", cfg.get("database", ""))
    charset = os.environ.get("ZX_DB_CHARSET", cfg.get("charset", "utf8mb4"))

    from urllib.parse import quote_plus

    return (
        f"mysql+pymysql://{user}:{quote_plus(password)}"
        f"@{host}:{port}/{database}"
        f"?charset={charset}"
    )


def get_db_pool_config() -> dict:
    """Return connection pool settings from database.yaml source.pool."""
    cfg = _load_db_config()
    return cfg.get("source", {}).get("pool", {})

# ---------------------------------------------------------------------------
# Default schema paths
# ---------------------------------------------------------------------------
SCHEMA_PATH_ORG = DATA_PROJECT_ROOT / "zx_credit_parser_org" / "dict" / "org_v0" / "schema.json"


# ---------------------------------------------------------------------------
# YAML config helpers
# ---------------------------------------------------------------------------

def _load_table_list(filename: str) -> List[str]:
    """Load a list of table names from a YAML file in the config directory."""
    path = CONFIG_DIR / filename
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data.get("tables", [])


def get_rebuild_tables(parser_type: str) -> List[str]:
    """Tables to query from DB for rebuild (N tables)."""
    filename = f"tables_rebuild_{parser_type}.yaml"
    return _load_table_list(filename)


def get_parse_tables(parser_type: str) -> List[str]:
    """Tables to return after parse (M tables). Empty = all."""
    filename = f"tables_parse_{parser_type}.yaml"
    return _load_table_list(filename)
