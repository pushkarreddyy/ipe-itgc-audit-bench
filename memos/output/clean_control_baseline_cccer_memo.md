# GAO Yellow Book (GAGAS) CCCER Audit Memo: `clean_control_baseline`

## Memorandum Header

| Field | Value |
| :--- | :--- |
| **Case ID** | `clean_control_baseline` |
| **Control ID** | `ITGC-AC-01` |
| **Domain** | `termination_timeliness` |
| **Title** | Clean Control Baseline — Termination Timeliness |
| **Scope Period** | `2026-Q4` |
| **IPE vs. Control Gate** | **Clean Control Baseline — IPE Verified, Control Operating Effectively** |
| **PCAOB AS 2201 Classification** | **`NO_DEFICIENCY (Control Operating Effectively)`** |

## Evidence Gate Determination (IPE Defect vs. Control Exception)

- **Gate Status**: `CLEAN_PASS`
- **IPE Verdict**: `VALID_IPE` | **Classification**: `CLEAN_PASS`
- **Control Conclusion Permitted**: `True`

Under **PCAOB AS 1105** and **GAO Yellow Book (GAGAS)**, an **IPE Extraction Defect** (`REJECT_IPE`: Evidence Rejected — Re-pull Required, Control Conclusion Blocked) is strictly segregated from a **Control Operating Exception** (`VALID_IPE`: population verified, control design/operating failure observed). Control effectiveness cannot be rated (`N/A_INVALID_IPE`) when population completeness or provenance fails.

## CCCER Finding Details

### Condition

During 2026-Q4 ITGC testing for ITGC-AC-01 (`clean_control_baseline`), management's extraction matched the authoritative `IMMUTABLE_SYSTEM_LOG` population (200/200 records, SHA-256 `checksum_match=True`). Details: Management IPE uses LEFT JOIN and exact UTC bounds (2026-10-01T00:00:00Z to 2026-12-31T23:59:59Z); SHA-256 and EXCEPT diff tie out with 0 termination timeliness exceptions. Zero dropped records and 0 control operating exceptions were identified.

### Criteria

- **GAO Yellow Book (GAGAS)**: Chapters 8 & 9 — Sufficient, appropriate evidence and structured finding elements (Condition, Criteria, Cause, Effect, Recommendation).
- **PCAOB Standards**: PCAOB AS 2201.B24; PCAOB AS 1105.10 — Auditor must test completeness and accuracy of IPE before relying on the population to assess internal control operating effectiveness.
- **NIST SP 800-53 Rev. 5**: AC-2 Account Management; AC-3 Access Enforcement.
- **ISO/IEC 27001:2022 Annex A**: A.5.15 Access control; A.5.18 Access rights.
- **AICPA SOC 2 Trust Services Criteria**: AICPA SOC 2 CC6.1; AICPA SOC 2 CC6.2 (Shared Responsibility Owner: Customer (IAM/IdP & HRIS Workflow)).

### Cause

Root cause code `NONE_BASELINE_VERIFIED`: Automated extraction scripts used exact UTC boundaries, LEFT JOIN completeness preservation, and immutable system logs with SHA-256 verification, while preventive controls operated as designed.

### Effect / Potential Effect

Full audit assurance is achieved over the `2026-Q4` population. No unmitigated ICFR exposure or IPE reliability impairment exists (`NO_DEFICIENCY`).

### Recommendation

No remediation required. Maintain automated immutable log extraction, SHA-256 tie-out verification, and preventive IAM/deprovisioning guardrails for subsequent audit periods.

## PCAOB AS 2201 Classification

- **Assigned Rating**: `NO_DEFICIENCY` (`NO_DEFICIENCY (Control Operating Effectively)`)
- **Scale Reference**: `NO_DEFICIENCY` | `N/A_INVALID_IPE` | `CONTROL_DEFICIENCY` (`CD`) | `SIGNIFICANT_DEFICIENCY` (`SD`) | `MATERIAL_WEAKNESS` (`MW`)

## Three Lines of Defense (3LoD) Ownership Matrix

| Defense Line | Designated Owner | Mandate & Accountability |
| :--- | :--- | :--- |
| **1LOD — Operations Remediation** | `1LOD_OPS_VERIFIED` | Maintain automated extraction pipeline and preventive ITGC controls. |
| **2LOD — Tech Risk Monitoring / Appetite** | `IT Risk & Compliance Governance` | Perform periodic KRI monitoring and annual control framework attestation. |
| **3LOD / External Audit — Independent Re-Test** | `Internal Audit & External ICFR Auditor` | Conclude NO_DEFICIENCY; retain verified IPE and workpaper package. |
