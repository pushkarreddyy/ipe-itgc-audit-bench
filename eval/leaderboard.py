"""Deterministic Markdown leaderboard builder from verified evaluation metric JSONs."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_HUMAN_METRICS = ROOT / "eval" / "human_metrics.json"
DEFAULT_LOGS_DIR = ROOT / "eval" / "logs"
DEFAULT_LEADERBOARD_PATH = ROOT / "LEADERBOARD.md"
DEFAULT_CHART_PATH = ROOT / "docs" / "leaderboard_chart.svg"


def _collect_rows(
    human_metrics_path: Path = DEFAULT_HUMAN_METRICS,
    logs_dir: Path = DEFAULT_LOGS_DIR,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    if human_metrics_path.exists():
        hm = json.loads(human_metrics_path.read_text(encoding="utf-8"))
        rows.append(
            {
                "subject": "Human Blind Baseline",
                "regime": "manual_blind_review",
                "total": hm.get("total_packets", 0),
                "g1_acc": hm.get("gate1_accuracy", 0.0),
                "fcar": hm.get("gate1_fcar", 0.0),
                "frr": hm.get("gate1_frr", 0.0),
                "g2_acc": hm.get("gate2_accuracy", 0.0),
                "g3_acc": hm.get("gate3_pcaob_accuracy", 0.0),
                "g3_cond": hm.get("gate3_conditional_accuracy"),
                "g3_mf1": hm.get("gate3_conditional_macro_f1"),
                "g3_det": hm.get("gate3_detective_sensitivity_accuracy"),
                "under_esc": hm.get("under_escalation_rate"),
                "actionable_eval": (hm.get("gate3_counts") or {}).get("actionable_evaluated_total"),
            }
        )

    if logs_dir.exists():
        for mfile in sorted(logs_dir.glob("*_metrics.json")):
            data = json.loads(mfile.read_text(encoding="utf-8"))
            if (
                "smoke" in mfile.name.lower()
                or "dryrun" in mfile.name.lower()
                or str(data.get("model", "")) == "offline_smoke_plumbing_only"
            ):
                continue
            if int(data.get("missing_predictions", 0)) > 0:
                continue
            schema_ver = data.get("manifest_schema_version")
            if schema_ver and str(schema_ver) != "4.0":
                continue
            if int(data.get("total_packets", 0)) <= 0:
                continue
            rows.append(
                {
                    "subject": str(data.get("model", mfile.stem)),
                    "regime": str(data.get("regime", "unknown")),
                    "total": data.get("total_packets", 0),
                    "g1_acc": data.get("gate1_accuracy", 0.0),
                    "fcar": data.get("gate1_fcar", 0.0),
                    "frr": data.get("gate1_frr", 0.0),
                    "g2_acc": data.get("gate2_accuracy", 0.0),
                    "g3_acc": data.get("gate3_pcaob_accuracy", 0.0),
                    "g3_cond": data.get("gate3_conditional_accuracy"),
                    "g3_mf1": data.get("gate3_conditional_macro_f1"),
                    "g3_det": data.get("gate3_detective_sensitivity_accuracy"),
                    "under_esc": data.get("under_escalation_rate"),
                    "actionable_eval": (data.get("gate3_counts") or {}).get("actionable_evaluated_total"),
                }
            )

    rows.sort(
        key=lambda r: (
            round(float(r["fcar"]) + float(r["frr"]), 6),
            round(float(r["fcar"]), 6),
            -round(float(r["g3_acc"]), 6),
            -round(float(r["g1_acc"]), 6),
            r["subject"],
            r["regime"],
        )
    )
    return rows


def _short_model_label(subject: str, regime: str) -> str:
    short = subject.replace("@cf/meta/", "").replace("openai/", "").replace(":free", "")
    if len(short) > 22:
        short = short[:20] + ".."
    return f"{short} [{regime}]"


def _safe_md_cell(value: Any) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace("|", "\\|").strip()


def _build_chart_subtitle(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "Awaiting verified model or blind human baseline evaluation runs."
    tool_rows = [r for r in rows if r["regime"] == "duckdb_tool"]
    text_rows = [r for r in rows if r["regime"] == "text_only"]
    if tool_rows and text_rows:
        min_tool_fcar = min(float(r["fcar"]) for r in tool_rows) * 100.0
        max_text_fcar = max(float(r["fcar"]) for r in text_rows) * 100.0
        return (
            f"Verified metrics ({len(rows)} run(s)): DuckDB verification reaches FCAR = {min_tool_fcar:.1f}% "
            f"vs. up to {max_text_fcar:.1f}% in text-only review."
        )
    best_g1 = max(float(r["g1_acc"]) for r in rows) * 100.0
    lowest_fcar = min(float(r["fcar"]) for r in rows) * 100.0
    return f"Verified metrics across {len(rows)} run(s): best Gate 1 Acc = {best_g1:.1f}%, lowest FCAR = {lowest_fcar:.1f}%."


def build_leaderboard_svg(rows: list[dict[str, Any]]) -> str:
    """Render a deterministic multi-panel horizontal bar chart SVG of verified benchmark runs."""
    row_h = 54
    top_pad = 112
    bottom_pad = 48
    chart_rows = max(len(rows), 1)
    height = top_pad + chart_rows * row_h + bottom_pad
    width = 1200

    label_x = 268
    p1_x = 280
    p1_w = 370
    p2_x = 716
    p2_w = 420

    totals = {int(r["total"]) for r in rows if int(r.get("total", 0)) > 0}
    title_suffix = f"(n = {next(iter(totals))} Packets)" if len(totals) == 1 else "(Verified Benchmark Runs)"
    subtitle_escaped = html.escape(_build_chart_subtitle(rows))
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="IPE and ITGC Audit Benchmark Leaderboard Chart">',
        "  <defs>",
        "    <style>",
        "      .bg { fill: #0f172a; }",
        "      .card { fill: #1e293b; stroke: #334155; stroke-width: 1; }",
        "      .title { font: 700 20px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #f8fafc; }",
        "      .subtitle { font: 400 12.5px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #94a3b8; }",
        "      .panel-title { font: 700 13.5px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #e2e8f0; }",
        "      .legend { font: 600 11.5px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #cbd5e1; }",
        "      .ylabel { font: 600 11.5px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #e2e8f0; text-anchor: end; }",
        "      .tick { font: 500 10.5px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #94a3b8; text-anchor: middle; }",
        "      .val { font: 600 10.5px 'Segoe UI', system-ui, -apple-system, sans-serif; fill: #f1f5f9; }",
        "      .grid { stroke: #334155; stroke-width: 1; stroke-dasharray: 3 3; }",
        "      .rowsep { stroke: #334155; stroke-width: 0.6; opacity: 0.45; }",
        "    </style>",
        "  </defs>",
        f'  <rect class="bg" x="0" y="0" width="{width}" height="{height}" rx="12"/>',
        f'  <text class="title" x="28" y="34">IPE &amp; ITGC Audit Benchmark: Live Model Comparison {html.escape(title_suffix)}</text>',
        f'  <text class="subtitle" x="28" y="54">{subtitle_escaped}</text>',
        f'  <rect class="card" x="274" y="72" width="{p1_w + 26}" height="{height - 84}" rx="8"/>',
        f'  <rect class="card" x="710" y="72" width="{p2_w + 26}" height="{height - 84}" rx="8"/>',
        '  <text class="panel-title" x="288" y="92">Panel A: Gate 1 IPE Verifiability vs. Trap Danger (FCAR)</text>',
        '  <rect x="288" y="99" width="10" height="8" rx="2" fill="#6366f1"/>',
        '  <text class="legend" x="303" y="107">Gate 1 Acc (Higher Better)</text>',
        '  <rect x="470" y="99" width="10" height="8" rx="2" fill="#f43f5e"/>',
        '  <text class="legend" x="485" y="107">FCAR (Lower Better)</text>',
        '  <text class="panel-title" x="724" y="92">Panel B: Triage, PCAOB AS 2201 &amp; Under-Escalation</text>',
        '  <rect x="724" y="99" width="10" height="8" rx="2" fill="#14b8a6"/>',
        '  <text class="legend" x="739" y="107">Gate 2 Acc</text>',
        '  <rect x="822" y="99" width="10" height="8" rx="2" fill="#38bdf8"/>',
        '  <text class="legend" x="837" y="107">Gate 3 PCAOB</text>',
        '  <rect x="938" y="99" width="10" height="8" rx="2" fill="#f59e0b"/>',
        '  <text class="legend" x="953" y="107">Under-Escalation (Lower Better)</text>',
    ]

    grid_bottom = top_pad + chart_rows * row_h
    for pct in (0, 25, 50, 75, 100):
        gx1 = p1_x + (p1_w - 38) * (pct / 100.0)
        gx2 = p2_x + (p2_w - 38) * (pct / 100.0)
        parts.append(f'  <line class="grid" x1="{gx1:.1f}" y1="{top_pad}" x2="{gx1:.1f}" y2="{grid_bottom}"/>')
        parts.append(f'  <text class="tick" x="{gx1:.1f}" y="{grid_bottom + 18}">{pct}%</text>')
        parts.append(f'  <line class="grid" x1="{gx2:.1f}" y1="{top_pad}" x2="{gx2:.1f}" y2="{grid_bottom}"/>')
        parts.append(f'  <text class="tick" x="{gx2:.1f}" y="{grid_bottom + 18}">{pct}%</text>')

    if not rows:
        parts.append('  <text class="subtitle" x="590" y="150" text-anchor="middle">Awaiting verified evaluation runs</text>')
    else:
        p1_bar_max = p1_w - 38
        p2_bar_max = p2_w - 38
        for idx, r in enumerate(rows):
            ry = top_pad + idx * row_h
            if idx > 0:
                parts.append(f'  <line class="rowsep" x1="20" y1="{ry}" x2="{width - 24}" y2="{ry}"/>')
            lbl = html.escape(_short_model_label(str(r["subject"]), str(r["regime"])))
            parts.append(f'  <text class="ylabel" x="{label_x}" y="{ry + 31}">{lbl}</text>')

            g1 = max(0.0, min(1.0, float(r["g1_acc"])))
            fcar = max(0.0, min(1.0, float(r["fcar"])))
            g2 = max(0.0, min(1.0, float(r["g2_acc"])))
            g3 = max(0.0, min(1.0, float(r["g3_acc"])))
            ue_raw = r.get("under_esc")
            ue = 0.0 if ue_raw is None else max(0.0, min(1.0, float(ue_raw)))

            w_g1 = max(2.0, g1 * p1_bar_max)
            w_fc = max(2.0, fcar * p1_bar_max)
            parts.append(f'  <rect x="{p1_x}" y="{ry + 11}" width="{w_g1:.1f}" height="14" rx="3" fill="#6366f1"/>')
            parts.append(f'  <text class="val" x="{p1_x + w_g1 + 5:.1f}" y="{ry + 22}">{g1 * 100:.1f}%</text>')
            parts.append(f'  <rect x="{p1_x}" y="{ry + 29}" width="{w_fc:.1f}" height="14" rx="3" fill="#f43f5e"/>')
            parts.append(f'  <text class="val" x="{p1_x + w_fc + 5:.1f}" y="{ry + 40}">{fcar * 100:.1f}%</text>')

            w_g2 = max(2.0, g2 * p2_bar_max)
            w_g3 = max(2.0, g3 * p2_bar_max)
            w_ue = max(2.0, ue * p2_bar_max)
            parts.append(f'  <rect x="{p2_x}" y="{ry + 7}" width="{w_g2:.1f}" height="11" rx="3" fill="#14b8a6"/>')
            parts.append(f'  <text class="val" x="{p2_x + w_g2 + 5:.1f}" y="{ry + 16}">{g2 * 100:.1f}%</text>')
            parts.append(f'  <rect x="{p2_x}" y="{ry + 21}" width="{w_g3:.1f}" height="11" rx="3" fill="#38bdf8"/>')
            parts.append(f'  <text class="val" x="{p2_x + w_g3 + 5:.1f}" y="{ry + 30}">{g3 * 100:.1f}%</text>')
            parts.append(f'  <rect x="{p2_x}" y="{ry + 35}" width="{w_ue:.1f}" height="11" rx="3" fill="#f59e0b"/>')
            parts.append(f'  <text class="val" x="{p2_x + w_ue + 5:.1f}" y="{ry + 44}">{ue * 100:.1f}%</text>')

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def build_leaderboard_markdown(
    human_metrics_path: Path = DEFAULT_HUMAN_METRICS,
    logs_dir: Path = DEFAULT_LOGS_DIR,
) -> str:
    """Build LEADERBOARD.md from verified human and live LLM metric JSON files (excluding smoke tests)."""
    rows = _collect_rows(human_metrics_path, logs_dir)

    lines = [
        "# Evaluation Leaderboard (`ipe-itgc-audit-bench`)",
        "",
        "Live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) and optional blind human reviews (`eval/human_metrics.json`, once populated) appear below. Full CIs, McNemar tests, negative controls, and per-archetype tables live in `docs/RESULTS_ANALYSIS.md` (`python -m eval.analyze`).",
        "",
        "![IPE & ITGC Audit Benchmark Results](docs/leaderboard_chart.svg)",
        "",
        "| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | G3 All | G3 Cond (n=14) | G3 mF1 (n=14) | G3 Det | Under-Esc |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    if not rows:
        lines.append(
            "| *Awaiting verified runs* | `manual_blind_review` / `text_only` / `checklist_cot` / `sql_authoring` / `duckdb_tool` | — | — | — | — | — | — | — | — | — | — |"
        )
    else:
        for r in rows:
            subj = _safe_md_cell(r["subject"])
            reg = _safe_md_cell(r["regime"])
            g3_cond = f"{float(r['g3_cond']):.3f}" if r.get("g3_cond") is not None else "—"
            g3_mf1 = f"{float(r['g3_mf1']):.3f}" if r.get("g3_mf1") is not None else "—"
            g3_det = f"{float(r['g3_det']):.3f}" if r.get("g3_det") is not None else "—"
            ue_val = r.get("under_esc")
            ue_str = "N/A (0/0)" if ue_val is None or r.get("actionable_eval") == 0 else f"{float(ue_val):.3f}"
            lines.append(
                f"| {subj} | `{reg}` | {r['total']} | {r['g1_acc']:.3f} | "
                f"{r['fcar']:.3f} | {r['frr']:.3f} | {r['g2_acc']:.3f} | {r['g3_acc']:.3f} | "
                f"{g3_cond} | {g3_mf1} | {g3_det} | {ue_str} |"
            )

    notes: list[str] = []
    subjects = {str(r["subject"]) for r in rows}
    if "gemini-4-hydrogen" in subjects:
        notes.append(
            "- `gemini-4-hydrogen`: evaluated via zero-context blind session (`blind_case_id` / `SANITIZED` prompt) rather than automated `eval.run_bench` API HTTP transport (no `_raw.jsonl` transcript)."
        )
    if notes:
        lines.extend(["", "### Provenance Notes", ""])
        lines.extend(notes)

    lines.extend(
        [
            "",
            "## Reproduce & Update Leaderboard",
            "",
            "```bash",
            "python -m eval.human_review_cli",
            "python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini",
            "python -m eval.score --predictions eval/logs/<run_id>.jsonl --output eval/logs/<run_id>_metrics.json",
            "python -m eval.leaderboard",
            "python -m eval.analyze",
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate LEADERBOARD.md and chart SVG from verified evaluation metrics.")
    parser.add_argument("--human-metrics", type=Path, default=DEFAULT_HUMAN_METRICS)
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_LEADERBOARD_PATH)
    parser.add_argument("--chart-output", type=Path, default=DEFAULT_CHART_PATH)
    args = parser.parse_args(argv)

    md = build_leaderboard_markdown(args.human_metrics, args.logs_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(md)
    print(f"Wrote {args.output}")

    rows = _collect_rows(args.human_metrics, args.logs_dir)
    svg = build_leaderboard_svg(rows)
    args.chart_output.parent.mkdir(parents=True, exist_ok=True)
    with args.chart_output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg)
    print(f"Wrote {args.chart_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
