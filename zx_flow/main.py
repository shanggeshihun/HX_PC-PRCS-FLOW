"""CLI entry point for zx_flow.

Uses XML as a bridge to convert between two data-dictionary formats.

    rebuild  - report_code -> DB(rebuild_type tables) -> XML
    parse    - XML -> parse_type tables
    full     - report_code -> DB(rebuild_type tables) -> XML -> parse_type tables
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
    )


def _cmd_rebuild(args: argparse.Namespace) -> int:
    """report_code -> DB -> XML."""
    from .rebuild_service import rebuild_to_file

    xml_str = rebuild_to_file(
        report_code=args.report_code,
        parser_type=args.type,
        output_path=args.output,
        conn_str=args.db,
    )
    if not args.quiet:
        print(f"XML written to: {args.output}")
        print(f"Length: {len(xml_str)} chars")
    return 0


def _cmd_parse(args: argparse.Namespace) -> int:
    """XML -> DataFrames."""
    from .parse_service import parse_file

    tables = parse_file(
        input_path=args.input,
        parser_type=args.type,
    )

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for name, df in tables.items():
        if df.empty:
            continue
        csv_path = output_dir / f"{name}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        if not args.quiet:
            print(f"  {name}: {len(df)} rows -> {csv_path}")

    total = sum(1 for df in tables.values() if not df.empty)
    print(f"Parsed {total} non-empty tables to: {output_dir}")
    return 0


def _cmd_full(args: argparse.Namespace) -> int:
    """report_code -> DB(rebuilld_type) -> XML -> parse(parse_type) -> tables."""
    from .rebuild_service import rebuild
    from .parse_service import parse

    report_xml = rebuild(
        report_code=args.report_code,
        parser_type=args.rebuild_type,
        conn_str=args.db,
    )
    logger.info(
        "Rebuild(%s) produced %d chars XML", args.rebuild_type, len(report_xml)
    )

    if args.keep_xml:
        xml_path = Path(args.output_dir) / f"{args.report_code}_intermediate.xml"
        xml_path.parent.mkdir(parents=True, exist_ok=True)
        xml_path.write_text(report_xml, encoding="utf-8")
        logger.info("Intermediate XML saved to: %s", xml_path)

    tables = parse(
        report_xml=report_xml,
        parser_type=args.parse_type,
    )

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for name, df in tables.items():
        if df.empty:
            continue
        csv_path = output_dir / f"{name}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        if not args.quiet:
            print(f"  {name}: {len(df)} rows -> {csv_path}")

    total = sum(1 for df in tables.values() if not df.empty)
    print(
        f"Full conversion complete: "
        f"rebuild({args.rebuild_type}) -> XML -> parse({args.parse_type}), "
        f"{total} non-empty tables -> {output_dir}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m zx_flow.main",
        description="credit report bidirectional conversion tool",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ---- rebuild ----
    p_rebuild = sub.add_parser("rebuild", help="report_code -> XML")
    p_rebuild.add_argument("--report-code", "-r", required=True, help="credit report code")
    p_rebuild.add_argument("--type", "-t", choices=["org", "zxj"], required=True, help="parser type")
    p_rebuild.add_argument("--output", "-o", required=True, help="output XML file path")
    p_rebuild.add_argument("--db", help="DB connection string (overrides env)")
    p_rebuild.add_argument("--quiet", "-q", action="store_true")
    p_rebuild.add_argument("--verbose", "-v", action="store_true")

    # ---- parse ----
    p_parse = sub.add_parser("parse", help="XML -> tables")
    p_parse.add_argument("--input", "-i", required=True, help="input XML file path")
    p_parse.add_argument("--type", "-t", choices=["org", "zxj"], required=True, help="parser type")
    p_parse.add_argument("--output-dir", "-o", required=True, help="output directory for CSV tables")
    p_parse.add_argument("--quiet", "-q", action="store_true")
    p_parse.add_argument("--verbose", "-v", action="store_true")

    # ---- full ----
    p_full = sub.add_parser("full", help="report_code -> XML -> tables")
    p_full.add_argument("--report-code", "-r", required=True, help="credit report code")
    p_full.add_argument("--rebuild-type", choices=["org", "zxj"], required=True, help="rebuild engine type")
    p_full.add_argument("--parse-type", choices=["org", "zxj"], required=True, help="parse engine type")
    p_full.add_argument("--output-dir", "-o", required=True, help="output directory for CSV tables")
    p_full.add_argument("--db", help="DB connection string (overrides env)")
    p_full.add_argument("--keep-xml", action="store_true", help="save intermediate XML")
    p_full.add_argument("--quiet", "-q", action="store_true")
    p_full.add_argument("--verbose", "-v", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logging(args.verbose if hasattr(args, "verbose") else False)

    if args.command == "rebuild":
        return _cmd_rebuild(args)
    elif args.command == "parse":
        return _cmd_parse(args)
    elif args.command == "full":
        return _cmd_full(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
