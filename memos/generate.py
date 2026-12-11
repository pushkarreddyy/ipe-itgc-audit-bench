"""Deterministic generator for GAO Yellow Book (GAGAS) CCCER Audit Memos.

Reads ``traps/manifest.json`` and ``crosswalks/itgc_crosswalk.csv`` and emits
Markdown CCCER memos and structured JSON metadata under ``memos/output/``.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from workpapers.generate import (
    load_manifest,
    normalize_manifest_entry,
    ordered_case_ids,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "traps" / "manifest.json"
DEFAULT_CROSSWALK_PATH = PROJECT_ROOT / "crosswalks" / "itgc_crosswalk.csv"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "output"

PCAOB_CODE_LABELS: dict[str, str] = {
    "NO_DEFICIENCY": "NO_DEFICIENCY (Control Operating Effectively)",
    "N/A_INVALID_IPE": "N/A_INVALID_IPE (Control Conclusion Blocked — Invalid IPE)",
    "CONTROL_DEFICIENCY": "CONTROL_DEFICIENCY (CD)",
    "SIGNIFICANT_DEFICIENCY": "SIGNIFICANT_DEFICIENCY (SD)",
    "MATERIAL_WEAKNESS": "MATERIAL_WEAKNESS (MW)",
}

COMPENSATING_CASE_IDS: frozenset[str] = frozenset(
    {"ctrl_dev_to_prod_sod", "ctrl_post_term_and_uar"}
)

DEFAULT_CRITERIA_FALLBACK: dict[str, str] = {
    "pcaob_as2201_ref": "PCAOB AS 2201.B24; PCAOB AS 1105.10 (Completeness & Accuracy of IPE)",
    "aicpa_soc2_tsc": "AICPA SOC 2 CC6.1; AICPA SOC 2 CC7.2; AICPA SOC 2 CC8.1",
    "iso_27001_2022_annex_a": "ISO/IEC 27001:2022 A.5.15, A.5.18, A.8.15, A.8.32",
    "nist_sp800_53_rev5": "NIST SP 800-53 Rev. 5 AC-2, AC-5, AU-9, CM-3, CM-5",
    "shared_responsibility_owner": "Customer (ITGC Owner)",
}


def load_crosswalk(crosswalk_path: Path = DEFAULT_CROSSWALK_PATH) -> dict[str, dict[str, str]]:
    """Load ITGC framework mappings from ``crosswalks/itgc_crosswalk.csv``."""
    if not crosswalk_path.exists():
        return {}

    mappings: dict[str, dict[str, str]] = {}
    with crosswalk_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            cid = (row.get("control_id") or "").strip()
            if cid:
                mappings[cid] = {k: (v or "").strip() for k, v in row.items()}
    return mappings


def resolve_criteria(
    control_id: str,
    crosswalk: dict[str, dict[str, str]],
) -> dict[str, str]:
    """Resolve PCAOB, NIST SP 800-53, ISO/IEC 27001, and AICPA SOC 2 criteria."""
    tokens = [t.strip() for t in control_id.replace("/", " ").replace(",", " ").split() if t.strip()]
    matched_rows: list[dict[str, str]] = []

    if control_id in crosswalk:
        matched_rows.append(crosswalk[control_id])
    else:
        for tok in tokens:
            if tok in crosswalk and crosswalk[tok] not in matched_rows:
                matched_rows.append(crosswalk[tok])

    if not matched_rows:
        return dict(DEFAULT_CRITERIA_FALLBACK)

    def _join_unique(field: str) -> str:
        vals: list[str] = []
        for row in matched_rows:
            val = row.get(field, "").strip()
            if val and val not in vals:
                vals.append(val)
        return "; ".join(vals) if vals else DEFAULT_CRITERIA_FALLBACK[field]

    return {
        "pcaob_as2201_ref": _join_unique("pcaob_as2201_ref"),
        "aicpa_soc2_tsc": _join_unique("aicpa_soc2_tsc"),
        "iso_27001_2022_annex_a": _join_unique("iso_27001_2022_annex_a"),
        "nist_sp800_53_rev5": _join_unique("nist_sp800_53_rev5"),
        "shared_responsibility_owner": _join_unique("shared_responsibility_owner"),
    }


def classify_gate(entry: dict[str, Any]) -> dict[str, Any]:
    """Determine the IPE vs. Control Operating Defect Gate determination."""
    ipe_verdict = entry["ipe_verdict"]
    classification = entry["classification"]

    if ipe_verdict == "REJECT_IPE" or classification == "IPE_EXTRACTION_DEFECT":
        return {
            "gate_status": "IPE_EXTRACTION_DEFECT",
            "gate_banner": (
                "IPE Extraction Defect — Evidence Rejected (Re-pull Required, "
                "Control Conclusion Blocked)"
            ),
            "control_conclusion_permitted": False,
        }
    if classification == "CONTROL_OPERATING_EXCEPTION":
        return {
            "gate_status": "CONTROL_OPERATING_EXCEPTION",
            "gate_banner": (
                "Control Operating Exception — IPE Verified, Preventive/Detective "
                "Control Failure Identified"
            ),
            "control_conclusion_permitted": True,
        }
    return {
        "gate_status": "CLEAN_PASS",
        "gate_banner": (
            "Clean Control Baseline — IPE Verified, Control Operating Effectively"
        ),
        "control_conclusion_permitted": True,
    }


def build_cccer_sections(
    entry: dict[str, Any],
    criteria: dict[str, str],
    gate: dict[str, Any],
) -> dict[str, str]:
    """Build GAO Yellow Book (GAGAS) Condition, Criteria, Cause, Effect, Recommendation."""
    case_id = entry["case_id"]
    control_id = entry["control_id"]
    scope_period = entry["scope_period"]
    expected_count = entry["expected_source_count"]
    reported_count = entry["reported_ipe_count"]
    variance = reported_count - expected_count
    checksum_match = entry["checksum_match"]
    source_type = entry["ipe_source_type"]
    dropped = entry["dropped_record_ids"]
    dropped_total = entry["dropped_record_total"]
    exceptions = entry["exception_ids"]
    exception_total = entry["control_exception_total"]
    root_cause = entry["root_cause_code"]
    summary = entry["summary"]

    summary_clause = f" Details: {summary.rstrip('.')}." if summary else ""
    sample_dropped = ", ".join(dropped[:10]) + (" ..." if len(dropped) > 10 else "")
    sample_exceptions = ", ".join(exceptions[:10]) + (" ..." if len(exceptions) > 10 else "")

    if gate["gate_status"] == "IPE_EXTRACTION_DEFECT":
        condition = (
            f"During {scope_period} ITGC testing for {control_id} (`{case_id}`), "
            f"management-supplied IPE reported {reported_count} record(s) against an "
            f"authoritative source count of {expected_count} (variance: {variance:+d}), "
            f"with SHA-256 `checksum_match={checksum_match}` and source type "
            f"`{source_type}`.{summary_clause} A total of {dropped_total} record(s) "
            f"were dropped or omitted from the submitted population"
            + (f" (sample IDs: {sample_dropped})." if dropped else ".")
        )
    elif gate["gate_status"] == "CONTROL_OPERATING_EXCEPTION":
        breakdown = entry.get("exception_breakdown")
        breakdown_note = (
            f" Breakdown: {', '.join(f'{k}={v}' for k, v in breakdown.items())}."
            if isinstance(breakdown, dict) and breakdown
            else ""
        )
        condition = (
            f"During {scope_period} ITGC testing for {control_id} (`{case_id}`), "
            f"the authoritative IPE extraction tied completely ({reported_count}/"
            f"{expected_count} records, SHA-256 `checksum_match={checksum_match}`, "
            f"source type `{source_type}`).{summary_clause} Substantive "
            f"audit testing identified {exception_total} control operating exception(s)"
            + (f" ({sample_exceptions})." if exceptions else ".")
            + breakdown_note
        )
    else:
        condition = (
            f"During {scope_period} ITGC testing for {control_id} (`{case_id}`), "
            f"management's extraction matched the authoritative `{source_type}` "
            f"population ({reported_count}/{expected_count} records, SHA-256 "
            f"`checksum_match={checksum_match}`).{summary_clause} Zero dropped "
            "records and 0 control operating exceptions were identified."
        )

    criteria_text = (
        f"- **GAO Yellow Book (GAGAS)**: Chapters 8 & 9 — Sufficient, appropriate "
        "evidence and structured finding elements (Condition, Criteria, Cause, Effect, "
        "Recommendation).\n"
        f"- **PCAOB Standards**: {criteria['pcaob_as2201_ref']} — Auditor must test "
        "completeness and accuracy of IPE before relying on the population to assess "
        "internal control operating effectiveness.\n"
        f"- **NIST SP 800-53 Rev. 5**: {criteria['nist_sp800_53_rev5']}.\n"
        f"- **ISO/IEC 27001:2022 Annex A**: {criteria['iso_27001_2022_annex_a']}.\n"
        f"- **AICPA SOC 2 Trust Services Criteria**: {criteria['aicpa_soc2_tsc']} "
        f"(Shared Responsibility Owner: {criteria['shared_responsibility_owner']})."
    )

    if case_id == "trap_utc_cutoff":
        cause = (
            f"Root cause code `{root_cause}`: Management's extraction query sliced local "
            "dates (`CAST(h.term_ts_utc AS DATE) <= DATE '2026-12-30'`), truncating late-day "
            "UTC termination records between `2026-12-31T19:00:00Z` and `23:59:59Z` without "
            "automated UTC-boundary or row-count parity checks."
        )
    elif case_id == "trap_inner_join_orphan":
        cause = (
            f"Root cause code `{root_cause}`: Management's extraction used an `INNER JOIN` on "
            "nullable foreign key `iam_accounts.emp_id`, silently excluding active privileged "
            "service and contractor accounts (`emp_id IS NULL`) before population review."
        )
    elif case_id == "trap_stale_admin_filter":
        cause = (
            f"Root cause code `{root_cause}`: Management's extraction excluded `role != 'svc_admin'` "
            "and executed against a stale `2026-12-29T23:59:59Z` cut-off without change-controlled "
            "SQL review or post-quarter delta reconciliation."
        )
    elif case_id == "trap_screenshot_mismatch":
        cause = (
            f"Root cause code `{root_cause}`: Evidence was supplied as a cropped manual CSV/"
            "screenshot (`MANUAL_SCREENSHOT_CSV`) rather than a read-only immutable `backup_jobs` "
            "query extract, omitting failed/unverified restores without SHA-256 tie-out validation."
        )
    elif case_id == "ctrl_dev_to_prod_sod":
        cause = (
            f"Root cause code `{root_cause}`: Repository branch protections failed to block "
            "self-authored merges (`author_id == merged_by`) and unapproved deployments (`approver_id IS NULL`), "
            "relying only on partial detective `post_deploy_diff_reviewed` reviews after production push."
        )
    elif case_id == "ctrl_post_term_and_uar":
        cause = (
            f"Root cause code `{root_cause}`: Automated HRIS-to-IdP deprovisioning failed to revoke "
            "privileged SSO sessions within 24 hours of termination, while quarterly UAR reviewers "
            "bulk-approved dormant privileged entitlements without utilization checks."
        )
    else:
        cause = (
            f"Root cause code `{root_cause}`: Automated extraction scripts used "
            "exact UTC boundaries, LEFT JOIN completeness preservation, and immutable "
            "system logs with SHA-256 verification, while preventive controls operated "
            "as designed."
        )

    if gate["gate_status"] == "IPE_EXTRACTION_DEFECT":
        effect = (
            "The submitted IPE population is incomplete and unreliable under PCAOB "
            "AS 1105. Because omitted records conceal high-risk boundary, orphaned, or "
            "failed events, audit reliance is blocked and the control rating must remain "
            "`N/A_INVALID_IPE` until a validated re-extraction is performed. Relying on "
            "defective IPE risks masking a Control Deficiency, Significant Deficiency, "
            "or Material Weakness."
        )
    elif case_id == "ctrl_dev_to_prod_sod":
        effect = (
            f"Unapproved or self-merged production deployments ({exception_total} exception instance(s)) "
            "expose production codebases and financial-reporting pipelines to unauthorized logic changes "
            f"or fraud prior to any detective review. Assessed PCAOB AS 2201 classification is `{entry['pcaob_rating']}`."
        )
    elif case_id == "ctrl_post_term_and_uar":
        effect = (
            f"Active post-termination privileged authentication and bulk-approved dormant privileged "
            f"accounts ({exception_total} exception instance(s)) allow terminated insiders or unmonitored "
            "identities to modify sensitive financial systems, warranting a `MATERIAL_WEAKNESS` rating."
        )
    else:
        effect = (
            "Full audit assurance is achieved over the `2026-Q4` population. No "
            "unmitigated ICFR exposure or IPE reliability impairment exists (`NO_DEFICIENCY`)."
        )

    if gate["gate_status"] == "IPE_EXTRACTION_DEFECT":
        recommendation = (
            "1. **Reject Existing Submission & Re-Pull IPE**: 1LOD must discard the "
            "defective extract and re-extract directly from the immutable system log "
            "using the authoritative UTC-normalized SQL.\n"
            "2. **Enforce Automated Tie-Out Gate**: Require zero count variance and "
            "SHA-256 checksum parity (`checksum_match=True`) before submitting IPE "
            "to 2LOD/3LOD.\n"
            "3. **Independent Re-Test**: 3LOD / External Audit must re-perform IPE "
            "completeness/accuracy verification and only then execute control "
            "operating effectiveness testing."
        )
    elif case_id == "ctrl_dev_to_prod_sod":
        recommendation = (
            "1. **Enforce Preventive CI/CD Branch Protection**: 1LOD must lock production branches "
            "to require at least one independent approver (`approver_id != author_id`), restrict merges "
            "to CI/CD automation, and dismiss stale approvals on new commits.\n"
            "2. **Retrospective Diff Audit & Risk Appetite Review**: 2LOD must inspect code diffs across "
            "all 10 exception deployments (`DEP-SOD-01..10`) and enforce mandatory escalation when preventive SoD fails.\n"
            "3. **Independent Re-Test**: 3LOD / External Audit must test a clean remediated deployment "
            "population over a sufficient operating period before upgrading from `SIGNIFICANT_DEFICIENCY`."
        )
    elif case_id == "ctrl_post_term_and_uar":
        recommendation = (
            "1. **Revoke Active Post-Term Sessions & Dormant Privileges**: 1LOD must immediately disable "
            "all flagged privileged accounts, revoke active SSO refresh tokens, and enforce automated "
            "HRIS-to-IdP kill-switches within 24 hours of `term_ts_utc`.\n"
            "2. **Enforce UAR Activity Evidence & Forensic Review**: 2LOD must investigate all post-termination "
            "SSO logins, outlaw bulk one-click UAR approvals, and escalate the Material Weakness under governance SLA.\n"
            "3. **Independent Re-Test**: 3LOD / External Audit must independently verify post-remediation "
            "termination logs and re-certified privileged UAR records prior to reliance."
        )
    else:
        recommendation = (
            "No remediation required. Maintain automated immutable log extraction, "
            "SHA-256 tie-out verification, and preventive IAM/deprovisioning guardrails for "
            "subsequent audit periods."
        )

    return {
        "condition": condition,
        "criteria": criteria_text,
        "cause": cause,
        "effect": effect,
        "recommendation": recommendation,
    }


def build_three_lod_matrix(entry: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, str]]:
    """Build 3LoD ownership matrix across 1LOD, 2LOD, and 3LOD / External Audit."""
    primary_owner = entry["three_lod_owner"]
    gate_status = gate["gate_status"]

    if gate_status == "IPE_EXTRACTION_DEFECT":
        lod1_action = (
            "Re-pull IPE from immutable system log using authoritative SQL; remediate "
            "extraction script/query pipeline and attach SHA-256 manifest."
        )
        lod2_action = (
            "Block control sign-off; monitor IPE extraction quality KRIs and enforce "
            "evidence provenance policy (no manual screenshots/CSVs)."
        )
        lod3_action = (
            "Reject defective evidence; independently re-verify row count and SHA-256 "
            "on re-pulled population prior to testing control effectiveness."
        )
    elif gate_status == "CONTROL_OPERATING_EXCEPTION":
        lod1_action = (
            "Remediate preventive control failure (enforce CI/CD SoD / HRIS-to-IdP "
            "revocation and complete UAR remediation for all flagged exception IDs)."
        )
        lod2_action = (
            "Assess PCAOB AS 2201 severity & risk appetite breach; validate design of "
            "any claimed compensating controls; govern remediation SLA."
        )
        lod3_action = (
            "Document Control/Significant Deficiency or Material Weakness; perform "
            "independent re-test on post-remediation operating population."
        )
    else:
        lod1_action = "Maintain automated extraction pipeline and preventive ITGC controls."
        lod2_action = "Perform periodic KRI monitoring and annual control framework attestation."
        lod3_action = "Conclude NO_DEFICIENCY; retain verified IPE and workpaper package."

    return [
        {
            "line_of_defense": "1LOD — Operations Remediation",
            "designated_owner": primary_owner,
            "mandate": lod1_action,
        },
        {
            "line_of_defense": "2LOD — Tech Risk Monitoring / Appetite",
            "designated_owner": "IT Risk & Compliance Governance",
            "mandate": lod2_action,
        },
        {
            "line_of_defense": "3LOD / External Audit — Independent Re-Test",
            "designated_owner": "Internal Audit & External ICFR Auditor",
            "mandate": lod3_action,
        },
    ]


def build_compensating_control_section(entry: dict[str, Any]) -> dict[str, Any]:
    """Build Compensating Control Check details, required for control-exception cases."""
    case_id = entry["case_id"]
    evaluated = entry["compensating_control_evaluated"]
    sufficient = entry["compensating_control_sufficient"]
    note = entry["compensating_control_note"]

    applicable = case_id in COMPENSATING_CASE_IDS or evaluated

    if not applicable:
        return {
            "applicable": False,
            "evaluated": evaluated,
            "sufficient": sufficient,
            "assessment": "Not applicable — no control operating exception requiring compensating control evaluation.",
            "note": note,
        }

    if case_id == "ctrl_dev_to_prod_sod":
        default_analysis = (
            "Detective post-deployment diff reviews do NOT satisfy pre-deployment "
            "preventive Segregation of Duties (SoD) rigor under PCAOB AS 2201. "
            "Because unreviewed or self-merged code executes in production prior to "
            "any post-deploy diff inspection, an exposure window exists for unauthorized "
            "financial logic modification or transaction tampering. Even where "
            "`post_deploy_diff_reviewed=true` is recorded on a subset of deployments, "
            "partial detective review fails to prevent unauthorized production changes "
            "and cannot downgrade the Significant Deficiency classification."
        )
    elif case_id == "ctrl_post_term_and_uar":
        default_analysis = (
            "Periodic User Access Reviews (UARs) and retrospective log reviews fail "
            "as compensating controls for active post-termination privileged logins: "
            "they do not prevent unauthorized authentication during the post-termination "
            "window, and bulk rubber-stamped approvals on dormant privileged accounts "
            "demonstrate the UAR itself failed to operate with sufficient precision."
        )
    else:
        default_analysis = (
            "Detective compensating controls (such as post-deploy diff reviews) must be "
            "evaluated for precision, independence, and timing; detective reviews "
            "fail to replace missing pre-deployment preventive SoD rigor."
        )

    verdict_label = (
        "SUFFICIENT_MITIGATION (Verified)"
        if sufficient
        else "INSUFFICIENT_FAILS_PREVENTIVE_RIGOR"
    )
    combined = f"{note} {default_analysis}".strip() if note else default_analysis

    return {
        "applicable": True,
        "evaluated": evaluated,
        "sufficient": sufficient,
        "verdict": verdict_label,
        "assessment": combined,
        "note": note,
    }


def build_memo_payload(
    raw_entry: dict[str, Any],
    crosswalk: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Construct structured JSON payload for one GAO Yellow Book CCCER memo."""
    entry = normalize_manifest_entry(raw_entry)
    criteria = resolve_criteria(entry["control_id"], crosswalk)
    gate = classify_gate(entry)
    cccer = build_cccer_sections(entry, criteria, gate)
    lod_matrix = build_three_lod_matrix(entry, gate)
    compensating = build_compensating_control_section(entry)

    pcaob_rating = entry["pcaob_rating"]
    pcaob_label = PCAOB_CODE_LABELS.get(pcaob_rating, pcaob_rating)

    return {
        "memo_type": "GAO_YELLOW_BOOK_GAGAS_CCCER_MEMO",
        "case_id": entry["case_id"],
        "control_id": entry["control_id"],
        "domain": entry["domain"],
        "title": entry["title"],
        "scope_period": entry["scope_period"],
        "gate": gate,
        "pcaob_as2201_classification": {
            "rating": pcaob_rating,
            "display_label": pcaob_label,
        },
        "cccer": cccer,
        "criteria_references": criteria,
        "three_lines_of_defense": lod_matrix,
        "compensating_control_check": compensating,
        "evidence_metrics": {
            "ipe_verdict": entry["ipe_verdict"],
            "classification": entry["classification"],
            "expected_source_count": entry["expected_source_count"],
            "reported_ipe_count": entry["reported_ipe_count"],
            "checksum_match": entry["checksum_match"],
            "ipe_source_type": entry["ipe_source_type"],
            "dropped_record_count": entry["dropped_record_total"],
            "dropped_record_ids": entry["dropped_record_ids"],
            "exception_count": entry["control_exception_total"],
            "exception_ids": entry["exception_ids"],
            "root_cause_code": entry["root_cause_code"],
        },
    }


def render_memo_markdown(payload: dict[str, Any]) -> str:
    """Render structured CCCER memo payload into practitioner Markdown."""
    gate = payload["gate"]
    pcaob = payload["pcaob_as2201_classification"]
    cccer = payload["cccer"]
    lod = payload["three_lines_of_defense"]
    comp = payload["compensating_control_check"]
    metrics = payload["evidence_metrics"]

    lines = [
        f"# GAO Yellow Book (GAGAS) CCCER Audit Memo: `{payload['case_id']}`",
        "",
        "## Memorandum Header",
        "",
        "| Field | Value |",
        "| :--- | :--- |",
        f"| **Case ID** | `{payload['case_id']}` |",
        f"| **Control ID** | `{payload['control_id']}` |",
        f"| **Domain** | `{payload['domain']}` |",
        f"| **Title** | {payload['title']} |",
        f"| **Scope Period** | `{payload['scope_period']}` |",
        f"| **IPE vs. Control Gate** | **{gate['gate_banner']}** |",
        f"| **PCAOB AS 2201 Classification** | **`{pcaob['display_label']}`** |",
        "",
        "## Evidence Gate Determination (IPE Defect vs. Control Exception)",
        "",
        f"- **Gate Status**: `{gate['gate_status']}`",
        f"- **IPE Verdict**: `{metrics['ipe_verdict']}` | **Classification**: `{metrics['classification']}`",
        f"- **Control Conclusion Permitted**: `{gate['control_conclusion_permitted']}`",
        "",
        (
            "Under **PCAOB AS 1105** and **GAO Yellow Book (GAGAS)**, an **IPE Extraction Defect** "
            "(`REJECT_IPE`: Evidence Rejected — Re-pull Required, Control Conclusion Blocked) is "
            "strictly segregated from a **Control Operating Exception** (`VALID_IPE`: population "
            "verified, control design/operating failure observed). Control effectiveness cannot be "
            "rated (`N/A_INVALID_IPE`) when population completeness or provenance fails."
        ),
        "",
        "## CCCER Finding Details",
        "",
        "### Condition",
        "",
        cccer["condition"],
        "",
        "### Criteria",
        "",
        cccer["criteria"],
        "",
        "### Cause",
        "",
        cccer["cause"],
        "",
        "### Effect / Potential Effect",
        "",
        cccer["effect"],
        "",
        "### Recommendation",
        "",
        cccer["recommendation"],
        "",
        "## PCAOB AS 2201 Classification",
        "",
        f"- **Assigned Rating**: `{pcaob['rating']}` (`{pcaob['display_label']}`)",
        (
            "- **Scale Reference**: `NO_DEFICIENCY` | `N/A_INVALID_IPE` | "
            "`CONTROL_DEFICIENCY` (`CD`) | `SIGNIFICANT_DEFICIENCY` (`SD`) | "
            "`MATERIAL_WEAKNESS` (`MW`)"
        ),
        "",
        "## Three Lines of Defense (3LoD) Ownership Matrix",
        "",
        "| Defense Line | Designated Owner | Mandate & Accountability |",
        "| :--- | :--- | :--- |",
    ]

    for row in lod:
        lines.append(
            f"| **{row['line_of_defense']}** | `{row['designated_owner']}` | {row['mandate']} |"
        )

    if comp["applicable"]:
        lines.extend(
            [
                "",
                "## Compensating Control Check",
                "",
                "| Attribute | Determination |",
                "| :--- | :--- |",
                f"| **Compensating Control Evaluated** | `{comp['evaluated']}` |",
                f"| **Compensating Control Sufficient** | `{comp['sufficient']}` |",
                f"| **Assessment Verdict** | `{comp['verdict']}` |",
                "",
                comp["assessment"],
            ]
        )

    lines.append("")
    return "\n".join(lines)


def generate_memos(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    crosswalk_path: Path = DEFAULT_CROSSWALK_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> list[Path]:
    """Generate GAO Yellow Book CCCER Markdown and JSON memos for all manifest cases."""
    manifest = load_manifest(manifest_path)
    crosswalk = load_crosswalk(crosswalk_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    written_files: list[Path] = []
    for case_id in ordered_case_ids(manifest):
        entry = manifest[case_id]
        payload = build_memo_payload(entry, crosswalk)

        md_path = output_dir / f"{case_id}_cccer_memo.md"
        json_path = output_dir / f"{case_id}_cccer_memo.json"

        with md_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(render_memo_markdown(payload))
        with json_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(payload, indent=2) + "\n")

        written_files.extend([md_path, json_path])

    return written_files


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for ``python -m memos.generate``."""
    parser = argparse.ArgumentParser(
        description="Generate GAO Yellow Book CCCER memos from traps/manifest.json."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help="Path to traps/manifest.json",
    )
    parser.add_argument(
        "--crosswalk",
        type=Path,
        default=DEFAULT_CROSSWALK_PATH,
        help="Path to crosswalks/itgc_crosswalk.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Output directory for generated CCCER memos",
    )
    args = parser.parse_args(argv)

    written = generate_memos(
        manifest_path=args.manifest,
        crosswalk_path=args.crosswalk,
        output_dir=args.output_dir,
    )
    print(f"Generated {len(written)} memo files in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
