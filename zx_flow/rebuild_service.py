"""Rebuild service: report_code -> DB query -> XML string."""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import pandas as pd

from .config import get_db_conn_str, get_db_pool_config, get_rebuild_tables
from .db_reader import DbReader
from .engine import build_xml

logger = logging.getLogger(__name__)


def rebuild(
    report_code: str,
    parser_type: str,
    table_names: Optional[List[str]] = None,
    conn_str: Optional[str] = None,
) -> str:
    """Rebuild XML from database tables for a given report_code.

    Args:
        report_code: credit report identifier
        parser_type: 'org' or 'zxj'
        table_names: override table list (uses config if None)
        conn_str: override DB connection string (uses env/config if None)

    Returns:
        XML string
    """
    if table_names is None:
        table_names = get_rebuild_tables(parser_type)
    if not table_names:
        raise ValueError(
            f"No rebuild tables configured for type={parser_type}. "
            f"Populate config/tables_rebuild_{parser_type}.yaml"
        )

    db_conn = conn_str or get_db_conn_str()
    pool_cfg = get_db_pool_config()
    reader = DbReader(db_conn, pool_cfg)

    logger.info(
        "Rebuilding XML: report_code=%s type=%s tables=%d",
        report_code, parser_type, len(table_names),
    )

    tb_df_result = reader.query_by_report_code(report_code, table_names)
    non_empty = sum(1 for df in tb_df_result.values() if not df.empty)
    logger.info("Queried %d tables, %d non-empty", len(tb_df_result), non_empty)

    report_xml = build_xml(parser_type, tb_df_result)
    logger.info("Generated XML: %d chars", len(report_xml))
    return report_xml


def rebuild_to_file(
    report_code: str,
    parser_type: str,
    output_path: str,
    table_names: Optional[List[str]] = None,
    conn_str: Optional[str] = None,
) -> str:
    """Rebuild XML and write to file. Returns the XML string."""
    xml_str = rebuild(report_code, parser_type, table_names, conn_str)
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(xml_str)
    logger.info("Written XML to: %s", output_path)
    return xml_str
