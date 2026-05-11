"""Engine adapter: unified interface for org and zxj parser/rebuilder."""
from __future__ import annotations

from typing import Any, Dict

import pandas as pd
from lxml import etree


def _import_org_parser() -> Any:
    from zx_credit_parser_org.core.core_parser import CoreParser as OrgCoreParser
    from zx_credit_parser_org.core.schema_loader import DEFAULT_SCHEMA_PATH
    return OrgCoreParser, str(DEFAULT_SCHEMA_PATH)


def _import_zxj_parser() -> Any:
    from zx_credit_parser_zxj.core.core_parser import CoreParser as ZxjCoreParser
    return ZxjCoreParser


def _import_org_builder() -> Any:
    from zx_rpt_xml_rebuilder_org.core.xml_builder import XmlBuilder as OrgXmlBuilder
    return OrgXmlBuilder


def _import_zxj_builder() -> Any:
    from zx_rpt_xml_rebuilder_zxj.core.xml_builder import XMLBuilder as ZxjXMLBuilder
    return ZxjXMLBuilder


# ---------------------------------------------------------------------------
# Parser factory
# ---------------------------------------------------------------------------

def create_parser(parser_type: str) -> Any:
    """Create a CoreParser instance for 'org' or 'zxj'.

    Returns an object with ``parse_string(xml_string)`` that returns a
    ParseResult whose ``.tables`` is ``Dict[str, pd.DataFrame]``.
    """
    if parser_type == "org":
        OrgCoreParser, schema_path = _import_org_parser()
        return OrgCoreParser(schema_path=schema_path, table_scope="all", map_codes=False)
    elif parser_type == "zxj":
        ZxjCoreParser = _import_zxj_parser()
        return ZxjCoreParser(map_codes=False)
    else:
        raise ValueError(f"Unknown parser_type: {parser_type}. Use 'org' or 'zxj'.")


# ---------------------------------------------------------------------------
# XML builder -> string
# ---------------------------------------------------------------------------

def build_xml(parser_type: str, tables: Dict[str, pd.DataFrame]) -> str:
    """Build an XML string from DataFrames.

    Args:
        parser_type: 'org' or 'zxj'
        tables: ``{table_name: DataFrame}`` dict

    Returns:
        XML string (UTF-8)
    """
    if parser_type == "org":
        OrgXmlBuilder = _import_org_builder()
        _, schema_path = _import_org_parser()
        from zx_credit_parser_org.core.schema_loader import load_schema
        from zx_rpt_xml_rebuilder_org.config.xml_order import DEFAULT_CHILD_TAG_ORDER

        schema = load_schema(schema_path)
        builder = OrgXmlBuilder(schema, datetime_style="iso")
        tree = builder.build_xml(tables, child_order_config=DEFAULT_CHILD_TAG_ORDER)
        return etree.tostring(tree, encoding="unicode", pretty_print=True)

    elif parser_type == "zxj":
        ZxjXMLBuilder = _import_zxj_builder()
        builder = ZxjXMLBuilder(tables, date_style="iso", float_style="compact")
        root = builder.build()
        return etree.tostring(root, encoding="unicode", pretty_print=True)

    else:
        raise ValueError(f"Unknown parser_type: {parser_type}. Use 'org' or 'zxj'.")
