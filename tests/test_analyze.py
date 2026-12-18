"""Unit tests for statistical analysis, Wilson CIs, exact McNemar tests, negative controls, and LaTeX tables."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.analyze import (  # noqa: E402
    ARCHETYPE_ORDER,
    analyze_benchmark,
    build_analysis_markdown,
    collect_completed_runs,
    compute_mcnemar_comparisons,
    compute_negative_controls,
    mcnemar_exact,
    wilson_ci,
)
from eval.score import load_manifest, score_predictions  # noqa: E402

MANIFEST_PATH = ROOT / "eval" / "packets_manifest.json"


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    content = "\n".join(json.dumps(rec) for rec in records) + ("\n" if records else "")
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def _gt_predictions(
    manifest: dict[str, Any],
    *,
    model: str,
    regime: str,
    use_short_keys: bool = False,
) -> list[dict[str, Any]]:
    preds: list[dict[str, Any]] = []
    for entry in manifest["packets"]:
        if use_short_keys:
            preds.append(
                {
                    "packet_id": entry["packet_id"],
                    "model": model,
                    "regime": regime,
                    "ipe_verdict": entry["ipe_verdict"],
                    "classification": entry["classification"],
                    "pcaob_rating": entry["pcaob_rating"],
                }
            )
        else:
            preds.append(
                {
                    "packet_id": entry["packet_id"],
                    "model": model,
                    "regime": regime,
                    "gate1_ipe_verdict": entry["ipe_verdict"],
                    "gate2_classification": entry["classification"],
                    "gate3_pcaob_rating": entry["pcaob_rating"],
                }
            )
    return preds


def test_wilson_ci_known_values_and_validation() -> None:
    """Verify exact Wilson 95% score CI formulas, boundary clamping, and input checks."""
    z = 1.959963984540054
    z2 = z * z

    low0, high0 = wilson_ci(0, 49)
    assert low0 == 0.0
    assert math.isclose(high0, z2 / (49 + z2), abs_tol=1e-12)

    low1, high1 = wilson_ci(49, 49)
    assert math.isclose(low1, 49 / (49 + z2), abs_tol=1e-12)
    assert high1 == 1.0

    low_fcar, high_fcar = wilson_ci(0, 28)
    assert low_fcar == 0.0
    assert math.isclose(high_fcar, z2 / (28 + z2), abs_tol=1e-12)

    low_mid, high_mid = wilson_ci(24, 49)
    assert 0.0 < low_mid < (24 / 49) < high_mid < 1.0
    assert wilson_ci(0, 0) == (0.0, 0.0)

    for bad_args in ((-1, 10), (11, 10), (0, -1)):
        with pytest.raises(ValueError):
            wilson_ci(*bad_args)
    with pytest.raises(ValueError):
        wilson_ci(1, 2, z=0.0)


def test_mcnemar_exact_known_values_symmetry_and_large_n() -> None:
    """Verify exact two-sided binomial McNemar p-values, capping, symmetry, and overflow safety."""
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(3, 3) == 1.0
    assert math.isclose(mcnemar_exact(0, 5), 2.0 / 32.0, abs_tol=1e-12)
    assert math.isclose(mcnemar_exact(0, 6), 2.0 / 64.0, abs_tol=1e-12)
    assert math.isclose(mcnemar_exact(2, 4), 44.0 / 64.0, abs_tol=1e-12)
    assert math.isclose(mcnemar_exact(0, 28), 2.0 * (0.5**28), abs_tol=1e-15)
    assert math.isclose(mcnemar_exact(14, 2), mcnemar_exact(2, 14), abs_tol=1e-15)

    large_p = mcnemar_exact(500, 600)
    assert 0.0 < large_p < 0.01

    for bad in ((-1, 0), (0, -2)):
        with pytest.raises(ValueError):
            mcnemar_exact(*bad)


def test_negative_controls_deterministic_and_consistent_with_scorer() -> None:
    """Verify deterministic negative controls reuse eval.score.score_predictions and match expected rates."""
    manifest = load_manifest(MANIFEST_PATH)
    first = compute_negative_controls(manifest, seed=42)
    second = compute_negative_controls(manifest, seed=42)

    assert [item["name"] for item in first] == [
        "Always CLEAN_PASS",
        "Always REJECT_IPE",
        "Shuffled Predictions (seed=42)",
    ]
    assert [item["metrics"] for item in first] == [item["metrics"] for item in second]
    assert [item["cis"] for item in first] == [item["cis"] for item in second]

    always_clean = first[0]["metrics"]
    assert math.isclose(always_clean["gate1_accuracy"], 21 / 49, abs_tol=1e-6)
    assert math.isclose(always_clean["gate1_fcar"], 1.0, abs_tol=1e-6)
    assert math.isclose(always_clean["gate1_frr"], 0.0, abs_tol=1e-6)
    assert math.isclose(always_clean["gate2_accuracy"], 7 / 49, abs_tol=1e-6)
    assert math.isclose(always_clean["gate3_pcaob_accuracy"], 7 / 49, abs_tol=1e-6)
    assert math.isclose(always_clean["under_escalation_rate"], 1.0, abs_tol=1e-6)

    always_reject = first[1]["metrics"]
    assert math.isclose(always_reject["gate1_accuracy"], 28 / 49, abs_tol=1e-6)
    assert math.isclose(always_reject["gate1_fcar"], 0.0, abs_tol=1e-6)
    assert math.isclose(always_reject["gate1_frr"], 1.0, abs_tol=1e-6)
    assert math.isclose(always_reject["gate3_pcaob_accuracy"], 28 / 49, abs_tol=1e-6)
    assert math.isclose(always_reject["under_escalation_rate"], 0.0, abs_tol=1e-6)

    shuffled = first[2]
    assert shuffled["metrics"]["total_packets"] == 49
    assert shuffled["metrics"]["gate1_counts"]["gt_reject_ipe"] == 28
    re_scored = score_predictions(manifest, list(shuffled["predictions"].values()))
    assert re_scored == shuffled["metrics"]


def test_collect_completed_runs_filters_smoke_partial_empty_and_legacy_v3(tmp_path: Path) -> None:
    """Verify run collector includes only completed, non-smoke, 49-packet v4 runs."""
    manifest = load_manifest(MANIFEST_PATH)
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()

    # 1. Completed JSONL + paired metrics
    preds_a_text = _gt_predictions(manifest, model="model-alpha", regime="text_only")
    _write_jsonl(logs_dir / "v4_alpha_text_only.jsonl", preds_a_text)
    (logs_dir / "v4_alpha_text_only_metrics.json").write_text(
        json.dumps(score_predictions(manifest, preds_a_text)),
        encoding="utf-8",
    )

    # 2. Completed JSONL without paired metrics file (must auto-score via eval.score)
    preds_a_cot = _gt_predictions(manifest, model="model-alpha", regime="checklist_cot")
    _write_jsonl(logs_dir / "v4_alpha_checklist_cot.jsonl", preds_a_cot)

    # 3. Completed JSONL with short prediction keys (ipe_verdict/classification/pcaob_rating)
    preds_a_tool = _gt_predictions(manifest, model="model-alpha", regime="duckdb_tool", use_short_keys=True)
    _write_jsonl(logs_dir / "v4_alpha_duckdb_tool.jsonl", preds_a_tool)

    # 4. Standalone verified metrics JSON (no JSONL alongside it)
    preds_b_tool = _gt_predictions(manifest, model="model-beta", regime="duckdb_tool")
    (logs_dir / "v4_beta_duckdb_tool_metrics.json").write_text(
        json.dumps(score_predictions(manifest, preds_b_tool)),
        encoding="utf-8",
    )

    # Excluded: smoke, dryrun, raw log, partial (7/49), empty, legacy v3
    _write_jsonl(
        logs_dir / "text_only_smoke_predictions.jsonl",
        _gt_predictions(manifest, model="offline_smoke_plumbing_only", regime="text_only"),
    )
    _write_jsonl(
        logs_dir / "dryrun_duckdb_tool.jsonl",
        _gt_predictions(manifest, model="dryrun-model", regime="duckdb_tool"),
    )
    _write_jsonl(logs_dir / "v4_alpha_text_only_raw.jsonl", preds_a_text)
    _write_jsonl(logs_dir / "v4_partial_text_only.jsonl", preds_a_text[:7])
    (logs_dir / "v4_empty_text_only.jsonl").write_text("", encoding="utf-8")
    (logs_dir / "legacy_v3_metrics.json").write_text(
        json.dumps(
            {
                "manifest_schema_version": "3.0",
                "model": "legacy-v3",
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
    _write_jsonl(
        logs_dir / "legacy_v3_run.jsonl",
        _gt_predictions(manifest, model="legacy-v3-paired", regime="text_only"),
    )
    (logs_dir / "legacy_v3_run_metrics.json").write_text(
        json.dumps({"manifest_schema_version": "3.0", "model": "legacy-v3-paired", "regime": "text_only"}),
        encoding="utf-8",
    )

    runs = collect_completed_runs(manifest, logs_dir)
    found = {(r["model"], r["regime"]) for r in runs}
    assert found == {
        ("model-alpha", "text_only"),
        ("model-alpha", "checklist_cot"),
        ("model-alpha", "duckdb_tool"),
        ("model-beta", "duckdb_tool"),
    }
    for run in runs:
        assert run["cis"]["gate1_accuracy"] == wilson_ci(49, 49)
        assert run["cis"]["gate1_fcar"] == wilson_ci(0, 28)


def test_mcnemar_comparisons_exact_counts_and_single_regime_excluded(tmp_path: Path) -> None:
    """Verify paired discordant counts (b, c) and exact p-values across 3 regimes on known synthetic data."""
    manifest = load_manifest(MANIFEST_PATH)
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()

    trap_ids = [p["packet_id"] for p in manifest["packets"] if p["ipe_verdict"] == "REJECT_IPE"]
    valid_ids = [p["packet_id"] for p in manifest["packets"] if p["ipe_verdict"] == "VALID_IPE"]
    assert len(trap_ids) == 28 and len(valid_ids) == 21

    # text_only: misses first 20 traps (false clean accept), gets all 21 valid packets right
    text_preds = _gt_predictions(manifest, model="synthetic-m", regime="text_only")
    for rec in text_preds:
        if rec["packet_id"] in set(trap_ids[:20]):
            rec["gate1_ipe_verdict"] = "VALID_IPE"
            rec["gate2_classification"] = "CLEAN_PASS"
            rec["gate3_pcaob_rating"] = "NO_DEFICIENCY"

    # checklist_cot: misses first 6 traps, plus false-rejects 1 valid packet (valid_ids[0])
    cot_preds = _gt_predictions(manifest, model="synthetic-m", regime="checklist_cot")
    for rec in cot_preds:
        if rec["packet_id"] in set(trap_ids[:6]):
            rec["gate1_ipe_verdict"] = "VALID_IPE"
            rec["gate2_classification"] = "CLEAN_PASS"
            rec["gate3_pcaob_rating"] = "NO_DEFICIENCY"
        elif rec["packet_id"] == valid_ids[0]:
            rec["gate1_ipe_verdict"] = "REJECT_IPE"
            rec["gate2_classification"] = "IPE_EXTRACTION_DEFECT"
            rec["gate3_pcaob_rating"] = "N/A_INVALID_IPE"

    # duckdb_tool: 49/49 perfect
    tool_preds = _gt_predictions(manifest, model="synthetic-m", regime="duckdb_tool")

    # Single-regime model must be excluded from within-model paired McNemar table
    single_preds = _gt_predictions(manifest, model="single-regime-model", regime="duckdb_tool")

    _write_jsonl(logs_dir / "m_text.jsonl", text_preds)
    _write_jsonl(logs_dir / "m_cot.jsonl", cot_preds)
    _write_jsonl(logs_dir / "m_tool.jsonl", tool_preds)
    _write_jsonl(logs_dir / "single.jsonl", single_preds)

    runs = collect_completed_runs(manifest, logs_dir)
    comps = compute_mcnemar_comparisons(manifest, runs)
    assert all(c["model"] == "synthetic-m" for c in comps)
    assert len(comps) == 6

    lookup = {(c["regime_a"], c["regime_b"], c["metric"]): c for c in comps}

    c_tc_acc = lookup[("text_only", "checklist_cot", "gate1_accuracy")]
    assert (c_tc_acc["b"], c_tc_acc["c"]) == (1, 14)
    assert math.isclose(c_tc_acc["p_value"], mcnemar_exact(1, 14), abs_tol=1e-12)

    c_tc_fcar = lookup[("text_only", "checklist_cot", "gate1_fcar")]
    assert (c_tc_fcar["b"], c_tc_fcar["c"]) == (14, 0)
    assert math.isclose(c_tc_fcar["p_value"], mcnemar_exact(14, 0), abs_tol=1e-12)

    c_cd_acc = lookup[("checklist_cot", "duckdb_tool", "gate1_accuracy")]
    assert (c_cd_acc["b"], c_cd_acc["c"]) == (0, 7)
    assert math.isclose(c_cd_acc["p_value"], mcnemar_exact(0, 7), abs_tol=1e-12)

    c_cd_fcar = lookup[("checklist_cot", "duckdb_tool", "gate1_fcar")]
    assert (c_cd_fcar["b"], c_cd_fcar["c"]) == (6, 0)
    assert math.isclose(c_cd_fcar["p_value"], mcnemar_exact(6, 0), abs_tol=1e-12)

    c_td_acc = lookup[("text_only", "duckdb_tool", "gate1_accuracy")]
    assert (c_td_acc["b"], c_td_acc["c"]) == (0, 20)
    assert math.isclose(c_td_acc["p_value"], mcnemar_exact(0, 20), abs_tol=1e-12)

    c_td_fcar = lookup[("text_only", "duckdb_tool", "gate1_fcar")]
    assert (c_td_fcar["b"], c_td_fcar["c"]) == (20, 0)
    assert math.isclose(c_td_fcar["p_value"], mcnemar_exact(20, 0), abs_tol=1e-12)


def test_markdown_latex_escaping_and_cli_roundtrip(tmp_path: Path) -> None:
    """Verify CLI execution, Markdown sections, all 7 archetypes, LaTeX booktabs escaping, and empty logs handling."""
    manifest = load_manifest(MANIFEST_PATH)
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()

    model_name = "org/test_model_100%&v1"
    _write_jsonl(logs_dir / "run_text.jsonl", _gt_predictions(manifest, model=model_name, regime="text_only"))
    _write_jsonl(logs_dir / "run_tool.jsonl", _gt_predictions(manifest, model=model_name, regime="duckdb_tool"))

    out_md = tmp_path / "analysis" / "RESULTS_ANALYSIS.md"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "eval.analyze",
            "--manifest",
            str(MANIFEST_PATH),
            "--logs-dir",
            str(logs_dir),
            "--output",
            str(out_md),
        ],
        cwd=str(ROOT),
        check=True,
    )

    assert out_md.exists()
    raw_bytes = out_md.read_bytes()
    assert b"\r\n" not in raw_bytes
    text = raw_bytes.decode("utf-8")

    for section in (
        "Main Benchmark Results with 95% Wilson Confidence Intervals",
        "Paired Exact McNemar's Tests Across Regimes",
        "Per-Archetype Breakdown",
        "Negative-Control Baselines",
        "Publication-Ready LaTeX Tables",
    ):
        assert section in text

    for arch in ARCHETYPE_ORDER:
        assert arch in text

    assert "Always CLEAN_PASS" in text
    assert "Always REJECT_IPE" in text
    assert "Shuffled Predictions (seed=42)" in text
    assert "```latex" in text
    latex_block = text.split("```latex", 1)[1].split("```", 1)[0]
    assert r"\usepackage{booktabs}" in latex_block
    assert r"\toprule" in latex_block
    assert r"\midrule" in latex_block
    assert r"\bottomrule" in latex_block
    assert r"org/test\_model\_100\%\&v1" in latex_block
    assert r"\texttt{duckdb\_tool}" in latex_block

    # Empty logs directory must still produce valid negative controls and LaTeX without crashing.
    empty_logs = tmp_path / "empty_logs"
    empty_logs.mkdir()
    empty_analysis = analyze_benchmark(MANIFEST_PATH, empty_logs)
    assert empty_analysis["runs"] == []
    assert empty_analysis["mcnemar"] == []
    assert len(empty_analysis["negative_controls"]) == 3
    empty_md = build_analysis_markdown(MANIFEST_PATH, empty_logs)
    assert "No completed runs found" in empty_md
    assert r"\toprule" in empty_md

    from eval.analyze import adjust_pvalues_holm_bh

    holm, bh = adjust_pvalues_holm_bh([0.001, 0.03, 0.50, 1.0])
    assert math.isclose(holm[0], 0.004, abs_tol=1e-9)
    assert math.isclose(holm[1], 0.09, abs_tol=1e-9)
    assert math.isclose(bh[0], 0.004, abs_tol=1e-9)
    assert math.isclose(bh[1], 0.06, abs_tol=1e-9)
    assert "Zero-discordance pairs collapsed" in latex_block
    assert "G3 Cond" in text
    assert "Holm p_adj" in text
    assert "Response Volume & Execution Telemetry" in text
    assert "N/A (0/0)" in text
    assert "--- (0/0)" in latex_block
    assert "Arch 1.00 (G1/G3)" in text
    assert "Arch 1.00 (G1/G3 of 7)" in latex_block
    assert r"q_{\text{BH}}=1.0000" in latex_block
