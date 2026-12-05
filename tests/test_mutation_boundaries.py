"""Mutation and boundary fault-injection tests to catch silent regressions."""

from __future__ import annotations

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
