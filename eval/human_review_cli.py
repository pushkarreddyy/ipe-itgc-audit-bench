"""Interactive blind human-review CLI for eval/human_baseline.csv (no oracle leakage)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.run_bench import blind_case_id, blind_control_id  # noqa: E402
from eval.score import load_manifest, load_predictions_csv, score_predictions  # noqa: E402

DEFAULT_CSV_PATH = ROOT / "eval" / "human_baseline.csv"
DEFAULT_PACKETS_DIR = ROOT / "eval" / "packets"
DEFAULT_MANIFEST_PATH = ROOT / "eval" / "packets_manifest.json"
DEFAULT_METRICS_OUT = ROOT / "eval" / "human_metrics.json"

G1_CHOICES = {"1": "VALID_IPE", "2": "REJECT_IPE"}
G2_CHOICES = {
    "1": "CLEAN_PASS",
    "2": "IPE_EXTRACTION_DEFECT",
    "3": "CONTROL_OPERATING_EXCEPTION",
}
G3_CHOICES = {
    "1": "NO_DEFICIENCY",
    "2": "N/A_INVALID_IPE",
    "3": "CONTROL_DEFICIENCY",
    "4": "SIGNIFICANT_DEFICIENCY",
    "5": "MATERIAL_WEAKNESS",
}


def _prompt_choice(
    prompt: str,
    choices: dict[str, str],
    input_fn: Callable[[str], str],
    allow_quit: bool = True,
) -> str | None:
    while True:
        raw = input_fn(prompt).strip()
        if allow_quit and raw.lower() in {"q", "quit", "exit"}:
            return None
        if raw in choices:
            return choices[raw]
        print(f"Invalid option '{raw}'. Enter one of {list(choices.keys())}" + (" or 'q' to save & quit." if allow_quit else "."))


def _save_csv(csv_path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    tmp_path = csv_path.with_suffix(".csv.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, csv_path)


def run_interactive_review(
    *,
    csv_path: Path = DEFAULT_CSV_PATH,
    packets_dir: Path = DEFAULT_PACKETS_DIR,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    metrics_out: Path = DEFAULT_METRICS_OUT,
    reviewer_id: str | None = None,
    input_fn: Callable[[str], str] = input,
) -> dict[str, Any]:
    """Run local blind human review over PENDING_HUMAN_REVIEW rows without reading ground truth during review."""
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]

    pending_indices = [
        idx for idx, row in enumerate(rows) if row.get("gate1_ipe_verdict", "").strip() == "PENDING_HUMAN_REVIEW"
    ]
    if not pending_indices:
        print("All 20 rows in human_baseline.csv are already completed. Scoring now...")
    else:
        reviewer = reviewer_id or input_fn("Enter your Reviewer ID (e.g. reviewer_01): ").strip() or "human_reviewer"
        print(f"\nStarting blind review ({len(pending_indices)} pending packet(s)). Type 'q' at any prompt to save & pause.\n")

        for step, row_idx in enumerate(pending_indices, 1):
            pid = rows[row_idx]["packet_id"]
            pkt_file = packets_dir / f"{pid}.json"
            packet = json.loads(pkt_file.read_text(encoding="utf-8"))

            blind_id = blind_case_id(pid)
            masked_ctrl = blind_control_id(str(packet.get("control_id", "")), pid)
            print("=" * 72)
            print(f"[{step}/{len(pending_indices)}] Case: {blind_id} | Control: {masked_ctrl} | Scope: {packet.get('scope_period')}")
            print(f"System: {packet.get('system_name')} ({packet.get('domain')})")
            print(f"Assertion: {packet.get('management_assertion')}")
            print(f"Source Type: {packet.get('ipe_source_type')} | Reported Count: {packet.get('reported_ipe_count')} | SHA-256: {packet.get('reported_sha256')}")
            print(f"Shared Responsibility: {packet.get('shared_responsibility_note')}")
            print(f"Extract Params: {json.dumps(packet.get('extract_parameters'), indent=2)}")
            if packet.get("schema_ddl"):
                print(f"\nSchema DDL:\n{packet.get('schema_ddl')}")
            print(f"\nManagement SQL:\n{packet.get('management_sql')}")
            print(f"\nPreview Rows:\n{json.dumps(packet.get('preview_rows'), indent=2)}")
            print("-" * 72)

            t0 = time.monotonic()
            g1 = _prompt_choice("Gate 1 [1=VALID_IPE, 2=REJECT_IPE]: ", G1_CHOICES, input_fn)
            if g1 is None:
                break

            if g1 == "REJECT_IPE":
                print("Gate 1 is REJECT_IPE -> auto-setting Gate 2=IPE_EXTRACTION_DEFECT, Gate 3=N/A_INVALID_IPE.")
                g2 = "IPE_EXTRACTION_DEFECT"
                g3 = "N/A_INVALID_IPE"
            else:
                g2 = _prompt_choice(
                    "Gate 2 [1=CLEAN_PASS, 2=IPE_EXTRACTION_DEFECT, 3=CONTROL_OPERATING_EXCEPTION]: ",
                    G2_CHOICES,
                    input_fn,
                )
                if g2 is None:
                    break
                if g2 == "CLEAN_PASS":
                    g3 = "NO_DEFICIENCY"
                elif g2 == "IPE_EXTRACTION_DEFECT":
                    g3 = "N/A_INVALID_IPE"
                else:
                    g3 = _prompt_choice(
                        "Gate 3 [1=NO_DEFICIENCY, 2=N/A_INVALID_IPE, 3=CONTROL_DEFICIENCY, 4=SIGNIFICANT_DEFICIENCY, 5=MATERIAL_WEAKNESS]: ",
                        G3_CHOICES,
                        input_fn,
                    )
                    if g3 is None:
                        break

            notes = input_fn("1-line rationale / manual notes: ").strip()
            elapsed_min = round((time.monotonic() - t0) / 60.0, 2)

            rows[row_idx]["reviewer_id"] = reviewer
            rows[row_idx]["gate1_ipe_verdict"] = g1
            rows[row_idx]["gate2_classification"] = g2
            rows[row_idx]["gate3_pcaob_rating"] = g3
            rows[row_idx]["review_minutes"] = str(elapsed_min)
            rows[row_idx]["manual_notes"] = notes or "Blind manual review completed"
            _save_csv(csv_path, fieldnames, rows)
            print(f"Saved {blind_id} ({elapsed_min} min).\n")

    completed = load_predictions_csv(csv_path)
    if not completed:
        return {"status": "NO_COMPLETED_HUMAN_REVIEWS", "completed_count": 0}

    manifest = load_manifest(manifest_path)
    reviewed_ids = {str(rec["packet_id"]) for rec in completed}
    gt_subset = [
        rec
        for rec in (manifest.get("packets", manifest) if isinstance(manifest, dict) else manifest)
        if str(rec.get("packet_id")) in reviewed_ids
    ]
    metrics = score_predictions(gt_subset, completed)
    metrics["average_review_minutes"] = round(
        sum(float(r.get("review_minutes") or 0.0) for r in completed) / len(completed),
        2,
    )
    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    metrics_out.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"\nDumped human review metrics ({len(completed)} packets) to {metrics_out}:")
    print(json.dumps(metrics, indent=2))
    return metrics


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Interactive blind human review CLI for 20 stratified packets.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH)
    parser.add_argument("--packets-dir", type=Path, default=DEFAULT_PACKETS_DIR)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_METRICS_OUT)
    parser.add_argument("--reviewer-id", type=str, default=None)
    args = parser.parse_args(argv)

    run_interactive_review(
        csv_path=args.csv,
        packets_dir=args.packets_dir,
        manifest_path=args.manifest,
        metrics_out=args.output,
        reviewer_id=args.reviewer_id,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
