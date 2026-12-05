"""Database schema and deterministic seed utilities for IPE ITGC audit bench."""

from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = DB_DIR / "schema.sql"
DEFAULT_DB_PATH = DB_DIR / "itgc_audit.duckdb"
