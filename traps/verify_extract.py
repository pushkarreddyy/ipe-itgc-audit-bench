"""Standalone BYO-CSV 4-stage IPE completeness & accuracy tie-out CLI."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from traps.engine import compute_sorted_sha256  # noqa: E402


def _quote_ident(ident: str) -> str:
    return '"' + ident.replace('"', '""') + '"'


def verify_csv_pair(source_csv: Path, extract_csv: Path, key_column: str) -> dict[str, Any]:
    """Run 4-stage IPE tie-out (count, distinct PKs, EXCEPT diff, sorted SHA-256) on two CSV files."""
    if not source_csv.exists():
        raise FileNotFoundError(f"Source CSV not found: {source_csv}")
    if not extract_csv.exists():
        raise FileNotFoundError(f"Extract CSV not found: {extract_csv}")

    with source_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        src_reader = csv.DictReader(handle)
        src_cols = list(src_reader.fieldnames or [])
    with extract_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        ext_reader = csv.DictReader(handle)
        ext_cols = list(ext_reader.fieldnames or [])

    if key_column not in src_cols:
        raise ValueError(f"Key column '{key_column}' not found in source CSV columns: {src_cols}")
    if key_column not in ext_cols:
        raise ValueError(f"Key column '{key_column}' not found in extract CSV columns: {ext_cols}")

    con = duckdb.connect(":memory:")
    try:
        src_esc = str(source_csv.resolve()).replace("'", "''")
        ext_esc = str(extract_csv.resolve()).replace("'", "''")
        con.execute(f"CREATE TABLE src AS SELECT * FROM read_csv_auto('{src_esc}', header=true)")
        con.execute(f"CREATE TABLE ext AS SELECT * FROM read_csv_auto('{ext_esc}', header=true)")

        q_key = _quote_ident(key_column)
        src_count = int(con.execute("SELECT COUNT(*) FROM src").fetchone()[0])
        ext_count = int(con.execute("SELECT COUNT(*) FROM ext").fetchone()[0])
        src_distinct = int(con.execute(f"SELECT COUNT(DISTINCT {q_key}) FROM src").fetchone()[0])
        ext_distinct = int(con.execute(f"SELECT COUNT(DISTINCT {q_key}) FROM ext").fetchone()[0])

        shared_cols = [c for c in src_cols if c in ext_cols]
        col_list = ", ".join(_quote_ident(c) for c in shared_cols)

        missing_keys = [
            str(r[0])
            for r in con.execute(
                f"SELECT DISTINCT CAST({q_key} AS VARCHAR) FROM src "
                f"EXCEPT SELECT DISTINCT CAST({q_key} AS VARCHAR) FROM ext "
                f"ORDER BY 1"
            ).fetchall()
        ]
        extra_keys = [
            str(r[0])
            for r in con.execute(
                f"SELECT DISTINCT CAST({q_key} AS VARCHAR) FROM ext "
                f"EXCEPT SELECT DISTINCT CAST({q_key} AS VARCHAR) FROM src "
                f"ORDER BY 1"
            ).fetchall()
        ]

        src_rows = con.execute(f"SELECT {col_list} FROM src").fetchall()
        ext_rows = con.execute(f"SELECT {col_list} FROM ext").fetchall()
        src_sha256 = compute_sorted_sha256(src_rows)
        ext_sha256 = compute_sorted_sha256(ext_rows)
        checksum_match = src_sha256 == ext_sha256 and src_cols == ext_cols
    finally:
        con.close()

    valid = (
        src_count == ext_count
        and src_distinct == ext_distinct
        and len(missing_keys) == 0
        and len(extra_keys) == 0
        and checksum_match
    )

    return {
        "ipe_verdict": "VALID_IPE" if valid else "REJECT_IPE",
        "key_column": key_column,
        "schema_match": src_cols == ext_cols,
        "source_count": src_count,
        "extract_count": ext_count,
        "count_variance": ext_count - src_count,
        "source_distinct_keys": src_distinct,
        "extract_distinct_keys": ext_distinct,
        "missing_from_extract_count": len(missing_keys),
        "missing_from_extract_sample": missing_keys[:25],
        "extra_in_extract_count": len(extra_keys),
        "extra_in_extract_sample": extra_keys[:25],
        "source_sha256": src_sha256,
        "extract_sha256": ext_sha256,
        "checksum_match": checksum_match,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify IPE completeness & SHA-256 parity between two CSV files.")
    parser.add_argument("--source", type=Path, required=True, help="Authoritative source CSV path")
    parser.add_argument("--extract", type=Path, required=True, help="Management IPE extract CSV path")
    parser.add_argument("--key", type=str, required=True, help="Primary/key column name (e.g., emp_id)")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path")
    parser.add_argument(
        "--no-exit-code",
        action="store_true",
        help="Always exit 0 even when verdict is REJECT_IPE",
    )
    args = parser.parse_args(argv)

    report = verify_csv_pair(args.source, args.extract, args.key)
    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(rendered + "\n", encoding="utf-8")

    if report["ipe_verdict"] == "REJECT_IPE" and not args.no_exit_code:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
