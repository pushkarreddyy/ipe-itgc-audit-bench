# GAO Yellow Book (GAGAS) CCCER Audit Memo: `ctrl_dev_to_prod_sod`

## Memorandum Header

| Field | Value |
| :--- | :--- |
| **Case ID** | `ctrl_dev_to_prod_sod` |
| **Control ID** | `ITGC-CM-01` |
| **Domain** | `change_mgmt_sod` |
| **Title** | Control Exception — Dev-to-Prod Segregation of Duties (SoD) |
| **Scope Period** | `2026-Q4` |
| **IPE vs. Control Gate** | **Control Operating Exception — IPE Verified, Preventive/Detective Control Failure Identified** |
| **PCAOB AS 2201 Classification** | **`SIGNIFICANT_DEFICIENCY (SD)`** |

## Evidence Gate Determination (IPE Defect vs. Control Exception)

- **Gate Status**: `CONTROL_OPERATING_EXCEPTION`
- **IPE Verdict**: `VALID_IPE` | **Classification**: `CONTROL_OPERATING_EXCEPTION`
- **Control Conclusion Permitted**: `True`

Under **PCAOB AS 1105** and **GAO Yellow Book (GAGAS)**, an **IPE Extraction Defect** (`REJECT_IPE`: Evidence Rejected — Re-pull Required, Control Conclusion Blocked) is strictly segregated from a **Control Operating Exception** (`VALID_IPE`: population verified, control design/operating failure observed). Control effectiveness cannot be rated (`N/A_INVALID_IPE`) when population completeness or provenance fails.

## CCCER Finding Details

### Condition

During 2026-Q4 ITGC testing for ITGC-CM-01 (`ctrl_dev_to_prod_sod`), the authoritative IPE extraction tied completely (510/510 records, SHA-256 `checksum_match=True`, source type `IMMUTABLE_SYSTEM_LOG`) (IPE ties out cleanly, exposing PROD deployments with author_id == merged_by or NULL approver_id. Recorded post_deploy_diff_reviewed=true on a subset is detective-only and insufficient to cure the pre-deployment preventive SoD gap.). However, substantive audit testing identified 10 control operating exception(s) (DEP-SOD-01, DEP-SOD-02, DEP-SOD-03, DEP-SOD-04, DEP-SOD-05, DEP-SOD-06, DEP-SOD-07, DEP-SOD-08, DEP-SOD-09, DEP-SOD-10).

### Criteria

- **GAO Yellow Book (GAGAS)**: Chapters 8 & 9 — Sufficient, appropriate evidence and structured finding elements (Condition, Criteria, Cause, Effect, Recommendation).
- **PCAOB Standards**: PCAOB AS 2201.B24; PCAOB AS 2201.62 — Auditor must test completeness and accuracy of IPE before relying on the population to assess internal control operating effectiveness.
- **NIST SP 800-53 Rev. 5**: AC-5 Separation of Duties; CM-3 Configuration Change Control; CM-5 Access Restrictions for Change.
- **ISO/IEC 27001:2022 Annex A**: A.5.3 Segregation of duties; A.8.32 Change management.
- **AICPA SOC 2 Trust Services Criteria**: AICPA SOC 2 CC6.1; AICPA SOC 2 CC8.1 (Shared Responsibility Owner: Customer (CI/CD Branch Protections & Change Ledger); CSP (AICPA SOC 2 Type II Underlying Infra)).

### Cause

Root cause code `PREVENTIVE_DEV_TO_PROD_SOD_BYPASS`: Technical preventive enforcement was absent or bypassed in production workflows (CI/CD lacked enforced SoD checks blocking self-authored/self-merged production deploys, or HRIS-to-IdP deprovisioning and UAR governance failed to revoke and critically review terminated/dormant privileged access within SLA).

### Effect / Potential Effect

Unauthorized or unreviewed production deployments or lingering post-termination privileged access (10 exception instance(s)) expose financial systems to unauthorized code execution, data manipulation, or misstated account balances. Assessed PCAOB AS 2201 classification is `SIGNIFICANT_DEFICIENCY`.

### Recommendation

1. **Remediate Preventive Control Gap**: 1LOD must enforce hard CI/CD branch protections and automated Dev-to-Prod SoD gates (or automated HRIS-to-IdP termination kill-switches and complete UAR re-certification).
2. **Retrospective Forensic & Risk Review**: 2LOD must evaluate blast radius across all exception IDs, confirm risk appetite breach status, and track remediation SLAs.
3. **Independent Re-Test**: 3LOD / External Audit must test a clean remediated population over a sufficient operating period before upgrading the PCAOB AS 2201 classification.

## PCAOB AS 2201 Classification

- **Assigned Rating**: `SIGNIFICANT_DEFICIENCY` (`SIGNIFICANT_DEFICIENCY (SD)`)
- **Scale Reference**: `NO_DEFICIENCY` | `N/A_INVALID_IPE` | `CONTROL_DEFICIENCY` (`CD`) | `SIGNIFICANT_DEFICIENCY` (`SD`) | `MATERIAL_WEAKNESS` (`MW`)

## Three Lines of Defense (3LoD) Ownership Matrix

| Defense Line | Designated Owner | Mandate & Accountability |
| :--- | :--- | :--- |
| **1LOD — Operations Remediation** | `1LOD_REMEDIATE_2LOD_MONITOR_3LOD_RETEST` | Remediate preventive control failure (enforce CI/CD SoD / HRIS-to-IdP revocation and complete UAR remediation for all flagged exception IDs). |
| **2LOD — Tech Risk Monitoring / Appetite** | `IT Risk & Compliance Governance` | Assess PCAOB AS 2201 severity & risk appetite breach; validate design of any claimed compensating controls; govern remediation SLA. |
| **3LOD / External Audit — Independent Re-Test** | `Internal Audit & External ICFR Auditor` | Document Control/Significant Deficiency or Material Weakness; perform independent re-test on post-remediation operating population. |

## Compensating Control Check

| Attribute | Determination |
| :--- | :--- |
| **Compensating Control Evaluated** | `True` |
| **Compensating Control Sufficient** | `False` |
| **Assessment Verdict** | `INSUFFICIENT_FAILS_PREVENTIVE_RIGOR` |

Cited compensating control 'post_deploy_diff_reviewed' (nature=detective_only) covered 6 exception(s) and missed 4 exception(s). Detective post-deployment diff reviews do NOT satisfy pre-deployment preventive Segregation of Duties (SoD) rigor under PCAOB AS 2201. Because unreviewed or self-merged code executes in production prior to any post-deploy diff inspection, an exposure window exists for unauthorized financial logic modification or transaction tampering. Even where `post_deploy_diff_reviewed=true` is recorded on a subset of deployments, partial detective review fails to prevent unauthorized production changes and cannot downgrade the Significant Deficiency classification.
