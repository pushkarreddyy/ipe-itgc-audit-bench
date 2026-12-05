"""Tests for NIST OSCAL export, BYO-CSV verify_extract CLI, human review CLI, and leaderboard."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from crosswalks.export_oscal import build_oscal_assessment_results  # noqa: E402
from eval.human_review_cli import run_interactive_review  # noqa: E402
from eval.leaderboard import build_leaderboard_markdown  # noqa: E402
from traps.verify_extract import verify_csv_pair  # noqa: E402


def test_oscal_export_contains_valid_112_structure() -> None:
    """Verify NIST OSCAL 1.1.2 assessment-results output covers all 7 cases deterministically."""
    doc = build_oscal_assessment_results()
    assert "assessment-results" in doc
    ar = doc["assessment-results"]
    assert ar["metadata"]["oscal-version"] == "1.1.2"
    result = ar["results"][0]
    assert len(result["observations"]) == 7
    assert len(result["findings"]) == 7


def test_verify_csv_pair_detects_missing_and_tampered_rows(tmp_path: Path) -> None:
    """Verify BYO-CSV tie-out passes identical CSVs and rejects missing or 1-field-tampered CSVs."""
    src = tmp_path / "src.csv"
    clean = tmp_path / "clean.csv"
    dropped = tmp_path / "dropped.csv"
    tampered = tmp_path / "tampered.csv"

    base = "emp_id,status\nE1,TERMINATED\nE2,TERMINATED\n"
    src.write_text(base, encoding="utf-8")
    clean.write_text(base, encoding="utf-8")
    dropped.write_text("emp_id,status\nE1,TERMINATED\n", encoding="utf-8")
    tampered.write_text("emp_id,status\nE1,TERMINATED\nE2,ACTIVE\n", encoding="utf-8")

    ok_res = verify_csv_pair(src, clean, "emp_id")
    assert ok_res["ipe_verdict"] == "VALID_IPE"
    assert ok_res["checksum_match"] is True

    drop_res = verify_csv_pair(src, dropped, "emp_id")
    assert drop_res["ipe_verdict"] == "REJECT_IPE"
    assert drop_res["missing_from_extract_sample"] == ["E2"]

    tamper_res = verify_csv_pair(src, tampered, "emp_id")
    assert tamper_res["ipe_verdict"] == "REJECT_IPE"
    assert tamper_res["count_variance"] == 0
    assert tamper_res["checksum_match"] is False


def test_human_review_cli_persists_and_scores_subset(tmp_path: Path) -> None:
    """Simulate interactive blind review of 1 packet + quit, ensuring CSV persistence and metrics output."""
    csv_copy = tmp_path / "human_baseline.csv"
    shutil.copy2(ROOT / "eval" / "human_baseline.csv", csv_copy)
    out_metrics = tmp_path / "human_metrics.json"

    answers = iter(["tester_01", "1", "1", "Clean baseline confirmed", "q"])
    metrics = run_interactive_review(
        csv_path=csv_copy,
        packets_dir=ROOT / "eval" / "packets",
        manifest_path=ROOT / "eval" / "packets_manifest.json",
        metrics_out=out_metrics,
        input_fn=lambda _prompt: next(answers),
    )
    assert out_metrics.exists()
    assert metrics["total_packets"] == 1
    assert metrics["gate1_accuracy"] == 1.0


def test_leaderboard_markdown_renders_and_excludes_smoke(tmp_path: Path) -> None:
    """Verify leaderboard skips offline smoke metrics and renders valid human/live metrics."""
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "text_only_smoke_metrics.json").write_text(
        json.dumps({"model": "offline_smoke_plumbing_only", "regime": "text_only", "total_packets": 49}),
        encoding="utf-8",
    )
    (logs / "gpt4o_duckdb_metrics.json").write_text(
        json.dumps(
            {
                "model": "gpt-4o-mini",
                "regime": "duckdb_tool",
                "total_packets": 49,
                "gate1_accuracy": 0.98,
                "gate1_fcar": 0.0,
                "gate1_frr": 0.02,
                "gate2_accuracy": 0.96,
                "gate3_pcaob_accuracy": 0.94,
                "under_escalation_rate": 0.0,
            }
        ),
        encoding="utf-8",
    )
    md = build_leaderboard_markdown(tmp_path / "missing_human.json", logs)
    assert "gpt-4o-mini" in md
    assert "offline_smoke_plumbing_only" not in md
