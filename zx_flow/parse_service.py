"""Parse service: XML string -> CoreParser -> DataFrames dict."""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import pandas as pd

from .config import get_parse_tables
from .engine import create_parser

logger = logging.getLogger(__name__)


def parse(
    report_xml: str,
    parser_type: str,
    table_names: Optional[List[str]] = None,
) -> Dict[str, pd.DataFrame]:
    """Parse an XML string into DataFrames.

    Args:
        report_xml: XML string to parse
        parser_type: 'org' or 'zxj'
        table_names: tables to return (uses config if None; empty = all)

    Returns:
        ``{table_name: DataFrame}`` dict
    """
    parser = create_parser(parser_type)
    result = parser.parse_string(report_xml)

    if result.validation.errors:
        for err in result.validation.errors[:5]:
            logger.warning("Parse validation error: %s", err)

    all_tables: Dict[str, pd.DataFrame] = result.tables

    if table_names is None:
        table_names = get_parse_tables(parser_type)

    if not table_names:
        logger.info("Parse produced %d tables", len(all_tables))
        return all_tables

    filtered: Dict[str, pd.DataFrame] = {}
    for name in table_names:
        if name in all_tables:
            filtered[name] = all_tables[name]
        else:
            logger.warning("Table %s not found in parse result", name)
            filtered[name] = pd.DataFrame()

    logger.info(
        "Parse filtered to %d/%d tables", len(filtered), len(all_tables)
    )
    return filtered


def parse_file(
    input_path: str,
    parser_type: str,
    table_names: Optional[List[str]] = None,
) -> Dict[str, pd.DataFrame]:
    """Parse an XML file into DataFrames."""
    with open(input_path, "r", encoding="utf-8") as fh:
        xml_str = fh.read()
    return parse(xml_str, parser_type, table_names)
