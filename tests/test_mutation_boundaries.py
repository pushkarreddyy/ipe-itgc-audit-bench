"""Mutation and boundary fault-injection tests to catch silent regressions."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.score import score_predictions  # noqa: E402
from traps.engine import compute_sorted_sha256, run_all_cases  # noqa: E402

DB_PATH = ROOT / "db" / "itgc_audit.duckdb"


def test_mutation_one_second_boundary_crossing_detected_by_engine(tmp_path: Path) -> None:
    """Mutating one Finance termination into next quarter (2027-01-01) changes clean population tie-out."""
    mutated_db = tmp_path / "mutated_boundary.duckdb"
    shutil.copy2(DB_PATH, mutated_db)

    baseline = run_all_cases(DB_PATH)["clean_control_baseline"]

    con = duckdb.connect(str(mutated_db))
    try:
        con.execute(
            """
            UPDATE hr_terminations
            SET term_ts_utc = TIMESTAMP '2027-01-01 00:00:00'
            WHERE emp_id = (
                SELECT emp_id FROM hr_terminations
                WHERE dept IN ('Finance', 'Legal', 'Compliance')
                  AND term_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND term_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
                ORDER BY emp_id LIMIT 1
            )
            """
        )
    finally:
        con.close()

    after = run_all_cases(mutated_db)["clean_control_baseline"]
    assert after["expected_source_count"] == baseline["expected_source_count"] - 1
    assert after["expected_sha256"] != baseline["expected_sha256"]


def test_mutation_one_field_tamper_fails_sha256_when_counts_match() -> None:
    """Flipping one boolean field preserves row count but must alter canonical sorted SHA-256."""
    clean_rows = [
        ("JOB-001", "erp_prod", "SUCCESS", True),
        ("JOB-002", "billing_ledger", "SUCCESS", False),
    ]
    tampered_rows = [
        ("JOB-001", "erp_prod", "SUCCESS", True),
        ("JOB-002", "billing_ledger", "SUCCESS", True),
    ]
    assert len(clean_rows) == len(tampered_rows)
    assert compute_sorted_sha256(clean_rows) != compute_sorted_sha256(tampered_rows)


def test_mutation_inner_join_drops_service_accounts_even_on_mutated_db(tmp_path: Path) -> None:
    """Removing service accounts causes trap_inner_join_orphan missing count to drop deterministically."""
    mutated_db = tmp_path / "mutated_orphan.duckdb"
    shutil.copy2(DB_PATH, mutated_db)

    baseline = run_all_cases(DB_PATH)["trap_inner_join_orphan"]
    assert baseline["ipe_verdict"] == "REJECT_IPE"
    assert baseline["missing_from_mgmt_count"] > 0

    con = duckdb.connect(str(mutated_db))
    try:
        con.execute("DELETE FROM iam_accounts WHERE emp_id IS NULL")
    finally:
        con.close()

    after = run_all_cases(mutated_db)["trap_inner_join_orphan"]
    assert after["missing_from_mgmt_count"] == 0


def test_scorer_rejects_empty_manifest_and_flags_invalid_tokens() -> None:
    """Verify deterministic scorer raises on empty ground truth and tracks malformed predictions."""
    with pytest.raises(ValueError, match="empty"):
        score_predictions([], [])

    manifest = [
        {
            "packet_id": "p1",
            "archetype_id": "trap_utc_cutoff",
            "ipe_verdict": "REJECT_IPE",
            "classification": "IPE_EXTRACTION_DEFECT",
            "pcaob_rating": "N/A_INVALID_IPE",
        }
    ]
    bad_preds = [
        {
            "packet_id": "p1",
            "gate1_ipe_verdict": "MAYBE",
            "gate2_classification": "UNKNOWN",
            "gate3_pcaob_rating": "LOW",
        }
    ]
    metrics = score_predictions(manifest, bad_preds)
    assert metrics["gate1_accuracy"] == 0.0
    assert metrics["gate1_counts"]["invalid_or_missing"] == 1
    assert metrics["gate2_confusion_matrix"]["IPE_EXTRACTION_DEFECT"]["INVALID_OR_MISSING"] == 1

    with pytest.raises(ValueError, match="Duplicate packet_id in manifest"):
        score_predictions(manifest + manifest, bad_preds)
    with pytest.raises(ValueError, match="Duplicate packet_id in predictions"):
        score_predictions(manifest, bad_preds + bad_preds)
    with pytest.raises(ValueError, match="Unexpected prediction packet_id"):
        score_predictions(manifest, [{**bad_preds[0], "packet_id": "unknown_id"}])
    with pytest.raises(ValueError, match="Invalid ground-truth label"):
        score_predictions([{**manifest[0], "ipe_verdict": "BAD_VERDICT"}], bad_preds)


def test_sql_validator_blocks_external_scans_and_resume_detects_stale_hash(tmp_path: Path) -> None:
    """Verify extended SQL scan blocklist and prompt_sha256 resume drift guard."""
    from eval.run_bench import _validate_readonly_select_sql, run_benchmark

    for bad_sql in (
        "SELECT * FROM parquet_scan('x.parquet')",
        "SELECT * FROM read_xlsx('x.xlsx')",
        "SELECT * FROM sqlite_scan('x.db', 't')",
        "SELECT * FROM duckdb_databases()",
        "SELECT * FROM duckdb_tables()",
        "SELECT * FROM duckdb_settings()",
        "SELECT * FROM pragma_table_info('iam_accounts')",
        "SELECT * FROM iceberg_scan('x')",
        "SELECT * FROM 'pyproject.toml'",
    ):
        with pytest.raises(ValueError):
            _validate_readonly_select_sql(bad_sql)

    packets_dir = tmp_path / "pkts"
    packets_dir.mkdir()
    p0 = ROOT / "eval" / "packets" / "clean_control_baseline_v01.json"
    (packets_dir / p0.name).write_bytes(p0.read_bytes())

    logs_dir = tmp_path / "logs"
    first = run_benchmark(
        regime="text_only",
        packets_dir=packets_dir,
        logs_dir=logs_dir,
        dry_run_deterministic=True,
        limit=1,
    )
    pred_path = Path(first["predictions_path"])
    rows = [json.loads(line) for line in pred_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows[0]["prompt_sha256"] = "0" * 64
    pred_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="prompt_sha256 mismatch"):
        run_benchmark(
            regime="text_only",
            packets_dir=packets_dir,
            logs_dir=logs_dir,
            dry_run_deterministic=True,
            limit=1,
            resume_from=pred_path,
        )

    forced = run_benchmark(
        regime="text_only",
        packets_dir=packets_dir,
        logs_dir=logs_dir,
        dry_run_deterministic=True,
        limit=1,
        resume_from=pred_path,
        force_resume_stale=True,
    )
    assert forced["packets_evaluated"] == 0


def test_sql_authoring_sandbox_execution_and_smoke_plumbing(tmp_path: Path) -> None:
    """Verify sql_authoring executes safe SELECT queries, blocks hazards, and runs offline smoke plumbing."""
    from eval.run_bench import (
        _extract_step_json,
        execute_sandboxed_readonly_sql,
        run_benchmark,
    )

    ok_res = execute_sandboxed_readonly_sql("SELECT COUNT(*) AS n FROM iam_accounts", DB_PATH)
    assert ok_res["ok"] is True
    assert ok_res["row_count"] == 1
    assert ok_res["preview_rows"][0]["n"] == 882
    assert len(ok_res["sorted_rows_sha256"]) == 64

    bad_res = execute_sandboxed_readonly_sql("DROP TABLE iam_accounts", DB_PATH)
    assert bad_res["ok"] is False
    assert "SELECT/WITH" in bad_res["sql_error"]

    capped_res = execute_sandboxed_readonly_sql("SELECT acct_id FROM iam_accounts", DB_PATH, max_rows_cap=5)
    assert capped_res["ok"] is False
    assert "safety cap" in capped_res["sql_error"]

    step_q = _extract_step_json('Reasoning first\n```json\n{"sql_query": "SELECT 1"}\n```')
    assert step_q["sql_query"] == "SELECT 1"

    logs_dir = tmp_path / "sql_auth_logs"
    out_path = tmp_path / "sql_auth_smoke.jsonl"
    smoke = run_benchmark(
        regime="sql_authoring",
        packets_dir=ROOT / "eval" / "packets",
        logs_dir=logs_dir,
        duckdb_path=DB_PATH,
        output_predictions=out_path,
        dry_run_deterministic=True,
        limit=2,
    )
    assert smoke["packets_evaluated"] == 2
    raw_lines = [json.loads(line) for line in Path(smoke["raw_log_path"]).read_text(encoding="utf-8").splitlines()]
    assert len(raw_lines) == 2
    assert raw_lines[0]["sql_trace"][0]["result"]["ok"] is True
