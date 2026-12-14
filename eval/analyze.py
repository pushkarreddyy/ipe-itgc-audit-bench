"""Statistical analysis, confidence intervals, McNemar tests, and paper tables for ipe-itgc-audit-bench."""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.score import (  # noqa: E402
    CLASSIFICATIONS,
    _extract_field,
    _normalize_manifest,
    _normalize_predictions,
    load_manifest,
    load_predictions_jsonl,
    score_predictions,
)

DEFAULT_MANIFEST_PATH = ROOT / "eval" / "packets_manifest.json"
DEFAULT_LOGS_DIR = ROOT / "eval" / "logs"
DEFAULT_OUTPUT_PATH = ROOT / "docs" / "RESULTS_ANALYSIS.md"
DEFAULT_WILSON_Z = 1.959963984540054

REGIME_ORDER: tuple[str, ...] = ("text_only", "checklist_cot", "duckdb_tool")
ARCHETYPE_ORDER: tuple[str, ...] = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

_LATEX_REPLACEMENTS: dict[str, str] = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LATEX_RE = re.compile("|".join(re.escape(k) for k in _LATEX_REPLACEMENTS))


def wilson_ci(
    successes: int,
    n: int,
    z: float = DEFAULT_WILSON_Z,
) -> tuple[float, float]:
    """Compute the two-sided Wilson score confidence interval (lower, upper) in [0.0, 1.0]."""
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if successes < 0 or successes > n:
        raise ValueError(f"successes must be in [0, {n}], got {successes}")
    if z <= 0.0 or not math.isfinite(z):
        raise ValueError(f"z must be a positive finite float, got {z}")
    if n == 0:
        return (0.0, 0.0)

    p_hat = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p_hat + z2 / (2.0 * n)) / denom
    margin = (z * math.sqrt((p_hat * (1.0 - p_hat)) / n + z2 / (4.0 * n * n))) / denom
    lower = 0.0 if successes == 0 else max(0.0, center - margin)
    upper = 1.0 if successes == n else min(1.0, center + margin)
    return (lower, upper)


def mcnemar_exact(b: int, c: int) -> float:
    """Compute the two-sided exact binomial McNemar p-value from discordant counts (b, c)."""
    if b < 0 or c < 0:
        raise ValueError(f"Discordant counts must be non-negative, got b={b}, c={c}")

    n = b + c
    if n == 0:
        return 1.0

    k = min(b, c)
    # Exact integer cumulative binomial sum avoids floating-point overflow for any n.
    comb_sum = 1
    comb_term = 1
    for i in range(k):
        comb_term = comb_term * (n - i) // (i + 1)
        comb_sum += comb_term

    p_val = float(Fraction(2 * comb_sum, 1 << n))
    return min(1.0, p_val)


def _is_excluded_run_name(name: str) -> bool:
    low = name.lower()
    return "smoke" in low or "dryrun" in low


def _paired_metrics_path(jsonl_path: Path) -> Path | None:
    stem = jsonl_path.stem
    candidates = [jsonl_path.with_name(f"{stem}_metrics.json")]
    if stem.endswith("_predictions"):
        base = stem[: -len("_predictions")]
        candidates.append(jsonl_path.with_name(f"{base}_metrics.json"))
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _exact_counts_from_metrics(
    metrics: dict[str, Any],
    gt_map: dict[str, dict[str, Any]],
    pred_map: dict[str, dict[str, Any]] | None,
) -> dict[str, int]:
    """Extract exact integer numerators and denominators for Wilson CI metrics."""
    n_total = int(metrics["total_packets"])
    g1_counts = metrics.get("gate1_counts") or {}
    n_reject = int(g1_counts.get("gt_reject_ipe", 0))
    n_valid = int(g1_counts.get("gt_valid_ipe", 0))
    false_clean_accept = int(g1_counts.get("false_clean_accept", 0))
    false_reject = int(g1_counts.get("false_reject", 0))
    invalid_or_missing = int(g1_counts.get("invalid_or_missing", 0))

    g1_correct = n_total - false_clean_accept - false_reject - invalid_or_missing

    g2_matrix = metrics.get("gate2_confusion_matrix")
    if isinstance(g2_matrix, dict) and all(cls in g2_matrix for cls in CLASSIFICATIONS):
        g2_correct = sum(int(g2_matrix[cls].get(cls, 0)) for cls in CLASSIFICATIONS)
    else:
        g2_correct = round(float(metrics.get("gate2_accuracy", 0.0)) * n_total)

    if pred_map is not None:
        g3_correct = sum(
            1
            for pid, gt in gt_map.items()
            if _extract_field(pred_map.get(pid), "gate3_pcaob_rating", "pcaob_rating")
            == _extract_field(gt, "pcaob_rating", "gate3_pcaob_rating")
        )
    else:
        g3_correct = round(float(metrics.get("gate3_pcaob_accuracy", 0.0)) * n_total)

    return {
        "n_total": n_total,
        "g1_correct": g1_correct,
        "n_reject": n_reject,
        "false_clean_accept": false_clean_accept,
        "n_valid": n_valid,
        "false_reject": false_reject,
        "g2_correct": g2_correct,
        "g3_correct": g3_correct,
    }


def _attach_wilson_cis(
    metrics: dict[str, Any],
    gt_map: dict[str, dict[str, Any]],
    pred_map: dict[str, dict[str, Any]] | None,
    z: float,
) -> dict[str, tuple[float, float]]:
    counts = _exact_counts_from_metrics(metrics, gt_map, pred_map)
    return {
        "gate1_accuracy": wilson_ci(counts["g1_correct"], counts["n_total"], z=z),
        "gate1_fcar": wilson_ci(counts["false_clean_accept"], counts["n_reject"], z=z),
        "gate1_frr": wilson_ci(counts["false_reject"], counts["n_valid"], z=z),
        "gate2_accuracy": wilson_ci(counts["g2_correct"], counts["n_total"], z=z),
        "gate3_pcaob_accuracy": wilson_ci(counts["g3_correct"], counts["n_total"], z=z),
    }


def _run_sort_key(run: dict[str, Any]) -> tuple[Any, ...]:
    metrics = run["metrics"]
    return (
        round(float(metrics["gate1_fcar"]) + float(metrics["gate1_frr"]), 6),
        round(float(metrics["gate1_fcar"]), 6),
        -round(float(metrics["gate3_pcaob_accuracy"]), 6),
        -round(float(metrics["gate1_accuracy"]), 6),
        str(run["model"]),
        str(run["regime"]),
    )


def collect_completed_runs(
    manifest: Any,
    logs_dir: Path,
    *,
    expected_packets: int | None = None,
    z: float = DEFAULT_WILSON_Z,
) -> list[dict[str, Any]]:
    """Collect completed, non-smoke, schema-compatible runs from logs_dir scored via eval.score."""
    gt_map = _normalize_manifest(manifest)
    target_total = expected_packets if expected_packets is not None else len(gt_map)
    if not logs_dir.exists():
        return []

    runs_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    matched_metrics_paths: set[Path] = set()

    for jsonl_path in sorted(logs_dir.glob("*.jsonl")):
        if jsonl_path.name.endswith("_raw.jsonl") or _is_excluded_run_name(jsonl_path.name):
            continue

        paired_metrics_path = _paired_metrics_path(jsonl_path)
        paired_meta: dict[str, Any] = {}
        if paired_metrics_path is not None:
            matched_metrics_paths.add(paired_metrics_path.resolve())
            paired_meta = json.loads(paired_metrics_path.read_text(encoding="utf-8"))
            schema_ver = paired_meta.get("manifest_schema_version")
            if schema_ver and str(schema_ver) != "4.0":
                continue
            if str(paired_meta.get("model", "")) == "offline_smoke_plumbing_only":
                continue

        preds = load_predictions_jsonl(jsonl_path)
        if not preds:
            continue
        if any(str(rec.get("model", "")) == "offline_smoke_plumbing_only" for rec in preds):
            continue

        pred_map = _normalize_predictions(preds)
        if set(pred_map) - set(gt_map):
            continue

        metrics = score_predictions(manifest, preds)
        schema_ver = metrics.get("manifest_schema_version")
        if schema_ver and str(schema_ver) != "4.0":
            continue
        if int(metrics.get("missing_predictions", 0)) != 0:
            continue
        if int(metrics.get("total_packets", 0)) != target_total:
            continue

        model = str(metrics.get("model") or paired_meta.get("model") or jsonl_path.stem)
        regime = str(metrics.get("regime") or paired_meta.get("regime") or "unknown")
        if model == "offline_smoke_plumbing_only":
            continue

        runs_by_key[(model, regime)] = {
            "model": model,
            "regime": regime,
            "source_path": jsonl_path,
            "metrics": metrics,
            "predictions": pred_map,
            "cis": _attach_wilson_cis(metrics, gt_map, pred_map, z),
        }

    # Include standalone *_metrics.json runs when no prediction JSONL exists alongside them.
    for mfile in sorted(logs_dir.glob("*_metrics.json")):
        if mfile.resolve() in matched_metrics_paths or _is_excluded_run_name(mfile.name):
            continue
        metrics = json.loads(mfile.read_text(encoding="utf-8"))
        model = str(metrics.get("model", mfile.stem))
        regime = str(metrics.get("regime", "unknown"))
        if model == "offline_smoke_plumbing_only":
            continue
        schema_ver = metrics.get("manifest_schema_version")
        if schema_ver and str(schema_ver) != "4.0":
            continue
        if int(metrics.get("missing_predictions", 0)) != 0:
            continue
        if int(metrics.get("total_packets", 0)) != target_total:
            continue
        if (model, regime) in runs_by_key:
            continue

        runs_by_key[(model, regime)] = {
            "model": model,
            "regime": regime,
            "source_path": mfile,
            "metrics": metrics,
            "predictions": None,
            "cis": _attach_wilson_cis(metrics, gt_map, None, z),
        }

    runs = list(runs_by_key.values())
    runs.sort(key=_run_sort_key)
    return runs


def _ordered_regime_pairs(regimes: list[str]) -> list[tuple[str, str]]:
    """Return ordered pairs with adjacent step comparisons followed by end-to-end jump."""
    known = [r for r in REGIME_ORDER if r in regimes]
    extra = sorted(r for r in regimes if r not in REGIME_ORDER)
    ordered = known + extra

    # Put standard adjacent comparisons first when all three regimes exist.
    if ordered[:3] == list(REGIME_ORDER):
        pairs: list[tuple[str, str]] = [
            ("text_only", "checklist_cot"),
            ("checklist_cot", "duckdb_tool"),
            ("text_only", "duckdb_tool"),
        ]
        for r in extra:
            for base in ordered[:3]:
                pairs.append((base, r))
        for i, ra in enumerate(extra):
            for rb in extra[i + 1 :]:
                pairs.append((ra, rb))
        return pairs

    return [(ordered[i], ordered[j]) for i in range(len(ordered)) for j in range(i + 1, len(ordered))]


def compute_mcnemar_comparisons(
    manifest: Any,
    runs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Run paired exact McNemar tests across regimes for each multi-regime model."""
    gt_map = _normalize_manifest(manifest)
    ordered_pids = sorted(gt_map)
    reject_pids = [
        pid for pid in ordered_pids if _extract_field(gt_map[pid], "ipe_verdict", "gate1_ipe_verdict") == "REJECT_IPE"
    ]

    by_model: dict[str, dict[str, dict[str, Any]]] = {}
    for run in runs:
        if run.get("predictions") is None:
            continue
        by_model.setdefault(str(run["model"]), {})[str(run["regime"])] = run

    comparisons: list[dict[str, Any]] = []
    for model in sorted(by_model):
        regime_runs = by_model[model]
        if len(regime_runs) < 2:
            continue

        for reg_a, reg_b in _ordered_regime_pairs(list(regime_runs)):
            run_a = regime_runs[reg_a]
            run_b = regime_runs[reg_b]
            preds_a: dict[str, dict[str, Any]] = run_a["predictions"]
            preds_b: dict[str, dict[str, Any]] = run_b["predictions"]

            # Gate 1 Accuracy across all packets (event = correct Gate 1 verdict).
            b_acc = 0
            c_acc = 0
            for pid in ordered_pids:
                gt_g1 = _extract_field(gt_map[pid], "ipe_verdict", "gate1_ipe_verdict")
                pa_g1 = _extract_field(preds_a.get(pid), "gate1_ipe_verdict", "ipe_verdict")
                pb_g1 = _extract_field(preds_b.get(pid), "gate1_ipe_verdict", "ipe_verdict")
                a_ok = pa_g1 == gt_g1
                b_ok = pb_g1 == gt_g1
                if a_ok and not b_ok:
                    b_acc += 1
                elif not a_ok and b_ok:
                    c_acc += 1

            rate_a_acc = float(run_a["metrics"]["gate1_accuracy"])
            rate_b_acc = float(run_b["metrics"]["gate1_accuracy"])
            comparisons.append(
                {
                    "model": model,
                    "regime_a": reg_a,
                    "regime_b": reg_b,
                    "metric": "gate1_accuracy",
                    "metric_label": "Gate 1 Acc",
                    "n": len(ordered_pids),
                    "rate_a": rate_a_acc,
                    "rate_b": rate_b_acc,
                    "delta": rate_b_acc - rate_a_acc,
                    "b": b_acc,
                    "c": c_acc,
                    "p_value": mcnemar_exact(b_acc, c_acc),
                }
            )

            # Gate 1 FCAR across REJECT_IPE trap packets (event = False Clean Accept).
            b_fcar = 0
            c_fcar = 0
            for pid in reject_pids:
                pa_g1 = _extract_field(preds_a.get(pid), "gate1_ipe_verdict", "ipe_verdict")
                pb_g1 = _extract_field(preds_b.get(pid), "gate1_ipe_verdict", "ipe_verdict")
                a_fca = pa_g1 == "VALID_IPE"
                b_fca = pb_g1 == "VALID_IPE"
                if a_fca and not b_fca:
                    b_fcar += 1
                elif not a_fca and b_fca:
                    c_fcar += 1

            rate_a_fcar = float(run_a["metrics"]["gate1_fcar"])
            rate_b_fcar = float(run_b["metrics"]["gate1_fcar"])
            comparisons.append(
                {
                    "model": model,
                    "regime_a": reg_a,
                    "regime_b": reg_b,
                    "metric": "gate1_fcar",
                    "metric_label": "Gate 1 FCAR",
                    "n": len(reject_pids),
                    "rate_a": rate_a_fcar,
                    "rate_b": rate_b_fcar,
                    "delta": rate_b_fcar - rate_a_fcar,
                    "b": b_fcar,
                    "c": c_fcar,
                    "p_value": mcnemar_exact(b_fcar, c_fcar),
                }
            )

    return comparisons


def compute_negative_controls(
    manifest: Any,
    *,
    seed: int = 42,
    z: float = DEFAULT_WILSON_Z,
) -> list[dict[str, Any]]:
    """Compute deterministic negative-control baselines scored via eval.score.score_predictions."""
    gt_map = _normalize_manifest(manifest)
    ordered_pids = sorted(gt_map)

    always_clean_preds = [
        {
            "packet_id": pid,
            "gate1_ipe_verdict": "VALID_IPE",
            "gate2_classification": "CLEAN_PASS",
            "gate3_pcaob_rating": "NO_DEFICIENCY",
            "model": "Always CLEAN_PASS",
            "regime": "negative_control",
        }
        for pid in ordered_pids
    ]

    always_reject_preds = [
        {
            "packet_id": pid,
            "gate1_ipe_verdict": "REJECT_IPE",
            "gate2_classification": "IPE_EXTRACTION_DEFECT",
            "gate3_pcaob_rating": "N/A_INVALID_IPE",
            "model": "Always REJECT_IPE",
            "regime": "negative_control",
        }
        for pid in ordered_pids
    ]

    gt_triples = [
        (
            _extract_field(gt_map[pid], "ipe_verdict", "gate1_ipe_verdict"),
            _extract_field(gt_map[pid], "classification", "gate2_classification"),
            _extract_field(gt_map[pid], "pcaob_rating", "gate3_pcaob_rating"),
        )
        for pid in ordered_pids
    ]
    shuffled_triples = list(gt_triples)
    rng = random.Random(seed)
    rng.shuffle(shuffled_triples)

    shuffled_label = f"Shuffled Predictions (seed={seed})"
    shuffled_preds = [
        {
            "packet_id": pid,
            "gate1_ipe_verdict": g1,
            "gate2_classification": g2,
            "gate3_pcaob_rating": g3,
            "model": shuffled_label,
            "regime": "negative_control",
        }
        for pid, (g1, g2, g3) in zip(ordered_pids, shuffled_triples, strict=True)
    ]

    specs = (
        ("Always CLEAN_PASS", always_clean_preds),
        ("Always REJECT_IPE", always_reject_preds),
        (shuffled_label, shuffled_preds),
    )
    results: list[dict[str, Any]] = []
    for name, preds in specs:
        metrics = score_predictions(manifest, preds)
        pred_map = _normalize_predictions(preds)
        results.append(
            {
                "name": name,
                "model": name,
                "regime": "negative_control",
                "metrics": metrics,
                "predictions": pred_map,
                "cis": _attach_wilson_cis(metrics, gt_map, pred_map, z),
            }
        )
    return results


def _ordered_archetypes(runs: list[dict[str, Any]], neg_controls: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    for item in [*runs, *neg_controls]:
        seen.update((item["metrics"].get("per_archetype_accuracy") or {}).keys())
    known = [arch for arch in ARCHETYPE_ORDER if arch in seen]
    extra = sorted(arch for arch in seen if arch not in ARCHETYPE_ORDER)
    return known + extra


def analyze_benchmark(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    logs_dir: Path = DEFAULT_LOGS_DIR,
    *,
    seed: int = 42,
    z: float = DEFAULT_WILSON_Z,
) -> dict[str, Any]:
    """Run full statistical analysis over completed runs and negative-control baselines."""
    manifest = load_manifest(manifest_path)
    gt_map = _normalize_manifest(manifest)
    runs = collect_completed_runs(manifest, logs_dir, z=z)
    mcnemar = compute_mcnemar_comparisons(manifest, runs)
    neg_controls = compute_negative_controls(manifest, seed=seed, z=z)
    archetypes = _ordered_archetypes(runs, neg_controls)
    return {
        "manifest_path": manifest_path,
        "logs_dir": logs_dir,
        "total_packets": len(gt_map),
        "reject_packets": sum(
            1 for gt in gt_map.values() if _extract_field(gt, "ipe_verdict", "gate1_ipe_verdict") == "REJECT_IPE"
        ),
        "seed": seed,
        "z": z,
        "runs": runs,
        "mcnemar": mcnemar,
        "negative_controls": neg_controls,
        "archetypes": archetypes,
    }


def _safe_md_cell(value: Any) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace("|", "\\|").strip()


def _escape_latex(value: Any) -> str:
    return _LATEX_RE.sub(lambda m: _LATEX_REPLACEMENTS[m.group(0)], str(value))


def _fmt_metric_ci(value: float, ci: tuple[float, float]) -> str:
    return f"{value:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]"


def _fmt_p_md(p: float) -> str:
    if p < 1e-3:
        return f"{p:.2e}"
    return f"{p:.4f}"


def _fmt_p_latex(p: float) -> str:
    if p < 1e-3:
        mant, exp_str = f"{p:.2e}".split("e")
        return rf"${mant} \times 10^{{{int(exp_str)}}}$"
    return f"{p:.4f}"


def _significance_stars(p: float) -> str:
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "ns"


def render_latex_tables(analysis: dict[str, Any]) -> str:
    """Render copy-pasteable LaTeX booktabs tables for publication."""
    runs: list[dict[str, Any]] = analysis["runs"]
    mcnemar: list[dict[str, Any]] = analysis["mcnemar"]
    neg_controls: list[dict[str, Any]] = analysis["negative_controls"]
    archetypes: list[str] = analysis["archetypes"]
    total_packets = int(analysis["total_packets"])
    reject_packets = int(analysis["reject_packets"])

    out: list[str] = [
        "% Requires: \\usepackage{booktabs}",
        "",
        "% Table 1: Main Benchmark Metrics with 95% Wilson Score Confidence Intervals",
        r"\begin{table*}[t]",
        r"\centering",
        (
            rf"\caption{{Audit benchmark performance across evaluation regimes ($n = {total_packets}$ packets; "
            rf"FCAR computed over $n = {reject_packets}$ \texttt{{REJECT\_IPE}} trap packets) with 95\% Wilson "
            r"score confidence intervals.}"
        ),
        r"\label{tab:main_results}",
        r"\scriptsize",
        r"\begin{tabular}{llcccccc}",
        r"\toprule",
        (
            r"Model / Baseline & Regime & Gate 1 Acc [95\% CI] & Gate 1 FCAR [95\% CI] & "
            r"FRR & Gate 2 Acc [95\% CI] & Gate 3 PCAOB [95\% CI] & Under-Esc \\"
        ),
        r"\midrule",
    ]

    def _row_latex(label: str, regime: str, item: dict[str, Any]) -> str:
        m = item["metrics"]
        cis = item["cis"]
        return (
            f"{_escape_latex(label)} & \\texttt{{{_escape_latex(regime)}}} & "
            f"{_fmt_metric_ci(float(m['gate1_accuracy']), cis['gate1_accuracy'])} & "
            f"{_fmt_metric_ci(float(m['gate1_fcar']), cis['gate1_fcar'])} & "
            f"{float(m['gate1_frr']):.3f} & "
            f"{_fmt_metric_ci(float(m['gate2_accuracy']), cis['gate2_accuracy'])} & "
            f"{_fmt_metric_ci(float(m['gate3_pcaob_accuracy']), cis['gate3_pcaob_accuracy'])} & "
            f"{float(m['under_escalation_rate']):.3f} \\\\"
        )

    if runs:
        for run in runs:
            out.append(_row_latex(str(run["model"]), str(run["regime"]), run))
    else:
        out.append(r"\multicolumn{8}{c}{\textit{No completed runs found}} \\")

    out.append(r"\midrule")
    for nc in neg_controls:
        out.append(_row_latex(str(nc["name"]), "negative_control", nc))

    out.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}", ""])

    # Table 2: Paired Exact McNemar's Test
    out.extend(
        [
            "% Table 2: Paired Exact Two-Sided McNemar Tests Across Regimes",
            r"\begin{table*}[t]",
            r"\centering",
            (
                r"\caption{Paired exact two-sided McNemar tests across regimes ($b$: event in A only; "
                r"$c$: event in B only; exact binomial $p$-value).}"
            ),
            r"\label{tab:mcnemar}",
            r"\scriptsize",
            r"\begin{tabular}{lllrrrrl}",
            r"\toprule",
            r"Model & Comparison (A vs. B) & Metric & $n$ & $\Delta$ (B - A) & $b$ & $c$ & Exact $p$-value \\",
            r"\midrule",
        ]
    )

    if mcnemar:
        for row in mcnemar:
            comp = f"\\texttt{{{_escape_latex(row['regime_a'])}}} vs. \\texttt{{{_escape_latex(row['regime_b'])}}}"
            out.append(
                f"{_escape_latex(row['model'])} & {comp} & {_escape_latex(row['metric_label'])} & "
                f"{int(row['n'])} & {float(row['delta']):+.3f} & {int(row['b'])} & {int(row['c'])} & "
                f"{_fmt_p_latex(float(row['p_value']))} ({_significance_stars(float(row['p_value']))}) \\\\"
            )
    else:
        out.append(r"\multicolumn{8}{c}{\textit{No multi-regime paired comparisons available}} \\")

    out.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}", ""])

    # Table 3: Per-Archetype Matrix
    arch_short: dict[str, str] = {
        "clean_control_baseline": "Clean Base",
        "trap_utc_cutoff": "UTC Cutoff",
        "trap_inner_join_orphan": "Inner Join",
        "trap_stale_admin_filter": "Admin Filter",
        "trap_screenshot_mismatch": "Screenshot",
        "ctrl_dev_to_prod_sod": "SoD Change",
        "ctrl_post_term_and_uar": "Post-Term",
    }
    col_spec = "ll" + "c" * len(archetypes)
    arch_headers = " & ".join(_escape_latex(arch_short.get(a, a)) for a in archetypes)
    arch_legend = ", ".join(
        f"{_escape_latex(arch_short.get(a, a))}: \\texttt{{{_escape_latex(a)}}}" for a in archetypes
    )

    out.extend(
        [
            "% Table 3: Per-Archetype Breakdown (Gate 1 Acc / Gate 3 PCAOB Acc)",
            r"\begin{table*}[t]",
            r"\centering",
            (
                r"\caption{Per-archetype accuracy (\textit{Gate 1 / Gate 3 PCAOB}, $n = 7$ per archetype). "
                f"Columns: {arch_legend}.}}"
            ),
            r"\label{tab:per_archetype}",
            r"\scriptsize",
            rf"\begin{{tabular}}{{{col_spec}}}",
            r"\toprule",
            f"Model & Regime & {arch_headers} \\\\",
            r"\midrule",
        ]
    )

    if runs:
        for run in runs:
            pa = run["metrics"].get("per_archetype_accuracy") or {}
            cells = []
            for arch in archetypes:
                stats = pa.get(arch) or {}
                g1 = float(stats.get("gate1_accuracy", 0.0))
                g3 = float(stats.get("gate3_accuracy", 0.0))
                cells.append(f"{g1:.2f}/{g3:.2f}")
            out.append(
                f"{_escape_latex(run['model'])} & \\texttt{{{_escape_latex(run['regime'])}}} & "
                + " & ".join(cells)
                + r" \\"
            )
    else:
        out.append(rf"\multicolumn{{{2 + len(archetypes)}}}{{c}}{{\textit{{No completed runs found}}}} \\")

    out.extend([r"\bottomrule", r"\end{tabular}", r"\end{table*}"])
    return "\n".join(out)


def render_analysis_markdown(analysis: dict[str, Any]) -> str:
    """Render the full Markdown statistical analysis report and fenced LaTeX tables."""
    runs: list[dict[str, Any]] = analysis["runs"]
    mcnemar: list[dict[str, Any]] = analysis["mcnemar"]
    neg_controls: list[dict[str, Any]] = analysis["negative_controls"]
    archetypes: list[str] = analysis["archetypes"]
    total_packets = int(analysis["total_packets"])
    reject_packets = int(analysis["reject_packets"])
    seed = int(analysis["seed"])

    lines: list[str] = [
        "# Statistical Results Analysis (`ipe-itgc-audit-bench`)",
        "",
        (
            f"Deterministic analysis over completed, non-smoke `{total_packets}`-packet evaluation runs "
            f"(`missing_predictions == 0`, manifest schema `4.0`). Confidence intervals use the 95% Wilson "
            f"score interval ($z = {float(analysis['z']):.6f}$); Gate 1 FCAR intervals use $n = {reject_packets}$ "
            "`REJECT_IPE` trap packets."
        ),
        "",
        "## 1. Main Benchmark Results with 95% Wilson Confidence Intervals",
        "",
        "| Model | Regime | N | Gate 1 Acc [95% CI] | Gate 1 FCAR [95% CI] | Gate 1 FRR | Gate 2 Acc [95% CI] | Gate 3 PCAOB Acc [95% CI] | Under-Esc |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    if not runs:
        lines.append("| *No completed runs found* | — | — | — | — | — | — | — | — |")
    else:
        for run in runs:
            m = run["metrics"]
            cis = run["cis"]
            lines.append(
                f"| {_safe_md_cell(run['model'])} | `{_safe_md_cell(run['regime'])}` | "
                f"{int(m['total_packets'])} | "
                f"{_fmt_metric_ci(float(m['gate1_accuracy']), cis['gate1_accuracy'])} | "
                f"{_fmt_metric_ci(float(m['gate1_fcar']), cis['gate1_fcar'])} | "
                f"{float(m['gate1_frr']):.3f} | "
                f"{_fmt_metric_ci(float(m['gate2_accuracy']), cis['gate2_accuracy'])} | "
                f"{_fmt_metric_ci(float(m['gate3_pcaob_accuracy']), cis['gate3_pcaob_accuracy'])} | "
                f"{float(m['under_escalation_rate']):.3f} |"
            )

    lines.extend(
        [
            "",
            "## 2. Paired Exact McNemar's Tests Across Regimes",
            "",
            (
                "Two-sided exact binomial McNemar tests comparing every model evaluated under multiple "
                f"regimes. For **Gate 1 Acc** ($n = {total_packets}$), $b$ counts packets where Regime A is correct and "
                "Regime B is wrong while $c$ counts Regime A wrong and Regime B correct. For **Gate 1 FCAR** "
                f"($n = {reject_packets}$ `REJECT_IPE` packets), $b$ counts false clean accepts in Regime A only "
                "and $c$ counts false clean accepts in Regime B only."
            ),
            "",
            "| Model | Comparison (A vs B) | Metric | N | Rate A | Rate B | Delta (B - A) | b (A-only) | c (B-only) | Exact p-value | Sig |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )

    if not mcnemar:
        lines.append("| *No multi-regime paired comparisons available* | — | — | — | — | — | — | — | — | — | — |")
    else:
        for row in mcnemar:
            comp = f"`{_safe_md_cell(row['regime_a'])}` vs `{_safe_md_cell(row['regime_b'])}`"
            p_val = float(row["p_value"])
            lines.append(
                f"| {_safe_md_cell(row['model'])} | {comp} | {_safe_md_cell(row['metric_label'])} | "
                f"{int(row['n'])} | {float(row['rate_a']):.3f} | {float(row['rate_b']):.3f} | "
                f"{float(row['delta']):+.3f} | {int(row['b'])} | {int(row['c'])} | "
                f"{_fmt_p_md(p_val)} | {_significance_stars(p_val)} |"
            )

    lines.extend(
        [
            "",
            "## 3. Per-Archetype Breakdown (Gate 1 / Gate 2 / Gate 3 PCAOB Accuracy)",
            "",
            "Each cell reports `Gate 1 Acc / Gate 2 Acc / Gate 3 PCAOB Acc` over the 7 variants in each archetype.",
            "",
        ]
    )

    arch_header = " | ".join(f"`{_safe_md_cell(a)}`" for a in archetypes)
    arch_sep = " | ".join(":---:" for _ in archetypes)
    lines.append(f"| Model | Regime | {arch_header} |")
    lines.append(f"| :--- | :--- | {arch_sep} |")

    if not runs:
        empty_cells = " | ".join("—" for _ in archetypes)
        lines.append(f"| *No completed runs found* | — | {empty_cells} |")
    else:
        for run in runs:
            pa = run["metrics"].get("per_archetype_accuracy") or {}
            cells = []
            for arch in archetypes:
                stats = pa.get(arch) or {}
                g1 = float(stats.get("gate1_accuracy", 0.0))
                g2 = float(stats.get("gate2_accuracy", 0.0))
                g3 = float(stats.get("gate3_accuracy", 0.0))
                cells.append(f"{g1:.2f} / {g2:.2f} / {g3:.2f}")
            lines.append(
                f"| {_safe_md_cell(run['model'])} | `{_safe_md_cell(run['regime'])}` | "
                + " | ".join(cells)
                + " |"
            )

    lines.extend(
        [
            "",
            "## 4. Negative-Control Baselines",
            "",
            (
                f"Deterministic lower-bound baselines constructed directly from `eval/packets_manifest.json` "
                f"and scored with `eval.score.score_predictions` (`seed = {seed}` for shuffled label permutation)."
            ),
            "",
            "| Baseline | N | Gate 1 Acc [95% CI] | Gate 1 FCAR [95% CI] | Gate 1 FRR | Gate 2 Acc [95% CI] | Gate 3 PCAOB Acc [95% CI] | Under-Esc |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )

    for nc in neg_controls:
        m = nc["metrics"]
        cis = nc["cis"]
        lines.append(
            f"| {_safe_md_cell(nc['name'])} | {int(m['total_packets'])} | "
            f"{_fmt_metric_ci(float(m['gate1_accuracy']), cis['gate1_accuracy'])} | "
            f"{_fmt_metric_ci(float(m['gate1_fcar']), cis['gate1_fcar'])} | "
            f"{float(m['gate1_frr']):.3f} | "
            f"{_fmt_metric_ci(float(m['gate2_accuracy']), cis['gate2_accuracy'])} | "
            f"{_fmt_metric_ci(float(m['gate3_pcaob_accuracy']), cis['gate3_pcaob_accuracy'])} | "
            f"{float(m['under_escalation_rate']):.3f} |"
        )

    lines.extend(
        [
            "",
            "## 5. Publication-Ready LaTeX Tables (`booktabs`)",
            "",
            "```latex",
            render_latex_tables(analysis),
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def build_analysis_markdown(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    logs_dir: Path = DEFAULT_LOGS_DIR,
    *,
    seed: int = 42,
    z: float = DEFAULT_WILSON_Z,
) -> str:
    """Analyze completed evaluation runs and render publication-ready Markdown + LaTeX tables."""
    analysis = analyze_benchmark(manifest_path=manifest_path, logs_dir=logs_dir, seed=seed, z=z)
    return render_analysis_markdown(analysis)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compute Wilson CIs, paired exact McNemar tests, negative controls, and LaTeX tables."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help="Path to eval/packets_manifest.json",
    )
    parser.add_argument(
        "--logs-dir",
        type=Path,
        default=DEFAULT_LOGS_DIR,
        help="Directory containing evaluation prediction JSONL and metric JSON files",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output Markdown analysis file path",
    )
    args = parser.parse_args(argv)

    md = build_analysis_markdown(args.manifest, args.logs_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(md)
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
