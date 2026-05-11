"""Database reader: query tables by report_code via sqlalchemy + pymysql."""
from __future__ import annotations

import logging
from typing import Dict, List

import pandas as pd
from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)


class DbReader:
    """Query credit report tables from MySQL by report_code."""

    def __init__(self, conn_str: str, pool_config: dict | None = None) -> None:
        pool = pool_config or {}
        self.engine = create_engine(
            conn_str,
            pool_size=pool.get("pool_size", 5),
            max_overflow=pool.get("max_overflow", 10),
            pool_recycle=pool.get("pool_recycle", 3600),
        )

    def query_by_report_code(
        self,
        report_code: str,
        table_names: List[str],
    ) -> Dict[str, pd.DataFrame]:
        """Query specified tables filtered by report_code.

        Args:
            report_code: credit report identifier
            table_names: list of table names to query

        Returns:
            Dict mapping table_name -> DataFrame (empty DataFrame if no rows)
        """
        tables: Dict[str, pd.DataFrame] = {}
        with self.engine.connect() as conn:
            for table_name in table_names:
                try:
                    sql = text(
                        f"SELECT * FROM `{table_name}` WHERE report_code = :rc"
                    )
                    df = pd.read_sql(sql, conn, params={"rc": report_code})
                    tables[table_name] = df
                    logger.info("Queried %s: %d rows", table_name, len(df))
                except Exception as exc:
                    logger.warning("Failed to query %s: %s", table_name, exc)
                    tables[table_name] = pd.DataFrame()
        return tables
