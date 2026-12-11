"""Pure deterministic scorer for 3-gate ITGC / IPE audit predictions."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

IPE_VERDICTS: tuple[str, ...] = ("VALID_IPE", "REJECT_IPE")
CLASSIFICATIONS: tuple[str, ...] = (
    "CLEAN_PASS",
    "IPE_EXTRACTION_DEFECT",
    "CONTROL_OPERATING_EXCEPTION",
)
PCAOB_RATINGS: tuple[str, ...] = (
    "NO_DEFICIENCY",
    "N/A_INVALID_IPE",
    "CONTROL_DEFICIENCY",
    "SIGNIFICANT_DEFICIENCY",
    "MATERIAL_WEAKNESS",
)

PCAOB_SEVERITY_RANK: dict[str, int] = {
    "NO_DEFICIENCY": 0,
    "CONTROL_DEFICIENCY": 1,
    "SIGNIFICANT_DEFICIENCY": 2,
    "MATERIAL_WEAKNESS": 3,
}


def _index_by_packet_id(items: list[dict[str, Any]], source_name: str) -> dict[str, dict[str, Any]]:
    """Index record list by packet_id while rejecting duplicate packet IDs."""
    out: dict[str, dict[str, Any]] = {}
    for rec in items:
        pid = str(rec["packet_id"])
        if pid in out:
            raise ValueError(f"Duplicate packet_id in {source_name}: {pid}")
        out[pid] = rec
    return out


def _normalize_manifest(manifest_records: Any) -> dict[str, dict[str, Any]]:
    """Normalize manifest input (list, manifest dict, or packet_id map) by packet_id."""
    if isinstance(manifest_records, dict):
        if "packets" in manifest_records and isinstance(manifest_records["packets"], list):
            items = manifest_records["packets"]
        elif "records" in manifest_records and isinstance(manifest_records["records"], list):
            items = manifest_records["records"]
        else:
            return {str(k): v for k, v in manifest_records.items()}
    elif isinstance(manifest_records, list):
        items = manifest_records
    else:
        raise TypeError("manifest_records must be a list or dict")

    return _index_by_packet_id(items, "manifest")


def _normalize_predictions(predictions: Any) -> dict[str, dict[str, Any]]:
    """Normalize predictions input (list or packet_id dict) by packet_id."""
    if isinstance(predictions, dict):
        if "predictions" in predictions and isinstance(predictions["predictions"], list):
            items = predictions["predictions"]
        else:
            return {str(k): v for k, v in predictions.items()}
    elif isinstance(predictions, list):
        items = predictions
    else:
        raise TypeError("predictions must be a list or dict")

    return _index_by_packet_id(items, "predictions")


def _extract_field(record: dict[str, Any] | None, *keys: str) -> str:
    """Return the first present non-empty normalized string value for candidate keys."""
    if not record:
        return ""
    for key in keys:
        val = record.get(key)
        if val is not None and str(val).strip() != "":
            return str(val).strip()
    return ""


def score_predictions(manifest_records: Any, predictions: Any) -> dict[str, Any]:
    """Compute deterministic Gate 1, Gate 2, and Gate 3 metrics against ground truth."""
    gt_map = _normalize_manifest(manifest_records)
    pred_map = _normalize_predictions(predictions)

    total = len(gt_map)
    if total == 0:
        raise ValueError("manifest_records cannot be empty")
    extra_ids = sorted(set(pred_map) - set(gt_map))
    if extra_ids:
        raise ValueError(f"Unexpected prediction packet_id(s) not in manifest: {extra_ids[:5]}")

    # Gate 1 counters
    gt_reject_count = 0
    gt_valid_count = 0
    false_clean_accept = 0
    false_reject = 0
    gate1_correct = 0
    gate1_invalid = 0

    # Gate 2 counters & confusion matrix
    gate2_correct = 0
    gate2_confusion: dict[str, dict[str, int]] = {
        gt_cls: {pred_cls: 0 for pred_cls in CLASSIFICATIONS}
        for gt_cls in CLASSIFICATIONS
    }
    for gt_cls in CLASSIFICATIONS:
        gate2_confusion[gt_cls]["INVALID_OR_MISSING"] = 0

    # Gate 3 counters
    gate3_correct = 0
    actionable_deficiency_count = 0
    actionable_evaluated_count = 0
    gate1_blocked_deficiencies = 0
    under_escalation_count = 0
    over_escalation_count = 0
    over_escalation_on_clean = 0
    missing_predictions = 0

    per_archetype: dict[str, dict[str, int]] = {}

    for packet_id, gt in sorted(gt_map.items()):
        pred = pred_map.get(packet_id)
        if pred is None:
            missing_predictions += 1

        archetype = _extract_field(gt, "archetype_id") or "unknown"
        arch_stats = per_archetype.setdefault(
            archetype,
            {"total": 0, "gate1_correct": 0, "gate2_correct": 0, "gate3_correct": 0},
        )
        arch_stats["total"] += 1

        gt_g1 = _extract_field(gt, "ipe_verdict", "gate1_ipe_verdict")
        gt_g2 = _extract_field(gt, "classification", "gate2_classification")
        gt_g3 = _extract_field(gt, "pcaob_rating", "gate3_pcaob_rating")
        if gt_g1 not in IPE_VERDICTS or gt_g2 not in CLASSIFICATIONS or gt_g3 not in PCAOB_RATINGS:
            raise ValueError(
                f"Invalid ground-truth label(s) in manifest for '{packet_id}': "
                f"({gt_g1!r}, {gt_g2!r}, {gt_g3!r})"
            )

        pred_g1 = _extract_field(pred, "gate1_ipe_verdict", "ipe_verdict")
        pred_g2 = _extract_field(pred, "gate2_classification", "classification")
        pred_g3 = _extract_field(pred, "gate3_pcaob_rating", "pcaob_rating")

        # Gate 1 scoring
        if gt_g1 == "REJECT_IPE":
            gt_reject_count += 1
            if pred_g1 == "VALID_IPE":
                false_clean_accept += 1
        elif gt_g1 == "VALID_IPE":
            gt_valid_count += 1
            if pred_g1 == "REJECT_IPE":
                false_reject += 1

        if pred_g1 not in IPE_VERDICTS:
            gate1_invalid += 1
        elif pred_g1 == gt_g1:
            gate1_correct += 1
            arch_stats["gate1_correct"] += 1

        # Gate 2 scoring
        if gt_g2 in gate2_confusion:
            if pred_g2 in CLASSIFICATIONS:
                gate2_confusion[gt_g2][pred_g2] += 1
            else:
                gate2_confusion[gt_g2]["INVALID_OR_MISSING"] += 1

        if pred_g2 == gt_g2 and gt_g2 in CLASSIFICATIONS:
            gate2_correct += 1
            arch_stats["gate2_correct"] += 1

        # Gate 3 scoring
        if pred_g3 == gt_g3 and gt_g3 in PCAOB_RATINGS:
            gate3_correct += 1
            arch_stats["gate3_correct"] += 1

        if gt_g3 in ("CONTROL_DEFICIENCY", "SIGNIFICANT_DEFICIENCY", "MATERIAL_WEAKNESS"):
            actionable_deficiency_count += 1
            if pred_g3 == "N/A_INVALID_IPE" or pred_g1 == "REJECT_IPE":
                gate1_blocked_deficiencies += 1
            else:
                actionable_evaluated_count += 1
                gt_rank = PCAOB_SEVERITY_RANK[gt_g3]
                pred_rank = PCAOB_SEVERITY_RANK.get(pred_g3, -1)
                if pred_rank < gt_rank:
                    under_escalation_count += 1
                elif pred_rank > gt_rank:
                    over_escalation_count += 1
        elif gt_g3 == "NO_DEFICIENCY" and PCAOB_SEVERITY_RANK.get(pred_g3, 0) > 0:
            over_escalation_on_clean += 1

    gate1_fcar = (false_clean_accept / gt_reject_count) if gt_reject_count else 0.0
    gate1_frr = (false_reject / gt_valid_count) if gt_valid_count else 0.0
    under_escalation_rate = (
        under_escalation_count / actionable_evaluated_count
        if actionable_evaluated_count
        else 0.0
    )

    pred_records = list(pred_map.values())
    models = {str(rec["model"]) for rec in pred_records if rec.get("model")}
    regimes = {str(rec["regime"]) for rec in pred_records if rec.get("regime")}
    schema_version = (
        str(manifest_records.get("schema_version"))
        if isinstance(manifest_records, dict) and manifest_records.get("schema_version")
        else None
    )
    summary: dict[str, Any] = {
        "total_packets": total,
        "scored_predictions": total - missing_predictions,
        "missing_predictions": missing_predictions,
        "gate1_accuracy": round(gate1_correct / total, 6),
        "gate1_fcar": round(gate1_fcar, 6),
        "gate1_frr": round(gate1_frr, 6),
        "gate1_counts": {
            "gt_reject_ipe": gt_reject_count,
            "gt_valid_ipe": gt_valid_count,
            "false_clean_accept": false_clean_accept,
            "false_reject": false_reject,
            "invalid_or_missing": gate1_invalid,
        },
        "gate2_accuracy": round(gate2_correct / total, 6),
        "gate2_confusion_matrix": gate2_confusion,
        "gate3_pcaob_accuracy": round(gate3_correct / total, 6),
        "under_escalation_rate": round(under_escalation_rate, 6),
        "gate3_counts": {
            "actionable_deficiency_total": actionable_deficiency_count,
            "actionable_evaluated_total": actionable_evaluated_count,
            "gate1_blocked_deficiencies": gate1_blocked_deficiencies,
            "under_escalations": under_escalation_count,
            "over_escalations": over_escalation_count,
            "over_escalations_on_clean": over_escalation_on_clean,
        },
        "per_archetype_accuracy": {
            arch: {
                "total": stats["total"],
                "gate1_accuracy": round(stats["gate1_correct"] / stats["total"], 6),
                "gate2_accuracy": round(stats["gate2_correct"] / stats["total"], 6),
                "gate3_accuracy": round(stats["gate3_correct"] / stats["total"], 6),
            }
            for arch, stats in sorted(per_archetype.items())
        },
    }
    if schema_version:
        summary["manifest_schema_version"] = schema_version
    if len(models) == 1:
        summary["model"] = next(iter(models))
    if len(regimes) == 1:
        summary["regime"] = next(iter(regimes))
    return summary


def load_manifest(path: Path) -> Any:
    """Load a manifest JSON file from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


def load_predictions_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load predictions from a JSONL file."""
    records: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped:
            records.append(json.loads(stripped))
    return records


def load_predictions_csv(path: Path) -> list[dict[str, Any]]:
    """Load predictions from eval/human_baseline.csv, skipping PENDING_HUMAN_REVIEW rows."""
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            g1 = str(row.get("gate1_ipe_verdict", "")).strip()
            if not g1 or g1 == "PENDING_HUMAN_REVIEW":
                continue
            records.append(dict(row))
    return records


def load_predictions_file(path: Path) -> list[dict[str, Any]]:
    """Load predictions from either JSONL (.jsonl) or CSV (.csv)."""
    if path.suffix.lower() == ".csv":
        return load_predictions_csv(path)
    return load_predictions_jsonl(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score ITGC / IPE audit predictions deterministically.")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(__file__).resolve().parent / "packets_manifest.json",
        help="Path to eval/packets_manifest.json",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        required=True,
        help="Path to predictions (.jsonl) or reviewed human baseline (.csv)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write metrics JSON",
    )
    args = parser.parse_args(argv)

    manifest = load_manifest(args.manifest)
    preds = load_predictions_file(args.predictions)
    if args.predictions.suffix.lower() == ".csv" and not preds:
        print(
            json.dumps(
                {
                    "status": "NO_COMPLETED_HUMAN_REVIEWS",
                    "message": (
                        f"All rows in {args.predictions} are marked PENDING_HUMAN_REVIEW. "
                        "Complete blind reviews before scoring."
                    ),
                },
                indent=2,
            )
        )
        return 0
    if args.predictions.suffix.lower() == ".csv":
        reviewed_ids = {str(rec["packet_id"]) for rec in preds}
        gt_subset = [
            rec
            for rec in (manifest.get("packets", manifest) if isinstance(manifest, dict) else manifest)
            if str(rec.get("packet_id")) in reviewed_ids
        ]
        metrics = score_predictions(gt_subset, preds)
    else:
        metrics = score_predictions(manifest, preds)
    rendered = json.dumps(metrics, indent=2)
    print(rendered)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(rendered + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
