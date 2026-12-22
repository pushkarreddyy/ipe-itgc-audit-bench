"""Interactive blind human-review CLI for eval/human_baseline.csv (no oracle leakage)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.run_bench import (  # noqa: E402
    CA_CHECKLIST_BLOCK,
    blind_case_id,
    blind_control_id,
    execute_sandboxed_readonly_sql,
)
from eval.score import (  # noqa: E402
    compute_inter_rater_agreement,
    load_manifest,
    load_predictions_csv,
    score_predictions,
)

DEFAULT_CSV_PATH = ROOT / "eval" / "human_baseline.csv"
DEFAULT_PACKETS_DIR = ROOT / "eval" / "packets"
DEFAULT_MANIFEST_PATH = ROOT / "eval" / "packets_manifest.json"
DEFAULT_METRICS_OUT = ROOT / "eval" / "human_metrics.json"
DEFAULT_AGREEMENT_OUT = ROOT / "eval" / "human_agreement.json"
DEFAULT_DUCKDB_PATH = ROOT / "db" / "itgc_audit.duckdb"
REVIEW_MODES: tuple[str, ...] = ("blind_text", "blind_checklist", "sql_assisted", "two_stage")
CSV_FIELDNAMES: tuple[str, ...] = (
    "packet_id",
    "reviewer_id",
    "gate1_ipe_verdict",
    "gate2_classification",
    "gate3_pcaob_rating",
    "review_minutes",
    "manual_notes",
)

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
    allow_back: bool = False,
) -> str | None:
    while True:
        raw = input_fn(prompt).strip()
        if allow_quit and raw.lower() in {"q", "quit", "exit"}:
            return None
        if allow_back and raw.lower() in {"b", "back"}:
            return "__BACK__"
        if raw in choices:
            return choices[raw]
        hint = " or 'b' to go back" if allow_back else ""
        quit_hint = " or 'q' to save & quit" if allow_quit else ""
        print(f"Invalid option '{raw}'. Enter one of {list(choices.keys())}{hint}{quit_hint}.")


def _save_csv(csv_path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = csv_path.with_suffix(".csv.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, csv_path)


def _bootstrap_rater_csv(csv_path: Path, template_csv: Path = DEFAULT_CSV_PATH) -> None:
    """Create a fresh pending 20-packet CSV for an additional human rater from template packet_ids."""
    if csv_path.exists():
        return
    if not template_csv.exists():
        raise FileNotFoundError(f"Missing template CSV for initialization: {template_csv}")
    with template_csv.open("r", encoding="utf-8", newline="") as handle:
        template_rows = list(csv.DictReader(handle))
    blank_rows = [
        {
            "packet_id": str(row["packet_id"]),
            "reviewer_id": "PENDING_HUMAN_REVIEW",
            "gate1_ipe_verdict": "PENDING_HUMAN_REVIEW",
            "gate2_classification": "PENDING_HUMAN_REVIEW",
            "gate3_pcaob_rating": "PENDING_HUMAN_REVIEW",
            "review_minutes": "",
            "manual_notes": f"Blind review pending: inspect eval/packets/{row['packet_id']}.json before viewing model outputs",
        }
        for row in template_rows
    ]
    _save_csv(csv_path, list(CSV_FIELDNAMES), blank_rows)


def _print_packet_summary(
    packet: dict[str, Any],
    *,
    step: int | None = None,
    total: int | None = None,
) -> None:
    """Display blinded audit packet metadata, SQL, and preview rows without leaking ground truth."""
    pid = str(packet["packet_id"])
    blind_id = blind_case_id(pid)
    masked_ctrl = blind_control_id(str(packet.get("control_id", "")), pid)
    params = packet.get("extract_parameters") or {}
    prefix = f"[{step}/{total}] " if step is not None and total is not None else ""
    print("=" * 72)
    print(f"{prefix}Case: {blind_id} | Control: {masked_ctrl} | Scope: {packet.get('scope_period')}")
    print(f"System: {packet.get('system_name')} ({packet.get('domain')}) | ICFR Materiality: {params.get('icfr_materiality')}")
    print(f"Assertion: {packet.get('management_assertion')}")
    print(f"Source Type: {packet.get('ipe_source_type')} | Reported Count: {packet.get('reported_ipe_count')} | SHA-256: {packet.get('reported_sha256')}")
    print(f"Shared Responsibility: {packet.get('shared_responsibility_note')}")
    print(f"Extract Params: {json.dumps(params, indent=2)}")
    if packet.get("schema_ddl"):
        print(f"\nSchema DDL:\n{packet.get('schema_ddl')}")
    print(f"\nManagement SQL:\n{packet.get('management_sql')}")
    print(f"\nPreview Rows:\n{json.dumps(packet.get('preview_rows'), indent=2)}")
    print("-" * 72)


def _run_human_sql_loop(
    duckdb_path: Path,
    input_fn: Callable[[str], str],
    packet: dict[str, Any] | None = None,
) -> tuple[int, bool]:
    """Allow read-only DuckDB queries during sql_assisted human review; returns (sql_steps, aborted)."""
    print(
        "\n[SQL-Assisted Mode] Commands: SELECT/WITH query | 'multi' (multi-line SQL until ';' or 'go') | "
        "'mgmt' | 'tables' | 'ddl' | 'packet' | 'done' | 'q' (quit)."
    )
    steps = 0
    while True:
        raw = input_fn("sql> ").strip()
        if not raw:
            continue
        low = raw.lower()
        if low in {"q", "quit", "exit"}:
            return steps, True
        if low in {"done", "next", "verdict"}:
            return steps, False
        if low in {"help", "?"}:
            print(
                "Commands: single-line SELECT/WITH SQL, 'multi' (or end line with '\\') for multi-line SQL "
                "(end with ';' or 'go'), 'mgmt', 'tables', 'ddl', 'packet', 'done', or 'q'."
            )
            continue
        if low == "tables":
            res = execute_sandboxed_readonly_sql(
                "SELECT 'hr_terminations' AS tbl, COUNT(*) AS rows FROM hr_terminations "
                "UNION ALL SELECT 'iam_accounts', COUNT(*) FROM iam_accounts "
                "UNION ALL SELECT 'uar_campaigns', COUNT(*) FROM uar_campaigns "
                "UNION ALL SELECT 'sso_auth_logs', COUNT(*) FROM sso_auth_logs "
                "UNION ALL SELECT 'git_commits', COUNT(*) FROM git_commits "
                "UNION ALL SELECT 'pr_approvals', COUNT(*) FROM pr_approvals "
                "UNION ALL SELECT 'prod_deployments', COUNT(*) FROM prod_deployments "
                "UNION ALL SELECT 'backup_jobs', COUNT(*) FROM backup_jobs",
                duckdb_path,
            )
            print(json.dumps(res, indent=2))
            continue
        if low == "ddl":
            print((packet or {}).get("schema_ddl") or "No schema DDL in packet.")
            continue
        if low == "packet":
            if packet:
                _print_packet_summary(packet)
            continue
        if low == "mgmt":
            query = str((packet or {}).get("management_sql", "")).strip()
            if not query:
                print("No management_sql found in packet.")
                continue
        elif low == "multi" or raw.endswith("\\"):
            buf = [raw[:-1].rstrip()] if raw.endswith("\\") else []
            print("Enter SQL lines; finish with ';' at end of line, 'go', or 'cancel':")
            cancelled = False
            while True:
                cont = input_fn("... ").rstrip()
                clow = cont.strip().lower()
                if clow in {"q", "quit", "exit"}:
                    return steps, True
                if clow == "cancel":
                    cancelled = True
                    break
                if clow == "go":
                    break
                buf.append(cont)
                if cont.strip().endswith(";"):
                    break
            if cancelled:
                continue
            query = "\n".join(line for line in buf if line).strip()
            if not query:
                continue
        else:
            query = raw[4:].strip() if low.startswith("sql ") else raw
        steps += 1
        result = execute_sandboxed_readonly_sql(query, duckdb_path)
        print(json.dumps(result, indent=2))


def _prompt_gates(
    auto_cascade: bool,
    input_fn: Callable[[str], str],
    prefix: str = "",
) -> tuple[str, str, str, str] | None:
    """Prompt reviewer for Gate 1, Gate 2, Gate 3 decisions and rationale ('b' steps back); returns None on quit."""
    while True:
        g1 = _prompt_choice(f"{prefix}Gate 1 [1=VALID_IPE, 2=REJECT_IPE]: ", G1_CHOICES, input_fn)
        if g1 is None:
            return None

        if auto_cascade and g1 == "REJECT_IPE":
            print("Gate 1 is REJECT_IPE -> auto-setting Gate 2=IPE_EXTRACTION_DEFECT, Gate 3=N/A_INVALID_IPE.")
            g2 = "IPE_EXTRACTION_DEFECT"
            g3 = "N/A_INVALID_IPE"
        else:
            g2 = _prompt_choice(
                f"{prefix}Gate 2 [1=CLEAN_PASS, 2=IPE_EXTRACTION_DEFECT, 3=CONTROL_OPERATING_EXCEPTION, b=back]: ",
                G2_CHOICES,
                input_fn,
                allow_back=True,
            )
            if g2 is None:
                return None
            if g2 == "__BACK__":
                continue
            if auto_cascade and g2 == "CLEAN_PASS":
                g3 = "NO_DEFICIENCY"
            elif auto_cascade and g2 == "IPE_EXTRACTION_DEFECT":
                g3 = "N/A_INVALID_IPE"
            else:
                g3 = _prompt_choice(
                    f"{prefix}Gate 3 [1=NO_DEFICIENCY, 2=N/A_INVALID_IPE, 3=CONTROL_DEFICIENCY, "
                    "4=SIGNIFICANT_DEFICIENCY, 5=MATERIAL_WEAKNESS, b=back]: ",
                    G3_CHOICES,
                    input_fn,
                    allow_back=True,
                )
                if g3 is None:
                    return None
                if g3 == "__BACK__":
                    continue

        notes_raw = input_fn(f"{prefix}1-line rationale / manual notes (or 'b' to redo gates, 'q' to quit): ").strip()
        if notes_raw.lower() in {"q", "quit", "exit"}:
            return None
        if notes_raw.lower() in {"b", "back"}:
            continue
        return g1, g2, g3, notes_raw


def _score_csv_subset(
    csv_path: Path,
    manifest_path: Path,
    mode_label: str,
) -> dict[str, Any]:
    """Score completed rows from a human review CSV against matching manifest subset."""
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
    metrics["review_mode"] = mode_label
    metrics["average_review_minutes"] = round(
        sum(float(r.get("review_minutes") or 0.0) for r in completed) / len(completed),
        2,
    )
    return metrics


def run_interactive_review(
    *,
    csv_path: Path = DEFAULT_CSV_PATH,
    packets_dir: Path = DEFAULT_PACKETS_DIR,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    metrics_out: Path = DEFAULT_METRICS_OUT,
    duckdb_path: Path = DEFAULT_DUCKDB_PATH,
    stage2_csv_path: Path | None = None,
    reviewer_id: str | None = None,
    mode: str = "blind_checklist",
    shuffle: bool = True,
    seed: int = 42,
    auto_cascade: bool = True,
    input_fn: Callable[[str], str] = input,
) -> dict[str, Any]:
    """Run local blind human review over PENDING_HUMAN_REVIEW rows without reading ground truth during review.

    In 'two_stage' mode, Stage 1 ('blind_checklist') is locked and persisted before Stage 2 ('sql_assisted')
    unlocks read-only DuckDB access on the same shuffled packet.
    """
    if mode not in REVIEW_MODES:
        raise ValueError(f"Unsupported human review mode '{mode}'. Choose from {REVIEW_MODES}.")
    if not csv_path.exists():
        _bootstrap_rater_csv(csv_path)

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or CSV_FIELDNAMES)
        rows = [dict(r) for r in reader]

    stage2_rows: list[dict[str, str]] | None = None
    stage2_fields: list[str] = list(fieldnames)
    resolved_stage2_csv: Path | None = None
    if mode == "two_stage":
        resolved_stage2_csv = stage2_csv_path or csv_path.with_name(f"{csv_path.stem}_sql_stage2.csv")
        if not resolved_stage2_csv.exists():
            _bootstrap_rater_csv(resolved_stage2_csv, template_csv=csv_path)
        with resolved_stage2_csv.open("r", encoding="utf-8", newline="") as handle2:
            r2 = csv.DictReader(handle2)
            stage2_fields = list(r2.fieldnames or fieldnames)
            stage2_rows = [dict(r) for r in r2]

    if mode == "two_stage":
        assert stage2_rows is not None
        pending_indices = [
            idx
            for idx, (r1, r2) in enumerate(zip(rows, stage2_rows, strict=True))
            if r1.get("gate1_ipe_verdict", "").strip() == "PENDING_HUMAN_REVIEW"
            or r2.get("gate1_ipe_verdict", "").strip() == "PENDING_HUMAN_REVIEW"
        ]
    else:
        pending_indices = [
            idx for idx, row in enumerate(rows) if row.get("gate1_ipe_verdict", "").strip() == "PENDING_HUMAN_REVIEW"
        ]
    if shuffle and len(pending_indices) > 1:
        random.Random(seed).shuffle(pending_indices)

    if not pending_indices:
        print(f"All {len(rows)} rows in {csv_path.name} are already completed. Scoring now...")
    else:
        reviewer = reviewer_id or input_fn("Enter your Reviewer ID (e.g. reviewer_01): ").strip() or "human_reviewer"
        print(
            f"\nStarting blind review ({len(pending_indices)} pending packet(s), "
            f"mode={mode}, shuffled={shuffle}). Type 'q' at any prompt to save & pause.\n"
        )
        if mode in {"blind_checklist", "two_stage"}:
            print(CA_CHECKLIST_BLOCK.strip())
            print("-" * 72)

        for step, row_idx in enumerate(pending_indices, 1):
            pid = rows[row_idx]["packet_id"]
            pkt_file = packets_dir / f"{pid}.json"
            packet = json.loads(pkt_file.read_text(encoding="utf-8"))

            blind_id = blind_case_id(pid)
            _print_packet_summary(packet, step=step, total=len(pending_indices))

            if mode == "two_stage":
                assert stage2_rows is not None and resolved_stage2_csv is not None
                if rows[row_idx].get("gate1_ipe_verdict", "").strip() == "PENDING_HUMAN_REVIEW":
                    t1 = time.monotonic()
                    s1 = _prompt_gates(auto_cascade, input_fn, prefix="[Stage 1: Blind Checklist] ")
                    if s1 is None:
                        break
                    s1_g1, s1_g2, s1_g3, s1_notes = s1
                    s1_min = round((time.monotonic() - t1) / 60.0, 2)
                    s1_tag = "[mode=blind_checklist, stage=1]"
                    rows[row_idx]["reviewer_id"] = reviewer
                    rows[row_idx]["gate1_ipe_verdict"] = s1_g1
                    rows[row_idx]["gate2_classification"] = s1_g2
                    rows[row_idx]["gate3_pcaob_rating"] = s1_g3
                    rows[row_idx]["review_minutes"] = str(s1_min)
                    rows[row_idx]["manual_notes"] = f"{s1_tag} {s1_notes}".strip() if s1_notes else f"{s1_tag} Stage 1 locked"
                    _save_csv(csv_path, fieldnames, rows)
                    print(f"Locked Stage 1 for {blind_id} ({s1_min} min). Unlocking Stage 2 DuckDB SQL...")
                else:
                    print(f"Stage 1 already locked for {blind_id}. Resuming Stage 2 DuckDB SQL...")

                t2 = time.monotonic()
                sql_steps, aborted = _run_human_sql_loop(duckdb_path, input_fn, packet=packet)
                if aborted:
                    break
                s2 = _prompt_gates(auto_cascade, input_fn, prefix="[Stage 2: SQL-Assisted] ")
                if s2 is None:
                    break
                s2_g1, s2_g2, s2_g3, s2_notes = s2
                s2_min = round((time.monotonic() - t2) / 60.0, 2)
                s2_tag = f"[mode=sql_assisted, stage=2, sql_steps={sql_steps}]"
                stage2_rows[row_idx]["reviewer_id"] = reviewer
                stage2_rows[row_idx]["gate1_ipe_verdict"] = s2_g1
                stage2_rows[row_idx]["gate2_classification"] = s2_g2
                stage2_rows[row_idx]["gate3_pcaob_rating"] = s2_g3
                stage2_rows[row_idx]["review_minutes"] = str(s2_min)
                stage2_rows[row_idx]["manual_notes"] = f"{s2_tag} {s2_notes}".strip() if s2_notes else f"{s2_tag} Stage 2 completed"
                _save_csv(resolved_stage2_csv, stage2_fields, stage2_rows)
                print(f"Saved Stage 2 for {blind_id} ({s2_min} min, {sql_steps} SQL steps).\n")
                continue

            t0 = time.monotonic()
            sql_steps = 0
            if mode == "sql_assisted":
                sql_steps, aborted = _run_human_sql_loop(duckdb_path, input_fn, packet=packet)
                if aborted:
                    break

            outcome = _prompt_gates(auto_cascade, input_fn)
            if outcome is None:
                break
            g1, g2, g3, notes = outcome
            elapsed_min = round((time.monotonic() - t0) / 60.0, 2)
            mode_tag = f"[mode={mode}, sql_steps={sql_steps}]"
            full_notes = f"{mode_tag} {notes}".strip() if notes else f"{mode_tag} Blind manual review completed"

            rows[row_idx]["reviewer_id"] = reviewer
            rows[row_idx]["gate1_ipe_verdict"] = g1
            rows[row_idx]["gate2_classification"] = g2
            rows[row_idx]["gate3_pcaob_rating"] = g3
            rows[row_idx]["review_minutes"] = str(elapsed_min)
            rows[row_idx]["manual_notes"] = full_notes
            _save_csv(csv_path, fieldnames, rows)
            print(f"Saved {blind_id} ({elapsed_min} min).\n")

    stage1_label = "blind_checklist" if mode == "two_stage" else mode
    metrics = _score_csv_subset(csv_path, manifest_path, stage1_label)
    if metrics.get("completed_count", 1) == 0:
        return metrics

    if mode == "two_stage" and resolved_stage2_csv is not None:
        stage2_metrics = _score_csv_subset(resolved_stage2_csv, manifest_path, "sql_assisted")
        s1_n = int(metrics.get("total_packets", 0) or 0)
        s2_n = int(stage2_metrics.get("total_packets", 0) or 0)
        if s1_n != s2_n:
            print(
                f"WARNING: Stage 1 has {s1_n} completed packet(s) while Stage 2 has {s2_n}; "
                "re-run --mode two_stage to finish pending Stage 2 reviews.",
                file=sys.stderr,
            )
        metrics["stage2_sql_assisted"] = stage2_metrics
        stage2_out = metrics_out.with_name(f"{metrics_out.stem}_sql_stage2.json")
        stage2_out.parent.mkdir(parents=True, exist_ok=True)
        stage2_out.write_text(json.dumps(stage2_metrics, indent=2) + "\n", encoding="utf-8")

    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    metrics_out.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"\nDumped human review metrics ({metrics['total_packets']} packets) to {metrics_out}:")
    print(json.dumps(metrics, indent=2))
    return metrics


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Interactive blind human review CLI for 20 stratified packets.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH)
    parser.add_argument("--stage2-csv", type=Path, default=None)
    parser.add_argument("--packets-dir", type=Path, default=DEFAULT_PACKETS_DIR)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--duckdb", type=Path, default=DEFAULT_DUCKDB_PATH)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--reviewer-id", type=str, default=None)
    parser.add_argument("--mode", choices=REVIEW_MODES, default="blind_checklist")
    parser.add_argument("--shuffle", dest="shuffle", action="store_true", default=True)
    parser.add_argument("--no-shuffle", dest="shuffle", action="store_false")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--strict-gates", dest="auto_cascade", action="store_false", default=True)
    parser.add_argument(
        "--compare-csvs",
        type=Path,
        nargs="+",
        default=None,
        help="Compute multi-rater Cohen's/Fleiss' kappa across >=2 completed CSV files.",
    )
    args = parser.parse_args(argv)

    if args.compare_csvs:
        compare_out = args.output or DEFAULT_AGREEMENT_OUT
        rater_preds = {path.stem: load_predictions_csv(path) for path in args.compare_csvs}
        agreement = compute_inter_rater_agreement(rater_preds)
        rendered = json.dumps(agreement, indent=2)
        print(rendered)
        compare_out.parent.mkdir(parents=True, exist_ok=True)
        compare_out.write_text(rendered + "\n", encoding="utf-8")
        return 0

    run_interactive_review(
        csv_path=args.csv,
        packets_dir=args.packets_dir,
        manifest_path=args.manifest,
        metrics_out=args.output or DEFAULT_METRICS_OUT,
        duckdb_path=args.duckdb,
        stage2_csv_path=args.stage2_csv,
        reviewer_id=args.reviewer_id,
        mode=args.mode,
        shuffle=args.shuffle,
        seed=args.seed,
        auto_cascade=args.auto_cascade,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
