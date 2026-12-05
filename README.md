# IPE & ITGC Audit Evidence Verification Workbench: Deterministic Completeness Tie-Outs, Workpapers & PCAOB Deficiency Triage

Management-supplied audit extracts (IPE — Information Produced by the Entity) often pass visual checks while silently dropping records via timezone truncation, INNER JOIN filters, or excluded service accounts.
This repo pairs synthetic multi-table ITGC datasets and deterministic DuckDB tie-out assertions (Layer 2) with auditor-ready Workpapers, CCCER Memos, PCAOB AS 2201 triage, and Cloud Shared-Responsibility Crosswalks (Layer 1).
Run pytest to verify all 6 planted IPE/ITGC traps deterministically, then inspect the human-written baselines in manual_baseline/.

## Failure Modes & Global Standards Covered

Note on terminology: **AICPA SOC 2** refers to System and Organization Controls (Trust Services Criteria) attestation reports, not Security Operations Center (SOC) alert monitoring.

| Layer | Scope | Failure Modes / Controls Covered | Standards & Frameworks |
| :--- | :--- | :--- | :--- |
| **Layer 2** (Verification & Data) | Deterministic DuckDB tie-outs, planted IPE traps, control testing, and 49-packet evaluation | `clean_control_baseline`, `trap_utc_cutoff` (timezone cutoff truncation), `trap_inner_join_orphan` (`INNER JOIN` dropping `emp_id IS NULL` service/contractor accounts), `trap_stale_admin_filter` (stale cut-off and excluded `svc_admin` role), `trap_screenshot_mismatch` (count/checksum mismatch vs. manual CSV), `ctrl_dev_to_prod_sod` (developer-to-prod SoD), `ctrl_post_term_and_uar` (post-termination access & UAR gaps) | PCAOB AS 2201, SOX Section 404, ISACA ITGC |
| **Layer 1** (Audit Artifacts) | Tie-out workpapers, CCCER deficiency memos, PCAOB severity triage, and cloud/framework crosswalks | Evidence sufficiency (`VALID_IPE` / `REJECT_IPE`), operating effectiveness (`CLEAN_PASS` / `IPE_EXTRACTION_DEFECT` / `CONTROL_OPERATING_EXCEPTION`), deficiency classification (`SIGNIFICANT_DEFICIENCY` / `MATERIAL_WEAKNESS`), 3LoD accountability, IaaS/PaaS/SaaS boundaries | **AICPA SOC 2** (Trust Services Criteria), PCAOB AS 2201, ISO/IEC 27001, NIST SP 800-53, GAO Yellow Book (GAGAS), IIA Three Lines Model (3LoD) |

### Architecture & Three-Gate Verification Flow

```mermaid
flowchart TD
    A["Management IPE Submission (SQL Query or Manual CSV)"] --> B["Gate 1: DuckDB EXCEPT Diff and Sorted SHA-256 Tie-Out"]
    B -->|Mismatch or Truncated| C["REJECT_IPE: IPE_EXTRACTION_DEFECT"]
    C --> D["PCAOB Rating: N/A_INVALID_IPE (1LOD Re-Pull Required)"]
    B -->|Count and Hash Match| E["VALID_IPE: Proceed to Substantive Control Test"]
    E --> F{"Control Operating Exceptions Found?"}
    F -->|Zero Exceptions| G["CLEAN_PASS: NO_DEFICIENCY"]
    F -->|Exceptions Detected| H["Gate 2 & 3: Compensating Control Check + PCAOB AS 2201"]
    H --> I["CD / SIGNIFICANT_DEFICIENCY / MATERIAL_WEAKNESS (3LoD Routing)"]
    D --> J["Layer 1 Artifacts: Workpaper + GAO CCCER Memo + Cloud Crosswalk"]
    G --> J
    I --> J
```

### Synthetic DuckDB Schema (`db/itgc_audit.duckdb`)

The benchmark database seeds 8 relational tables: `hr_terminations`, `iam_accounts`, `uar_campaigns`, `sso_auth_logs`, `git_commits`, `pr_approvals`, `prod_deployments`, and `backup_jobs`.

## Quickstart (3-Command Reproduction)

```bash
pip install -r requirements.txt
python db/seed.py && python -m traps.engine
pytest
```

## Repository Map

### Layer 1: Audit Workpapers, Memos & Crosswalks

- [manual_baseline/](manual_baseline/) — Human-written reference workpapers and CCCER deficiency memos
- [workpapers/output/](workpapers/output/) — Generated tie-out workpapers (sample: [trap_utc_cutoff_workpaper.md](workpapers/output/trap_utc_cutoff_workpaper.md))
- [memos/output/](memos/output/) — Generated CCCER (`Condition`, `Criteria`, `Cause`, `Effect`, `Recommendation`) deficiency memos (sample: [ctrl_dev_to_prod_sod_cccer_memo.md](memos/output/ctrl_dev_to_prod_sod_cccer_memo.md))
- [crosswalks/cloud_shared_responsibility.md](crosswalks/cloud_shared_responsibility.md) — Cloud shared-responsibility matrix across IaaS, PaaS, and SaaS boundaries
- [crosswalks/itgc_crosswalk.csv](crosswalks/itgc_crosswalk.csv) — Control mapping across PCAOB AS 2201, **AICPA SOC 2**, ISO/IEC 27001, and NIST SP 800-53 Rev. 5

### Layer 2: Synthetic Data, Trap Engine, Evaluation & Tests

- [db/](db/) — Deterministic synthetic dataset generator (`db/seed.py`) and DuckDB store (`db/itgc_audit.duckdb`)
- [traps/](traps/) — Benchmark manifest (`traps/manifest.json`) and deterministic tie-out engine (`traps/engine.py`)
- [eval/](eval/) — Balanced 49-packet evaluation builder (`eval/build_packets.py`) and FCAR/FRR scorer (`eval/score.py`)
- [tests/](tests/) — Automated `pytest` verification suite covering database integrity, all 7 trap/control cases, mutation boundary checks, Layer 1 artifacts, and evaluation scoring
- [scripts/verify_repo.py](scripts/verify_repo.py) — Zero-dependency determinism, markdown link integrity, CLI fail-closed guard, and hygiene verifier
- [CONTRIBUTING.md](CONTRIBUTING.md) & [LICENSE](LICENSE) — Verification checklist, human-baseline review rules, and MIT license

### Bug-Checking & Quality Verification

```bash
ruff check .
pytest -v
python scripts/verify_repo.py
```

## Limitations & Non-Goals

- **Synthetic Schemas Only**: All tables and audit extracts are synthetic relational datasets in DuckDB; this repository does not connect to live SAP, Workday, Okta, GitHub, or cloud provider production APIs.
- **Human-in-the-Loop (HITL) Decision Support**: Deterministic checks and generated workpapers/memos are designed to support Human-in-the-Loop (HITL) audit workflows and do not replace licensed CPA, CISA, or PCAOB auditor judgment.
- **No SOC Alert Triage or Vulnerability Scanning**: This workbench focuses strictly on ITGC audit evidence completeness/accuracy (IPE) and control testing; it explicitly excludes Security Operations Center (SOC) alert triage, SIEM correlation, and CVE vulnerability scanning.
