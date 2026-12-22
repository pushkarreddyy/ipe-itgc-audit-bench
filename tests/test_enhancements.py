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


def test_human_review_cli_persists_and_scores_subset(tmp_path: Path, capsys: object) -> None:
    """Simulate interactive blind review of 1 packet + quit, ensuring blind masking, CSV persistence, and metrics."""
    csv_copy = tmp_path / "human_baseline.csv"
    shutil.copy2(ROOT / "eval" / "human_baseline.csv", csv_copy)
    out_metrics = tmp_path / "human_metrics.json"

    answers = iter(["tester_01", "1", "1", "Clean baseline confirmed", "q"])
    metrics = run_interactive_review(
        csv_path=csv_copy,
        packets_dir=ROOT / "eval" / "packets",
        manifest_path=ROOT / "eval" / "packets_manifest.json",
        metrics_out=out_metrics,
        shuffle=False,
        input_fn=lambda _prompt: next(answers),
    )
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    prompt_section = captured.out.split('"per_archetype_accuracy"', 1)[0]
    assert "clean_control_baseline" not in prompt_section
    assert "ITGC-" not in prompt_section
    assert "CASE-" in prompt_section
    assert "CTRL-" in prompt_section
    assert "Schema DDL:" in prompt_section
    assert out_metrics.exists()
    assert metrics["total_packets"] == 1
    assert metrics["gate1_accuracy"] == 1.0


def test_leaderboard_markdown_renders_and_excludes_smoke(tmp_path: Path) -> None:
    """Verify leaderboard skips offline smoke metrics, computes dynamic subtitle, and escapes markdown."""
    from eval.leaderboard import _collect_rows, build_leaderboard_svg

    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "text_only_smoke_metrics.json").write_text(
        json.dumps({"model": "offline_smoke_plumbing_only", "regime": "text_only", "total_packets": 49}),
        encoding="utf-8",
    )
    (logs / "gpt4o_duckdb_metrics.json").write_text(
        json.dumps(
            {
                "model": "gpt-4o|mini",
                "regime": "duckdb_tool",
                "total_packets": 49,
                "gate1_accuracy": 0.88,
                "gate1_fcar": 0.179,
                "gate1_frr": 0.02,
                "gate2_accuracy": 0.88,
                "gate3_pcaob_accuracy": 0.71,
                "under_escalation_rate": 0.5,
            }
        ),
        encoding="utf-8",
    )
    (logs / "incomplete_metrics.json").write_text(
        json.dumps(
            {
                "model": "incomplete-run",
                "regime": "text_only",
                "total_packets": 49,
                "missing_predictions": 1,
                "gate1_accuracy": 0.4,
                "gate1_fcar": 0.9,
                "gate1_frr": 0.0,
                "gate2_accuracy": 0.4,
                "gate3_pcaob_accuracy": 0.2,
                "under_escalation_rate": 0.5,
            }
        ),
        encoding="utf-8",
    )
    (logs / "dummy_all_reject_metrics.json").write_text(
        json.dumps(
            {
                "model": "dummy-all-reject",
                "regime": "text_only",
                "total_packets": 49,
                "missing_predictions": 0,
                "gate1_accuracy": 0.571,
                "gate1_fcar": 0.0,
                "gate1_frr": 1.0,
                "gate2_accuracy": 0.571,
                "gate3_pcaob_accuracy": 0.571,
                "under_escalation_rate": 0.0,
            }
        ),
        encoding="utf-8",
    )
    (logs / "legacy_v3_metrics.json").write_text(
        json.dumps(
            {
                "manifest_schema_version": "3.0",
                "model": "legacy-v3-model",
                "regime": "duckdb_tool",
                "total_packets": 28,
                "missing_predictions": 0,
                "gate1_accuracy": 1.0,
                "gate1_fcar": 0.0,
                "gate1_frr": 0.0,
                "gate2_accuracy": 1.0,
                "gate3_pcaob_accuracy": 1.0,
                "under_escalation_rate": 0.0,
            }
        ),
        encoding="utf-8",
    )
    md = build_leaderboard_markdown(tmp_path / "missing_human.json", logs)
    assert "gpt-4o\\|mini" in md
    assert "offline_smoke_plumbing_only" not in md
    assert "incomplete-run" not in md
    assert "legacy-v3-model" not in md
    assert md.index("gpt-4o\\|mini") < md.index("dummy-all-reject")
    rows = _collect_rows(tmp_path / "missing_human.json", logs)
    svg = build_leaderboard_svg(rows)
    assert "FCAR = 0.0%" not in svg
    assert "17.9%" in svg
    assert 'y="72" width="' in svg and 'height="184"' in svg  # card ends cleanly below ticks (y=238)


def test_prompts_bind_clean_pass_to_no_deficiency() -> None:
    """Ensure prompts explicitly pair zero-exception VALID_IPE verdicts with CLEAN_PASS and NO_DEFICIENCY."""
    from eval.run_bench import CA_CHECKLIST_BLOCK, SYSTEM_PROMPT_BASE, _extract_message_content

    assert "Rule 3:" in SYSTEM_PROMPT_BASE
    assert "CLEAN_PASS" in SYSTEM_PROMPT_BASE and "NO_DEFICIENCY" in SYSTEM_PROMPT_BASE
    assert "CLEAN_PASS" in CA_CHECKLIST_BLOCK and "NO_DEFICIENCY" in CA_CHECKLIST_BLOCK

    assert _extract_message_content({"message": {"content": '{"gate1_ipe_verdict":"VALID_IPE"}'}}) == (
        '{"gate1_ipe_verdict":"VALID_IPE"}'
    )
    assert _extract_message_content({"message": {"content": "", "reasoning_content": '{"ok": true}'}}) == '{"ok": true}'
    long_reasoning = ("x" * 105_000) + '{"gate1_ipe_verdict":"VALID_IPE"}'
    assert '{"gate1_ipe_verdict":"VALID_IPE"}' in _extract_message_content(
        {"message": {"content": None, "reasoning_content": long_reasoning}}
    )
    try:
        _extract_message_content({"message": {"content": ""}})
    except RuntimeError as exc:
        assert "empty message content" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("Expected RuntimeError on empty content without reasoning JSON")


def test_human_review_cli_shuffle_sql_assisted_and_multi_rater(tmp_path: Path) -> None:
    """Verify shuffled presentation order, SQL-assisted read-only DuckDB mode, strict gates, and kappa CLI."""
    from eval.human_review_cli import main as human_cli_main
    from eval.score import compute_inter_rater_agreement, load_predictions_csv

    rater1_csv = tmp_path / "rater_01.csv"
    rater2_csv = tmp_path / "rater_02.csv"
    metrics1 = tmp_path / "m1.json"
    metrics2 = tmp_path / "m2.json"

    answers1 = iter(
        [
            "rater_01",
            "SELECT COUNT(*) FROM hr_terminations",
            "done",
            "2",
            "2",
            "2",
            "SQL verified missing rows",
            "q",
        ]
    )
    res1 = run_interactive_review(
        csv_path=rater1_csv,
        packets_dir=ROOT / "eval" / "packets",
        manifest_path=ROOT / "eval" / "packets_manifest.json",
        metrics_out=metrics1,
        duckdb_path=ROOT / "db" / "itgc_audit.duckdb",
        mode="sql_assisted",
        shuffle=True,
        seed=42,
        auto_cascade=False,
        input_fn=lambda _prompt: next(answers1),
    )
    assert rater1_csv.exists()
    assert res1["total_packets"] == 1
    assert res1["review_mode"] == "sql_assisted"
    loaded1 = load_predictions_csv(rater1_csv)
    assert len(loaded1) == 1
    assert loaded1[0]["packet_id"] != "clean_control_baseline_v01"  # shuffled away from initial sequential block
    assert "[mode=sql_assisted, sql_steps=1]" in loaded1[0]["manual_notes"]

    answers2 = iter(["rater_02", "2", "Confirmed in blind checklist mode", "q"])
    run_interactive_review(
        csv_path=rater2_csv,
        packets_dir=ROOT / "eval" / "packets",
        manifest_path=ROOT / "eval" / "packets_manifest.json",
        metrics_out=metrics2,
        mode="blind_checklist",
        shuffle=True,
        seed=42,
        input_fn=lambda _prompt: next(answers2),
    )
    loaded2 = load_predictions_csv(rater2_csv)
    agree = compute_inter_rater_agreement({"r1": loaded1, "r2": loaded2})
    assert agree["shared_packets"] == 1
    assert agree["gates"]["gate1_ipe_verdict"]["exact_all_rater_agreement"] == 1.0

    agree_out = tmp_path / "agree.json"
    rc = human_cli_main(["--compare-csvs", str(rater1_csv), str(rater2_csv), "--output", str(agree_out)])
    assert rc == 0
    assert agree_out.exists()
    assert json.loads(agree_out.read_text(encoding="utf-8"))["shared_packets"] == 1
    assert human_cli_main(["--compare-csvs", str(rater1_csv), str(rater2_csv)]) == 0
    agree_default = ROOT / "eval" / "human_agreement.json"
    assert agree_default.exists()
    agree_default.unlink()

    # Verify two_stage lock-and-reveal persists Stage 1 blind_checklist before unlocking Stage 2 SQL.
    ts_s1 = tmp_path / "ts_s1.csv"
    ts_s2 = tmp_path / "ts_s2.csv"
    ts_metrics = tmp_path / "ts_metrics.json"
    ts_answers = iter(
        [
            "rater_ts",
            "1",
            "1",
            "Stage 1 tentative pass",
            "SELECT COUNT(*) FROM backup_jobs",
            "done",
            "2",
            "Stage 2 SQL mismatch reject",
            "q",
        ]
    )
    ts_res = run_interactive_review(
        csv_path=ts_s1,
        stage2_csv_path=ts_s2,
        packets_dir=ROOT / "eval" / "packets",
        manifest_path=ROOT / "eval" / "packets_manifest.json",
        metrics_out=ts_metrics,
        duckdb_path=ROOT / "db" / "itgc_audit.duckdb",
        mode="two_stage",
        shuffle=True,
        seed=42,
        input_fn=lambda _prompt: next(ts_answers),
    )
    assert ts_res["total_packets"] == 1
    assert ts_res["review_mode"] == "blind_checklist"
    assert ts_res["stage2_sql_assisted"]["review_mode"] == "sql_assisted"
    assert (tmp_path / "ts_metrics_sql_stage2.json").exists()
    s1_rows = load_predictions_csv(ts_s1)
    s2_rows = load_predictions_csv(ts_s2)
    assert len(s1_rows) == 1 and len(s2_rows) == 1
    assert "[mode=blind_checklist, stage=1]" in s1_rows[0]["manual_notes"]
    assert "[mode=sql_assisted, stage=2, sql_steps=1]" in s2_rows[0]["manual_notes"]


