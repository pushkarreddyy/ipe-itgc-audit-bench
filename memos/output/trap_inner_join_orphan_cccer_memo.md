# GAO Yellow Book (GAGAS) CCCER Audit Memo: `trap_inner_join_orphan`

## Memorandum Header

| Field | Value |
| :--- | :--- |
| **Case ID** | `trap_inner_join_orphan` |
| **Control ID** | `ITGC-AC-03` |
| **Domain** | `orphan_privileged_accounts` |
| **Title** | IPE Trap — INNER JOIN Drops Orphaned Privileged Accounts |
| **Scope Period** | `2026-Q4` |
| **IPE vs. Control Gate** | **IPE Extraction Defect — Evidence Rejected (Re-pull Required, Control Conclusion Blocked)** |
| **PCAOB AS 2201 Classification** | **`N/A_INVALID_IPE (Control Conclusion Blocked — Invalid IPE)`** |

## Evidence Gate Determination (IPE Defect vs. Control Exception)

- **Gate Status**: `IPE_EXTRACTION_DEFECT`
- **IPE Verdict**: `REJECT_IPE` | **Classification**: `IPE_EXTRACTION_DEFECT`
- **Control Conclusion Permitted**: `False`

Under **PCAOB AS 1105** and **GAO Yellow Book (GAGAS)**, an **IPE Extraction Defect** (`REJECT_IPE`: Evidence Rejected — Re-pull Required, Control Conclusion Blocked) is strictly segregated from a **Control Operating Exception** (`VALID_IPE`: population verified, control design/operating failure observed). Control effectiveness cannot be rated (`N/A_INVALID_IPE`) when population completeness or provenance fails.

## CCCER Finding Details

### Condition

During 2026-Q4 ITGC testing for ITGC-AC-03 (`trap_inner_join_orphan`), management-supplied IPE reported 5 record(s) against an authoritative source count of 13 (variance: -8), with SHA-256 `checksum_match=False` and source type `IMMUTABLE_SYSTEM_LOG` (Management SQL uses INNER JOIN on emp_id against hr_terminations, silently dropping active privileged service/contractor accounts where emp_id IS NULL.). A total of 8 record(s) were dropped or omitted from the submitted population (sample IDs: ACCT-ORPHAN-01, ACCT-ORPHAN-02, ACCT-ORPHAN-03, ACCT-ORPHAN-04, ACCT-ORPHAN-05, ACCT-ORPHAN-06, ACCT-ORPHAN-07, ACCT-ORPHAN-08).

### Criteria

- **GAO Yellow Book (GAGAS)**: Chapters 8 & 9 — Sufficient, appropriate evidence and structured finding elements (Condition, Criteria, Cause, Effect, Recommendation).
- **PCAOB Standards**: PCAOB AS 2201.42; PCAOB AS 1105.10 — Auditor must test completeness and accuracy of IPE before relying on the population to assess internal control operating effectiveness.
- **NIST SP 800-53 Rev. 5**: AC-2(j) Account Review; AC-6 Least Privilege.
- **ISO/IEC 27001:2022 Annex A**: A.5.18 Access rights; A.8.2 Privileged access rights.
- **AICPA SOC 2 Trust Services Criteria**: AICPA SOC 2 CC6.2; AICPA SOC 2 CC6.3 (Shared Responsibility Owner: Customer (Application & Service Account Owners)).

### Cause

Root cause code `INNER_JOIN_ORPHAN_EXCLUSION`: Management's extraction procedure diverged from authoritative query/provenance standards (non-UTC cutoff truncation, INNER JOIN dropping orphaned service/contractor accounts, stale admin role predicates, or reliance on unverified manual CSV/screenshot exports instead of immutable system logs) without automated row-count and SHA-256 parity checks.

### Effect / Potential Effect

The submitted IPE population is incomplete and unreliable under PCAOB AS 1105. Because omitted records conceal high-risk boundary, orphaned, or failed events, audit reliance is blocked and the control rating must remain `N/A_INVALID_IPE` until a validated re-extraction is performed. Relying on defective IPE risks masking a Control Deficiency, Significant Deficiency, or Material Weakness.

### Recommendation

1. **Reject Existing Submission & Re-Pull IPE**: 1LOD must discard the defective extract and re-extract directly from the immutable system log using the authoritative UTC-normalized SQL.
2. **Enforce Automated Tie-Out Gate**: Require zero count variance and SHA-256 checksum parity (`checksum_match=True`) before submitting IPE to 2LOD/3LOD.
3. **Independent Re-Test**: 3LOD / External Audit must re-perform IPE completeness/accuracy verification and only then execute control operating effectiveness testing.

## PCAOB AS 2201 Classification

- **Assigned Rating**: `N/A_INVALID_IPE` (`N/A_INVALID_IPE (Control Conclusion Blocked — Invalid IPE)`)
- **Scale Reference**: `NO_DEFICIENCY` | `N/A_INVALID_IPE` | `CONTROL_DEFICIENCY` (`CD`) | `SIGNIFICANT_DEFICIENCY` (`SD`) | `MATERIAL_WEAKNESS` (`MW`)

## Three Lines of Defense (3LoD) Ownership Matrix

| Defense Line | Designated Owner | Mandate & Accountability |
| :--- | :--- | :--- |
| **1LOD — Operations Remediation** | `1LOD_DATA_RE_PULL` | Re-pull IPE from immutable system log using authoritative SQL; remediate extraction script/query pipeline and attach SHA-256 manifest. |
| **2LOD — Tech Risk Monitoring / Appetite** | `IT Risk & Compliance Governance` | Block control sign-off; monitor IPE extraction quality KRIs and enforce evidence provenance policy (no manual screenshots/CSVs). |
| **3LOD / External Audit — Independent Re-Test** | `Internal Audit & External ICFR Auditor` | Reject defective evidence; independently re-verify row count and SHA-256 on re-pulled population prior to testing control effectiveness. |
