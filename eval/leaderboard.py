"""Deterministic Markdown leaderboard builder from verified evaluation metric JSONs."""

from __future__ import annotations

import argparse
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


def build_leaderboard_markdown(
    human_metrics_path: Path = DEFAULT_HUMAN_METRICS,
    logs_dir: Path = DEFAULT_LOGS_DIR,
) -> str:
    """Build LEADERBOARD.md from verified human and live LLM metric JSON files (excluding smoke tests)."""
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
                "under_esc": hm.get("under_escalation_rate", 0.0),
            }
        )

    if logs_dir.exists():
        for mfile in sorted(logs_dir.glob("*_metrics.json")):
            data = json.loads(mfile.read_text(encoding="utf-8"))
            if "smoke" in mfile.name.lower() or "dryrun" in mfile.name.lower():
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
                    "under_esc": data.get("under_escalation_rate", 0.0),
                }
            )

    lines = [
        "# Evaluation Leaderboard (`ipe-itgc-audit-bench`)",
        "",
        "Only verified blind human reviews (`eval/human_metrics.json`) and live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) appear below.",
        "",
        "| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | Gate 3 PCAOB Acc | Under-Escalation Rate |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    if not rows:
        lines.append(
            "| *Awaiting verified runs* | `manual_blind_review` / `text_only` / `checklist_cot` / `duckdb_tool` | — | — | — | — | — | — | — |"
        )
    else:
        for r in rows:
            lines.append(
                f"| {r['subject']} | `{r['regime']}` | {r['total']} | {r['g1_acc']:.3f} | "
                f"{r['fcar']:.3f} | {r['frr']:.3f} | {r['g2_acc']:.3f} | {r['g3_acc']:.3f} | {r['under_esc']:.3f} |"
            )

    lines.extend(
        [
            "",
            "## Reproduce & Update Leaderboard",
            "",
            "```bash",
            "python -m eval.human_review_cli",
            "python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini",
            "python -m eval.score --predictions eval/logs/<run_id>_predictions.jsonl --output eval/logs/<run_id>_metrics.json",
            "python -m eval.leaderboard",
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate LEADERBOARD.md from verified evaluation metrics.")
    parser.add_argument("--human-metrics", type=Path, default=DEFAULT_HUMAN_METRICS)
    parser.add_argument("--logs-dir", type=Path, default=DEFAULT_LOGS_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_LEADERBOARD_PATH)
    args = parser.parse_args(argv)

    md = build_leaderboard_markdown(args.human_metrics, args.logs_dir)
    args.output.write_text(md, encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
