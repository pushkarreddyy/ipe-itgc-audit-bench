# GAO Yellow Book (GAGAS) CCCER Audit Memo: `trap_screenshot_mismatch`

## Memorandum Header

| Field | Value |
| :--- | :--- |
| **Case ID** | `trap_screenshot_mismatch` |
| **Control ID** | `ITGC-OPS-01` |
| **Domain** | `backup_restore_testing` |
| **Title** | IPE Trap — Manual Screenshot / CSV Integrity Mismatch |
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

During 2026-Q4 ITGC testing for ITGC-OPS-01 (`trap_screenshot_mismatch`), management-supplied IPE reported 50 record(s) against an authoritative source count of 620 (variance: -570), with SHA-256 `checksum_match=False` and source type `MANUAL_SCREENSHOT_CSV` (Management provided a partial/cropped manual CSV extract showing 0 failed restores, whereas raw backup_jobs contains failed/unverified restore jobs and fails SHA-256 reconciliation.). A total of 570 record(s) were dropped or omitted from the submitted population (sample IDs: JOB-2026Q4-0051, JOB-2026Q4-0052, JOB-2026Q4-0053, JOB-2026Q4-0054, JOB-2026Q4-0055, JOB-2026Q4-0056, JOB-2026Q4-0057, JOB-2026Q4-0058, JOB-2026Q4-0059, JOB-2026Q4-0060 ...).

### Criteria

- **GAO Yellow Book (GAGAS)**: Chapters 8 & 9 — Sufficient, appropriate evidence and structured finding elements (Condition, Criteria, Cause, Effect, Recommendation).
- **PCAOB Standards**: PCAOB AS 2201.B24; PCAOB AS 1105.10 — Auditor must test completeness and accuracy of IPE before relying on the population to assess internal control operating effectiveness.
- **NIST SP 800-53 Rev. 5**: CP-9 System Backup; CP-10 System Recovery and Reconstitution; AU-9 Protection of Audit Information.
- **ISO/IEC 27001:2022 Annex A**: A.8.13 Information backup; A.8.15 Logging.
- **AICPA SOC 2 Trust Services Criteria**: AICPA SOC 2 A1.2; AICPA SOC 2 CC7.1 (Shared Responsibility Owner: Shared (CSP Managed Snapshots via AICPA SOC 2 Type II; Customer Mandatory Restore Verification CUEC)).

### Cause

Root cause code `MANUAL_SCREENSHOT_CSV_UNVERIFIED`: Management's extraction procedure diverged from authoritative query/provenance standards (non-UTC cutoff truncation, INNER JOIN dropping orphaned service/contractor accounts, stale admin role predicates, or reliance on unverified manual CSV/screenshot exports instead of immutable system logs) without automated row-count and SHA-256 parity checks.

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
