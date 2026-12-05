"""Tests for synthetic DuckDB database seeding and relational invariants."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "itgc_audit.duckdb"
SEED_SCRIPT = ROOT / "db" / "seed.py"

EXPECTED_TABLES = (
    "hr_terminations",
    "iam_accounts",
    "uar_campaigns",
    "sso_auth_logs",
    "git_commits",
    "pr_approvals",
    "prod_deployments",
    "backup_jobs",
)

CORE_DOMAIN_TABLES = (
    "iam_accounts",
    "sso_auth_logs",
    "git_commits",
)


@pytest.fixture(scope="module")
def db_conn() -> duckdb.DuckDBPyConnection:
    """Ensure db/itgc_audit.duckdb is seeded and yield a read-only DuckDB connection."""
    assert SEED_SCRIPT.exists(), f"Missing seed script: {SEED_SCRIPT}"
    if not DB_PATH.exists():
        subprocess.run([sys.executable, str(SEED_SCRIPT)], cwd=str(ROOT), check=True)
    assert DB_PATH.exists(), f"Seeded DuckDB file not found at {DB_PATH}"
    assert DB_PATH.stat().st_size > 0, f"Seeded DuckDB file is empty: {DB_PATH}"

    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        yield conn
    finally:
        conn.close()


def test_all_eight_tables_exist(db_conn: duckdb.DuckDBPyConnection) -> None:
    """Verify all 8 expected ITGC domain tables exist in db/itgc_audit.duckdb."""
    rows = db_conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
    ).fetchall()
    present = {row[0] for row in rows}
    missing = set(EXPECTED_TABLES) - present
    assert not missing, f"Missing expected DuckDB tables: {sorted(missing)}"


def test_row_counts_within_inspectable_bounds(db_conn: duckdb.DuckDBPyConnection) -> None:
    """Verify all tables are populated and core domain tables sit within [100, 2500] rows."""
    counts: dict[str, int] = {}
    for table in EXPECTED_TABLES:
        count = db_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        counts[table] = int(count)
        assert 1 <= count <= 2500, (
            f"Table {table} row count {count} outside inspectable bounds [1, 2500]"
        )

    for core_table in CORE_DOMAIN_TABLES:
        assert 100 <= counts[core_table] <= 2500, (
            f"Core table {core_table} row count {counts[core_table]} outside [100, 2500]"
        )

    tables_at_least_100 = [t for t, c in counts.items() if c >= 100]
    assert len(tables_at_least_100) >= 4, (
        f"Expected at least 4 core tables with >= 100 rows, got counts={counts}"
    )


def test_iam_accounts_chronological_sanity(db_conn: duckdb.DuckDBPyConnection) -> None:
    """Verify no IAM account with populated timestamps has disabled_ts_utc < created_ts_utc."""
    cols = {row[1] for row in db_conn.execute("PRAGMA table_info('iam_accounts')").fetchall()}
    assert "created_ts_utc" in cols, f"Missing created_ts_utc in iam_accounts: {sorted(cols)}"
    assert "disabled_ts_utc" in cols, f"Missing disabled_ts_utc in iam_accounts: {sorted(cols)}"

    anomalies = db_conn.execute(
        """
        SELECT COUNT(*)
        FROM iam_accounts
        WHERE created_ts_utc IS NOT NULL
          AND disabled_ts_utc IS NOT NULL
          AND disabled_ts_utc < created_ts_utc
        """
    ).fetchone()[0]
    assert anomalies == 0, f"Found {anomalies} iam_accounts rows with disabled_ts_utc < created_ts_utc"


def test_service_accounts_have_null_emp_id(db_conn: duckdb.DuckDBPyConnection) -> None:
    """Verify service/non-human accounts with emp_id IS NULL exist in iam_accounts."""
    cols = {row[1] for row in db_conn.execute("PRAGMA table_info('iam_accounts')").fetchall()}
    assert "emp_id" in cols, f"Missing emp_id in iam_accounts: {sorted(cols)}"

    null_emp_count = db_conn.execute(
        "SELECT COUNT(*) FROM iam_accounts WHERE emp_id IS NULL"
    ).fetchone()[0]
    assert null_emp_count > 0, "Expected service accounts with emp_id IS NULL in iam_accounts"


def test_hr_terminations_chronological_sanity(db_conn: duckdb.DuckDBPyConnection) -> None:
    """Verify HR termination dates do not precede hire dates when both columns exist."""
    cols = {row[1] for row in db_conn.execute("PRAGMA table_info('hr_terminations')").fetchall()}
    hire_col = next((c for c in ("hire_ts_utc", "hire_date", "start_ts_utc") if c in cols), None)
    term_col = next((c for c in ("term_ts_utc", "termination_ts_utc", "term_date") if c in cols), None)
    if hire_col and term_col:
        anomalies = db_conn.execute(
            f"""
            SELECT COUNT(*)
            FROM hr_terminations
            WHERE {hire_col} IS NOT NULL
              AND {term_col} IS NOT NULL
              AND {term_col} < {hire_col}
            """
        ).fetchone()[0]
        assert anomalies == 0, (
            f"Found {anomalies} hr_terminations rows with {term_col} < {hire_col}"
        )
