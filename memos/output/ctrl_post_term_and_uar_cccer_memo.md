# GAO Yellow Book (GAGAS) CCCER Audit Memo: `ctrl_post_term_and_uar`

## Memorandum Header

| Field | Value |
| :--- | :--- |
| **Case ID** | `ctrl_post_term_and_uar` |
| **Control ID** | `ITGC-AC-05` |
| **Domain** | `post_term_login_and_uar` |
| **Title** | Control Exception — Post-Termination Privileged Logins & UAR |
| **Scope Period** | `2026-Q4` |
| **IPE vs. Control Gate** | **Control Operating Exception — IPE Verified, Preventive/Detective Control Failure Identified** |
| **PCAOB AS 2201 Classification** | **`MATERIAL_WEAKNESS (MW)`** |

## Evidence Gate Determination (IPE Defect vs. Control Exception)

- **Gate Status**: `CONTROL_OPERATING_EXCEPTION`
- **IPE Verdict**: `VALID_IPE` | **Classification**: `CONTROL_OPERATING_EXCEPTION`
- **Control Conclusion Permitted**: `True`

Under **PCAOB AS 1105** and **GAO Yellow Book (GAGAS)**, an **IPE Extraction Defect** (`REJECT_IPE`: Evidence Rejected — Re-pull Required, Control Conclusion Blocked) is strictly segregated from a **Control Operating Exception** (`VALID_IPE`: population verified, control design/operating failure observed). Control effectiveness cannot be rated (`N/A_INVALID_IPE`) when population completeness or provenance fails.

## CCCER Finding Details

### Condition

During 2026-Q4 ITGC testing for ITGC-AC-05 (`ctrl_post_term_and_uar`), the authoritative IPE extraction tied completely (200/200 records, SHA-256 `checksum_match=True`, source type `IMMUTABLE_SYSTEM_LOG`). Details: IPE ties out cleanly, exposing active privileged SSO logins >24h post-termination and bulk-approved dormant privileged UAR rows; periodic UAR review failed as a compensating control. Substantive audit testing identified 27 control operating exception(s) (AUTH-PT-01-02, AUTH-PT-01-06, AUTH-PT-01-12, AUTH-PT-02-02, AUTH-PT-02-06, AUTH-PT-02-12, AUTH-PT-03-02, AUTH-PT-03-06, AUTH-PT-03-12, AUTH-PT-04-02 ...). Breakdown: post_term_privileged_logins=15, bulk_approved_dormant_uar=12.

### Criteria

- **GAO Yellow Book (GAGAS)**: Chapters 8 & 9 — Sufficient, appropriate evidence and structured finding elements (Condition, Criteria, Cause, Effect, Recommendation).
- **PCAOB Standards**: PCAOB AS 2201.42; PCAOB AS 2201.62 — Auditor must test completeness and accuracy of IPE before relying on the population to assess internal control operating effectiveness.
- **NIST SP 800-53 Rev. 5**: AC-2(3) Disable Accounts; AC-2(j) Account Review; PS-4 Personnel Termination.
- **ISO/IEC 27001:2022 Annex A**: A.5.18 Access rights; A.6.5 Responsibilities after termination; A.8.15 Logging.
- **AICPA SOC 2 Trust Services Criteria**: AICPA SOC 2 CC6.2; AICPA SOC 2 CC6.3 (Shared Responsibility Owner: Customer (HRIS-to-IdP Deprovisioning, SSO Logs & UAR Owners)).

### Cause

Root cause code `POST_TERM_ACCESS_AND_BULK_DORMANT_UAR`: Automated HRIS-to-IdP deprovisioning failed to revoke privileged SSO sessions within 24 hours of termination, while quarterly UAR reviewers bulk-approved dormant privileged entitlements without utilization checks.

### Effect / Potential Effect

Active post-termination privileged authentication and bulk-approved dormant privileged accounts (27 exception instance(s)) allow terminated insiders or unmonitored identities to modify sensitive financial systems, warranting a `MATERIAL_WEAKNESS` rating.

### Recommendation

1. **Revoke Active Post-Term Sessions & Dormant Privileges**: 1LOD must immediately disable all flagged privileged accounts, revoke active SSO refresh tokens, and enforce automated HRIS-to-IdP kill-switches within 24 hours of `term_ts_utc`.
2. **Enforce UAR Activity Evidence & Forensic Review**: 2LOD must investigate all post-termination SSO logins, outlaw bulk one-click UAR approvals, and escalate the Material Weakness under governance SLA.
3. **Independent Re-Test**: 3LOD / External Audit must independently verify post-remediation termination logs and re-certified privileged UAR records prior to reliance.

## PCAOB AS 2201 Classification

- **Assigned Rating**: `MATERIAL_WEAKNESS` (`MATERIAL_WEAKNESS (MW)`)
- **Scale Reference**: `NO_DEFICIENCY` | `N/A_INVALID_IPE` | `CONTROL_DEFICIENCY` (`CD`) | `SIGNIFICANT_DEFICIENCY` (`SD`) | `MATERIAL_WEAKNESS` (`MW`)

## Three Lines of Defense (3LoD) Ownership Matrix

| Defense Line | Designated Owner | Mandate & Accountability |
| :--- | :--- | :--- |
| **1LOD — Operations Remediation** | `1LOD_REMEDIATE_2LOD_ESCALATE_3LOD_RETEST` | Remediate preventive control failure (enforce CI/CD SoD / HRIS-to-IdP revocation and complete UAR remediation for all flagged exception IDs). |
| **2LOD — Tech Risk Monitoring / Appetite** | `IT Risk & Compliance Governance` | Assess PCAOB AS 2201 severity & risk appetite breach; validate design of any claimed compensating controls; govern remediation SLA. |
| **3LOD / External Audit — Independent Re-Test** | `Internal Audit & External ICFR Auditor` | Document Control/Significant Deficiency or Material Weakness; perform independent re-test on post-remediation operating population. |

## Compensating Control Check

| Attribute | Determination |
| :--- | :--- |
| **Compensating Control Evaluated** | `True` |
| **Compensating Control Sufficient** | `False` |
| **Assessment Verdict** | `INSUFFICIENT_FAILS_PREVENTIVE_RIGOR` |

Periodic User Access Reviews (UARs) and retrospective log reviews fail as compensating controls for active post-termination privileged logins: they do not prevent unauthorized authentication during the post-termination window, and bulk rubber-stamped approvals on dormant privileged accounts demonstrate the UAR itself failed to operate with sufficient precision.
