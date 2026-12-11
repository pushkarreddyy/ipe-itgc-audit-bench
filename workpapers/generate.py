"""Deterministic generator for Layer 1 ITGC & IPE audit workpapers.

Reads ``traps/manifest.json`` and emits practitioner-ready Markdown and JSON
workpapers for each audit test case under ``workpapers/output/``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "traps" / "manifest.json"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "output"

CANONICAL_CASE_ORDER: tuple[str, ...] = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

CASE_TITLES: dict[str, str] = {
    "clean_control_baseline": "Clean Control Baseline — Termination Timeliness",
    "trap_utc_cutoff": "IPE Trap — UTC Cutoff Boundary Truncation",
    "trap_inner_join_orphan": "IPE Trap — INNER JOIN Drops Orphaned Privileged Accounts",
    "trap_stale_admin_filter": "IPE Trap — Stale Admin Role Filter & Cut-Off",
    "trap_screenshot_mismatch": "IPE Trap — Manual Screenshot / CSV Integrity Mismatch",
    "ctrl_dev_to_prod_sod": "Control Exception — Dev-to-Prod Segregation of Duties (SoD)",
    "ctrl_post_term_and_uar": "Control Exception — Post-Termination Privileged Logins & UAR",
}

DEFAULT_ROOT_CAUSE_CODES: dict[str, str] = {
    "clean_control_baseline": "NONE_BASELINE_VERIFIED",
    "trap_utc_cutoff": "UTC_BOUNDARY_TRUNCATION",
    "trap_inner_join_orphan": "INNER_JOIN_ORPHAN_EXCLUSION",
    "trap_stale_admin_filter": "STALE_ADMIN_FILTER_AND_CUTOFF",
    "trap_screenshot_mismatch": "MANUAL_SCREENSHOT_CSV_UNVERIFIED",
    "ctrl_dev_to_prod_sod": "PREVENTIVE_DEV_TO_PROD_SOD_BYPASS",
    "ctrl_post_term_and_uar": "POST_TERM_ACCESS_AND_BULK_DORMANT_UAR",
}

CONTROL_OBJECTIVES: dict[str, str] = {
    "ITGC-AC-01": (
        "Ensure all terminated employees in scope have linked IAM accounts disabled "
        "within 24 hours of HR termination effective timestamp without post-termination access."
    ),
    "ITGC-AC-02": (
        "Ensure terminated employee access across all departments is revoked within "
        "24 hours of HR termination UTC timestamp, with complete UTC-normalized audit extraction."
    ),
    "ITGC-AC-03": (
        "Ensure all active privileged accounts (including service and contractor accounts "
        "without HR employee links) are governed, inventoried, and periodically reviewed."
    ),
    "ITGC-AC-04": (
        "Ensure all privileged and administrative role grants within the audit period "
        "are formally authorized, tracked across all privileged role names, and reconciled."
    ),
    "ITGC-AC-05": (
        "Ensure terminated personnel do not retain active privileged SSO access beyond "
        "24 hours post-termination and periodic User Access Reviews (UARs) critically "
        "evaluate dormant privileged entitlements rather than bulk rubber-stamping."
    ),
    "ITGC-CM-01": (
        "Ensure preventive Segregation of Duties (SoD) across the software delivery "
        "lifecycle so no individual can author code, self-approve, and merge/deploy "
        "changes directly to production."
    ),
    "ITGC-OPS-01": (
        "Ensure production database backups complete successfully and periodic restore "
        "verifications validate recoverability and cryptographic integrity from "
        "immutable operational logs."
    ),
}

SOURCE_TYPE_GRADING: dict[str, tuple[str, str]] = {
    "IMMUTABLE_SYSTEM_LOG": (
        "HIGH_RELIABILITY (System-Generated Immutable Log)",
        (
            "Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 "
            "source provenance requirements when query logic and SHA-256 checksums reconcile."
        ),
    ),
    "MANUAL_SCREENSHOT_CSV": (
        "LOW_RELIABILITY (Manual Screenshot / User-Edited CSV)",
        (
            "Manually captured screenshot or unverified CSV export lacking system-generated "
            "query provenance; fails PCAOB AS 1105 IPE reliability due to omission, "
            "truncation, and manual alteration risk."
        ),
    ),
}


def load_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    """Load and validate the traps manifest keyed by ``case_id``."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest file not found: {manifest_path}")

    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "cases" in raw and isinstance(raw["cases"], dict):
        raw = raw["cases"]

    if not isinstance(raw, dict):
        raise TypeError(f"Expected manifest JSON object keyed by case_id in {manifest_path}")

    return raw


def ordered_case_ids(manifest: dict[str, dict[str, Any]]) -> list[str]:
    """Return case IDs in canonical benchmark order followed by any extra keys."""
    seen = [cid for cid in CANONICAL_CASE_ORDER if cid in manifest]
    extras = sorted(cid for cid in manifest if cid not in seen)
    return seen + extras


def normalize_manifest_entry(raw_entry: dict[str, Any]) -> dict[str, Any]:
    """Normalize either the canonical prompt schema or ``traps/manifest.json`` schema."""
    case_id = str(raw_entry["case_id"])
    domain = str(raw_entry.get("domain", "ITGC"))
    title = str(
        raw_entry.get("title")
        or CASE_TITLES.get(case_id)
        or f"{raw_entry.get('control_id', case_id)} ({domain})"
    )
    scope_period = str(raw_entry.get("scope_period") or raw_entry.get("period") or "2026-Q4")
    classification = str(
        raw_entry.get("classification") or raw_entry.get("control_outcome") or "IPE_EXTRACTION_DEFECT"
    )
    pcaob_rating = str(
        raw_entry.get("pcaob_rating") or raw_entry.get("deficiency_level") or "N/A_INVALID_IPE"
    )
    three_lod_owner = str(
        raw_entry.get("three_lod_owner") or raw_entry.get("routing") or "1LOD_ENGINEERING"
    )

    expected_count = int(
        raw_entry["expected_source_count"]
        if "expected_source_count" in raw_entry
        else raw_entry["auth_row_count"]
    )
    reported_count = int(
        raw_entry["reported_ipe_count"]
        if "reported_ipe_count" in raw_entry
        else raw_entry["mgmt_row_count"]
    )
    expected_sha256 = str(
        raw_entry.get("expected_sha256") or raw_entry.get("auth_sha256") or ""
    )
    reported_sha256 = str(
        raw_entry.get("reported_sha256") or raw_entry.get("mgmt_sha256") or ""
    )
    checksum_match = bool(
        raw_entry["checksum_match"]
        if "checksum_match" in raw_entry
        else raw_entry.get("hashes_match", False)
    )
    ipe_source_type = str(
        raw_entry.get("ipe_source_type")
        or raw_entry.get("evidence_source")
        or "IMMUTABLE_SYSTEM_LOG"
    )

    dropped_ids_raw = (
        raw_entry.get("dropped_record_ids")
        if raw_entry.get("dropped_record_ids") is not None
        else raw_entry.get("missing_from_mgmt_ids", [])
    )
    dropped_record_ids = [str(x) for x in (dropped_ids_raw or [])]
    dropped_record_total = int(
        raw_entry.get("missing_from_mgmt_count", len(dropped_record_ids))
    )

    exception_ids = [str(x) for x in (raw_entry.get("exception_ids") or [])]
    control_exception_total = int(
        raw_entry.get("control_exception_count", len(exception_ids))
    )

    root_cause_code = str(
        raw_entry.get("root_cause_code")
        or DEFAULT_ROOT_CAUSE_CODES.get(case_id)
        or classification
    )
    summary = str(
        raw_entry.get("summary") or raw_entry.get("findings_summary") or ""
    ).strip()

    comp_details = raw_entry.get("compensating_control_details") or {}
    comp_note = str(raw_entry.get("compensating_control_note") or "").strip()
    if not comp_note and isinstance(comp_details, dict) and comp_details:
        cited = comp_details.get("control_cited", "detective review")
        nature = comp_details.get("nature", "detective_only")
        with_rev = comp_details.get("exceptions_with_diff_reviewed")
        without_rev = comp_details.get("exceptions_without_diff_reviewed")
        if with_rev is not None and without_rev is not None:
            comp_note = (
                f"Cited compensating control '{cited}' (nature={nature}) covered "
                f"{with_rev} exception(s) and missed {without_rev} exception(s)."
            )
        else:
            comp_note = f"Cited compensating control '{cited}' (nature={nature})."

    return {
        "case_id": case_id,
        "control_id": str(raw_entry["control_id"]),
        "domain": domain,
        "title": title,
        "scope_period": scope_period,
        "period_start_utc": str(raw_entry.get("period_start_utc", "2026-10-01T00:00:00Z")),
        "period_end_utc": str(raw_entry.get("period_end_utc", "2026-12-31T23:59:59Z")),
        "ipe_verdict": str(raw_entry["ipe_verdict"]),
        "classification": classification,
        "pcaob_rating": pcaob_rating,
        "three_lod_owner": three_lod_owner,
        "expected_source_count": expected_count,
        "reported_ipe_count": reported_count,
        "expected_sha256": expected_sha256,
        "reported_sha256": reported_sha256,
        "checksum_match": checksum_match,
        "ipe_source_type": ipe_source_type,
        "management_ipe_type": str(raw_entry.get("management_ipe_type", "")),
        "management_sql": str(raw_entry.get("management_sql") or "").strip(),
        "authoritative_sql": str(raw_entry.get("authoritative_sql") or "").strip(),
        "management_csv_preview": raw_entry.get("management_csv_preview"),
        "dropped_record_ids": dropped_record_ids,
        "dropped_record_total": dropped_record_total,
        "exception_ids": exception_ids,
        "control_exception_total": control_exception_total,
        "exception_breakdown": raw_entry.get("exception_breakdown"),
        "root_cause_code": root_cause_code,
        "compensating_control_evaluated": bool(
            raw_entry.get("compensating_control_evaluated", False)
        ),
        "compensating_control_sufficient": bool(
            raw_entry.get("compensating_control_sufficient", False)
        ),
        "compensating_control_note": comp_note,
        "compensating_control_details": comp_details,
        "summary": summary,
    }


def resolve_control_objective(entry: dict[str, Any]) -> str:
    """Resolve a crisp practitioner control objective for the normalized entry."""
    control_id = str(entry.get("control_id", "")).strip()
    if control_id in CONTROL_OBJECTIVES:
        return CONTROL_OBJECTIVES[control_id]

    for token in control_id.replace("/", " ").replace(",", " ").split():
        if token in CONTROL_OBJECTIVES:
            return CONTROL_OBJECTIVES[token]

    domain = str(entry.get("domain", "ITGC")).strip()
    title = str(entry.get("title", "Control Execution")).strip()
    return (
        f"Ensure {domain} controls operate effectively for '{title}' with complete, "
        "accurate, and verifiable Information Produced by the Entity (IPE)."
    )


def grade_source_type(ipe_source_type: str) -> tuple[str, str]:
    """Grade IPE source type reliability (Immutable System Log vs. Manual Screenshot)."""
    if ipe_source_type in SOURCE_TYPE_GRADING:
        return SOURCE_TYPE_GRADING[ipe_source_type]
    return (
        f"UNGRADED_OR_UNKNOWN ({ipe_source_type})",
        (
            "Source type is outside recognized immutable log provenance classes and must "
            "be independently corroborated prior to audit reliance."
        ),
    )


def derive_final_conclusion(entry: dict[str, Any]) -> str:
    """Map manifest verdict and classification to workpaper final conclusion token."""
    ipe_verdict = entry["ipe_verdict"]
    classification = entry["classification"]

    if ipe_verdict == "REJECT_IPE" or classification == "IPE_EXTRACTION_DEFECT":
        return "REJECT_IPE"
    if classification == "CONTROL_OPERATING_EXCEPTION":
        return "EXCEPTION_NOTED"
    if classification == "CLEAN_PASS" and ipe_verdict == "VALID_IPE":
        return "CLEAN_PASS"
    return "REJECT_IPE" if ipe_verdict != "VALID_IPE" else "EXCEPTION_NOTED"


def build_conclusion_rationale(
    entry: dict[str, Any],
    final_conclusion: str,
    count_variance: int,
) -> str:
    """Produce a concise, practitioner-authentic conclusion statement."""
    ipe_verdict = entry["ipe_verdict"]
    classification = entry["classification"]
    pcaob_rating = entry["pcaob_rating"]
    dropped_total = entry["dropped_record_total"]
    exception_total = entry["control_exception_total"]
    root_cause = entry["root_cause_code"]

    if final_conclusion == "REJECT_IPE":
        return (
            f"IPE REJECTED ({ipe_verdict} / {classification}). Reported population "
            f"diverges from authoritative source (count variance: {count_variance:+d}, "
            f"checksum_match={entry['checksum_match']}, source={entry['ipe_source_type']}, "
            f"dropped_records={dropped_total}, root_cause={root_cause}). Control operating "
            f"effectiveness cannot be evaluated; PCAOB AS 2201 rating is {pcaob_rating} "
            "pending authoritative re-extraction."
        )
    if final_conclusion == "EXCEPTION_NOTED":
        return (
            f"IPE VERIFIED ({ipe_verdict}); CONTROL OPERATING EXCEPTION NOTED "
            f"({classification}). Population tie-out passed with zero count or hash "
            f"variance, but {exception_total} operating exception(s) were identified "
            f"(root_cause={root_cause}). Assessed PCAOB AS 2201 rating: {pcaob_rating}."
        )
    return (
        f"CLEAN PASS ({ipe_verdict} / {classification}). Authoritative immutable log "
        "extraction reconciled with zero count variance, exact SHA-256 match, and "
        f"zero control operating exceptions. Assessed PCAOB AS 2201 rating: {pcaob_rating}."
    )


def build_workpaper_payload(raw_entry: dict[str, Any]) -> dict[str, Any]:
    """Construct structured JSON payload for one audit workpaper."""
    entry = normalize_manifest_entry(raw_entry)
    count_variance = entry["reported_ipe_count"] - entry["expected_source_count"]
    source_grade, source_rationale = grade_source_type(entry["ipe_source_type"])

    mgmt_sql = entry["management_sql"]
    auth_sql = entry["authoritative_sql"]
    queries_identical = bool(mgmt_sql and auth_sql and mgmt_sql == auth_sql)

    final_conclusion = derive_final_conclusion(entry)
    rationale = build_conclusion_rationale(entry, final_conclusion, count_variance)

    return {
        "workpaper_type": "ITGC_IPE_AUDIT_WORKPAPER",
        "case_id": entry["case_id"],
        "control_id": entry["control_id"],
        "domain": entry["domain"],
        "title": entry["title"],
        "scope_period": entry["scope_period"],
        "period_start_utc": entry["period_start_utc"],
        "period_end_utc": entry["period_end_utc"],
        "control_objective": resolve_control_objective(entry),
        "extraction_parameters": {
            "management_ipe_type": entry["management_ipe_type"] or "SQL",
            "management_sql": mgmt_sql,
            "authoritative_sql": auth_sql,
            "management_csv_preview": entry["management_csv_preview"],
            "queries_identical": queries_identical,
            "root_cause_code": entry["root_cause_code"],
            "summary": entry["summary"],
        },
        "ipe_tie_out": {
            "expected_source_count": entry["expected_source_count"],
            "reported_ipe_count": entry["reported_ipe_count"],
            "count_variance": count_variance,
            "expected_sha256": entry["expected_sha256"],
            "reported_sha256": entry["reported_sha256"],
            "checksum_match": entry["checksum_match"],
            "ipe_source_type": entry["ipe_source_type"],
            "source_reliability_grade": source_grade,
            "source_reliability_rationale": source_rationale,
            "ipe_verdict": entry["ipe_verdict"],
        },
        "schedules": {
            "dropped_record_count": entry["dropped_record_total"],
            "dropped_record_ids": entry["dropped_record_ids"],
            "exception_count": entry["control_exception_total"],
            "exception_ids": entry["exception_ids"],
            "exception_breakdown": entry["exception_breakdown"],
        },
        "conclusion": {
            "final_conclusion": final_conclusion,
            "classification": entry["classification"],
            "pcaob_rating": entry["pcaob_rating"],
            "three_lod_owner": entry["three_lod_owner"],
            "rationale": rationale,
        },
    }


def _format_id_list(ids: list[str], total_count: int, empty_label: str) -> str:
    """Format a list of record IDs as a Markdown table or explicit none statement."""
    if not ids and total_count == 0:
        return f"None ({empty_label})."
    if not ids:
        return f"Total count: `{total_count}` (individual IDs not enumerated)."

    note = ""
    if total_count > len(ids):
        note = f"\n\nShowing {len(ids)} sample identifier(s) out of {total_count} total records.\n"

    rows = ["| # | Record Identifier |", "| ---: | :--- |"]
    for idx, record_id in enumerate(ids, start=1):
        rows.append(f"| {idx} | `{record_id}` |")
    return "\n".join(rows) + note


def render_workpaper_markdown(payload: dict[str, Any]) -> str:
    """Render structured workpaper payload into practitioner Markdown."""
    tie = payload["ipe_tie_out"]
    ext = payload["extraction_parameters"]
    sched = payload["schedules"]
    conc = payload["conclusion"]

    checksum_status = "MATCH (PASS)" if tie["checksum_match"] else "MISMATCH (FAIL)"
    if ext["queries_identical"]:
        query_status = "ALIGNED (Management SQL matches Authoritative SQL)"
    elif not ext["management_sql"]:
        query_status = "NON-SQL SUBMISSION (Manual CSV / Screenshot Extract — No Verifiable Query)"
    else:
        query_status = "DIVERGENT (Management SQL differs from Authoritative SQL)"

    summary_block = f"\n- **Case Summary**: {ext['summary']}\n" if ext["summary"] else ""

    csv_preview_block = ""
    if ext.get("management_csv_preview"):
        csv_preview_block = (
            "\n### Management-Provided CSV / Screenshot Preview\n\n"
            "```csv\n"
            f"{ext['management_csv_preview']}\n"
            "```\n"
        )

    dropped_section = _format_id_list(
        sched["dropped_record_ids"],
        sched["dropped_record_count"],
        "no records dropped during extraction",
    )
    exception_section = _format_id_list(
        sched["exception_ids"],
        sched["exception_count"],
        "no control operating exceptions identified",
    )

    breakdown_block = ""
    if sched.get("exception_breakdown"):
        items = ", ".join(
            f"`{k}`={v}" for k, v in sched["exception_breakdown"].items()
        )
        breakdown_block = f"\n- **Exception Breakdown**: {items}\n"

    lines = [
        f"# ITGC & IPE Audit Workpaper: `{payload['case_id']}`",
        "",
        "## 1. Engagement & Control Metadata",
        "",
        "| Attribute | Value |",
        "| :--- | :--- |",
        f"| **Case ID** | `{payload['case_id']}` |",
        f"| **Control ID** | `{payload['control_id']}` |",
        f"| **ITGC Domain** | `{payload['domain']}` |",
        f"| **Control Title** | {payload['title']} |",
        f"| **Scope Period** | `{payload['scope_period']}` |",
        f"| **3LoD Owner** | `{conc['three_lod_owner']}` |",
        "",
        "## 2. Control Objective",
        "",
        payload["control_objective"],
        "",
        "## 3. Extraction Parameters & SQL Reconciliation",
        "",
        f"- **Scope Window**: `{payload['scope_period']}` (`{payload['period_start_utc']}` to `{payload['period_end_utc']}`)",
        f"- **Management IPE Type**: `{ext['management_ipe_type']}`",
        f"- **Query Alignment Status**: {query_status}",
        f"- **Root Cause Code**: `{ext['root_cause_code']}`" + summary_block,
        "### Management-Provided Extraction SQL",
        "",
        "```sql",
        ext["management_sql"] or "-- None supplied (manual CSV/screenshot submission)",
        "```",
        csv_preview_block.rstrip(),
        "",
        "### Authoritative Audit Re-Performance SQL",
        "",
        "```sql",
        ext["authoritative_sql"] or "-- No authoritative SQL supplied",
        "```",
        "",
        "## 4. IPE Completeness & Accuracy Tie-Out Table",
        "",
        "| Verification Attribute | Result / Value |",
        "| :--- | :--- |",
        f"| **Expected Source Count** | `{tie['expected_source_count']}` |",
        f"| **Reported IPE Count** | `{tie['reported_ipe_count']}` |",
        f"| **Count Variance** | `{tie['count_variance']:+d}` |",
        f"| **Expected SHA-256** | `{tie['expected_sha256']}` |",
        f"| **Reported SHA-256** | `{tie['reported_sha256']}` |",
        f"| **Checksum Match** | `{tie['checksum_match']}` ({checksum_status}) |",
        f"| **IPE Source Type** | `{tie['ipe_source_type']}` |",
        f"| **Source Reliability Grade** | `{tie['source_reliability_grade']}` |",
        f"| **IPE Verdict** | **`{tie['ipe_verdict']}`** |",
        "",
        f"**Source Reliability Evaluation**: {tie['source_reliability_rationale']}",
        "",
        "## 5. Exception & Dropped-Record Schedule",
        "",
        f"### Dropped / Omitted Records (`{sched['dropped_record_count']}`)",
        "",
        dropped_section,
        "",
        f"### Control Operating Exceptions (`{sched['exception_count']}`)" + breakdown_block,
        "",
        exception_section,
        "",
        "## 6. Final Conclusion",
        "",
        "| Conclusion Field | Determination |",
        "| :--- | :--- |",
        f"| **Final Conclusion** | **`{conc['final_conclusion']}`** |",
        f"| **Classification** | `{conc['classification']}` |",
        f"| **PCAOB AS 2201 Rating** | `{conc['pcaob_rating']}` |",
        f"| **3LoD Primary Owner** | `{conc['three_lod_owner']}` |",
        "",
        f"**Conclusion Rationale**: {conc['rationale']}",
        "",
    ]
    return "\n".join(lines)


def generate_workpapers(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> list[Path]:
    """Generate Markdown and JSON workpapers for every case in ``manifest_path``."""
    manifest = load_manifest(manifest_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    written_files: list[Path] = []
    for case_id in ordered_case_ids(manifest):
        entry = manifest[case_id]
        payload = build_workpaper_payload(entry)

        md_path = output_dir / f"{case_id}_workpaper.md"
        json_path = output_dir / f"{case_id}_workpaper.json"

        with md_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(render_workpaper_markdown(payload))
        with json_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(payload, indent=2) + "\n")

        written_files.extend([md_path, json_path])

    return written_files


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for ``python -m workpapers.generate``."""
    parser = argparse.ArgumentParser(
        description="Generate ITGC & IPE audit workpapers from traps/manifest.json."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help="Path to traps/manifest.json",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Output directory for generated workpapers",
    )
    args = parser.parse_args(argv)

    written = generate_workpapers(manifest_path=args.manifest, output_dir=args.output_dir)
    print(f"Generated {len(written)} workpaper files in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
