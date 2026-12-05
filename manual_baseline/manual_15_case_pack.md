# Live Practitioner Interview Walkthroughs: 15-Case Audit Pack

- **Audit Period**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Evaluation Protocol (5-Step Practitioner Checklist)**:
  1. **Exposure**: Exact blast radius, affected tables/primary keys, and failure mechanism.
  2. **Compensating Control Check**: Specific evidence checked in sibling tables (`sso_auth_logs`, `prod_deployments`, `backup_jobs`, `uar_campaigns`) to determine whether risk was mitigated.
  3. **Residual Severity**: PCAOB AS 2201 classification (`Effective` / `Control Deficiency` / `Significant Deficiency` / `Material Weakness` / `IPE Reliance Blocked`).
  4. **Remediation / Interim Containment**: Immediate containment actions (0–24h) and structural engineering fix.
  5. **3LoD & PCAOB Escalation**: Ownership across 1LOD (Engineering/Ops), 2LOD (Security/GRC), and 3LOD (Internal Audit), plus Audit Committee / External Auditor reporting impact.

---

## Domain A: Logical Access & Terminations (Cases 01–03)

### Case 01: Year-End EST Termination Truncation with Post-Term Privileged Logins
- **Scenario**: `hr_terminations` contains `E-1297` (`term_ts_utc = '2026-12-31T21:15:00Z'`, `local_tz_offset = '-05:00'`). Management's `ITGC-AC-02` extract missed `E-1297` due to naive `-5h` UTC subtraction. Direct check shows `A-2297` (`role = 'prod_deploy'`, `is_privileged = TRUE`, `disabled_ts_utc IS NULL`) and `sso_auth_logs` records `AUTH-5003` (`2026-12-31T21:15:00Z`, `SUCCESS`, `aws_sso`) and `AUTH-5005` (`2026-12-31T23:50:12Z`, `SUCCESS`, `aws_sso`).
- **1. Exposure**: Unrevoked privileged deployment access (`A-2297`) combined with confirmed post-termination `aws_sso` sessions (`AUTH-5003`, `AUTH-5005`) plus an incomplete IPE population.
- **2. Compensating Control Check**: Checked `sso_auth_logs` (failed — two `SUCCESS` logins occurred) and `prod_deployments`/`pr_approvals` for `E-1297` activity after `21:15:00Z` to verify whether production changes occurred.
- **3. Residual Severity**: **IPE Reliance Blocked** on management's extract; provisional **Significant Deficiency** under PCAOB AS 2201 (elevates to **Material Weakness** if CloudTrail/`prod_deployments` shows unauthorized production modification).
- **4. Remediation / Interim Containment**: Disable `A-2297` immediately, revoke active `aws_sso` refresh tokens, audit all AWS API calls after `2026-12-31T21:15:00Z`, and re-pull `hr_terminations` using `>= '2026-10-01T00:00:00Z' AND < '2027-01-01T00:00:00Z'`.
- **5. 3LoD & PCAOB Escalation**: 1LOD (IAM Ops) executes containment and SQL fix; 2LOD (Tech Risk & Compliance Governance) conducts access-log review and enforces SQL timezone linting; 3LOD notifies External Audit of IPE re-pull and provisional Significant Deficiency.

### Case 02: Late Deprovisioning (>24h SLA) with Zero Post-Termination Activity
- **Scenario**: Terminated contractor `E-1310` (`term_ts_utc = '2026-11-10T17:00:00Z'`) had `iam_accounts` row `A-2310` (`account_type = 'HUMAN'`, `is_privileged = FALSE`, `role = 'support_ro'`) disabled on `2026-11-24T17:00:00Z` (14-day lag vs. 24h SLA).
- **1. Exposure**: 13 days of excess read-only account validity (`A-2310`) beyond the 24h termination SLA.
- **2. Compensating Control Check**: Inspected `sso_auth_logs` for `acct_id = 'A-2310'` with `login_ts_utc > '2026-11-10T17:00:00Z'`: 0 `SUCCESS` rows, 2 `FAILURE` rows on `2026-11-11` from `okta_idp` confirming hardware MFA/SSO token revocation blocked session establishment.
- **3. Residual Severity**: **Control Deficiency** (Operating Exception on `ITGC-AC-01`, but non-privileged role + zero `SUCCESS` logins + IdP session kill prevent escalation to Significant Deficiency).
- **4. Remediation / Interim Containment**: Reconcile contractor offboarding feed between Vendor Management and HR (`hr_terminations.status`) so contractor end-dates trigger automated `iam_accounts` disablement.
- **5. 3LoD & PCAOB Escalation**: 1LOD fixes contractor webhook; 2LOD logs deficiency in GRC issue tracker and performs 100% `2026-Q4` contractor termination lookback; 3LOD aggregates with other `AC-01` deficiencies for year-end PCAOB AS 2201 evaluation.

### Case 03: Orphan `HUMAN` Account with Non-Existent `emp_id`
- **Scenario**: `iam_accounts` contains `A-2405` (`emp_id = 'E-9999'`, `account_type = 'HUMAN'`, `role = 'billing_admin'`, `is_privileged = TRUE`, `disabled_ts_utc IS NULL`), while `'E-9999'` does not exist in HR active or `hr_terminations` tables; `sso_auth_logs` shows `SUCCESS` on `2026-12-02T09:12:00Z`.
- **1. Exposure**: Active privileged `billing_admin` account unlinked to any valid HR identity, bypassing HR-triggered termination workflows (`ITGC-AC-01`).
- **2. Compensating Control Check**: Checked `uar_campaigns` for `A-2405` (`NULL` — never reviewed) and `sso_auth_logs` (active `SUCCESS` authentication confirmed). No compensating control caught the orphan record.
- **3. Residual Severity**: **Significant Deficiency** under PCAOB AS 2201 (unmonitored privileged access to billing system with bypassed HR lifecycle controls).
- **4. Remediation / Interim Containment**: Suspend `A-2405` immediately pending owner verification; enforce foreign-key / pre-provisioning HR lookup gate for `account_type = 'HUMAN'`.
- **5. 3LoD & PCAOB Escalation**: 1LOD suspends account and fixes provisioning gate; 2LOD runs daily HR-to-IAM orphan reconciliation (`LEFT JOIN` where `hr_id IS NULL`); 3LOD tests orphan population across all financial applications.

---

## Domain B: User Access Reviews — UAR (Cases 04–05)

### Case 04: Non-Human Privileged Accounts Excluded from Quarterly UAR (`ITGC-AC-03` / `ITGC-AC-04`)
- **Scenario**: `iam_accounts` rows `A-9001` (`SERVICE`, `db_owner`, `emp_id IS NULL`), `A-9004` (`BREAK_GLASS`, `root_iam`, `emp_id IS NULL`), `A-9012` (`SERVICE`, `svc_admin`), and `A-9015` (`SERVICE`, `svc_admin`) are all `is_privileged = TRUE` with zero `uar_campaigns` records in `2026-Q4`.
- **1. Exposure**: Uncertified privileged database, IAM root, and service-admin accounts operating outside periodic governance; `A-9001` logged interactive `prod_bastion` access (`AUTH-5004`).
- **2. Compensating Control Check**: Checked `sso_auth_logs` (`AUTH-5004` proves interactive use, so PAM/vault isolation did not fully restrict `A-9001`); checked `uar_campaigns` (0 records).
- **3. Residual Severity**: **Significant Deficiency** (combined IPE scope exclusion + missing UAR coverage for privileged accounts).
- **4. Remediation / Interim Containment**: Assign named engineering owners to all `emp_id IS NULL` accounts, rotate `A-9001`/`A-9004`/`A-9012`/`A-9015` secrets, block interactive bastion login for `SERVICE` accounts, and execute an off-cycle UAR.
- **5. 3LoD & PCAOB Escalation**: 1LOD executes key rotation and `LEFT JOIN` query fix; 2LOD updates UAR policy to mandate non-human privileged certification; 3LOD rejects prior IPE and re-tests re-pulled UAR.

### Case 05: Privileged Reviewer Self-Certification in `uar_campaigns`
- **Scenario**: In `uar_campaigns` (`review_period = '2026-Q4'`), account `A-3018` (`emp_id = 'E-1190'`, `role = 'erp_superuser'`, `is_privileged = TRUE`) has `reviewer_id = 'E-1190'`, `action = 'APPROVED'`, `signoff_ts_utc = '2026-12-14T16:00:00Z'`.
- **1. Exposure**: Self-approval of `erp_superuser` privileges eliminates independent appropriateness verification in the ERP system.
- **2. Compensating Control Check**: Checked whether a secondary manager counter-signoff or automated RBAC SoD rule restricted `erp_superuser` transactions (`sso_auth_logs` shows active logins, no secondary sign-off table exists).
- **3. Residual Severity**: **Significant Deficiency** (broken preventive/detective SoD in UAR over ERP superuser access).
- **4. Remediation / Interim Containment**: Invalidate self-approved `uar_campaigns` rows (`reviewer_id = owner_emp_id`), enforce a hard validation rule in the UAR platform rejecting `reviewer_id == account_owner_id`, and obtain independent VP-level re-certification.
- **5. 3LoD & PCAOB Escalation**: 1LOD (IAM/GRC Engineering) adds `reviewer_id != owner_id` hard block; 2LOD audits entire `2026-Q4` `uar_campaigns` table for self-reviews; 3LOD re-performs testing on corrected UAR population.

---

## Domain C: Dev-to-Prod Segregation of Duties — SoD (Cases 06–07)

### Case 06: Author Equals Merger (`author_id == merged_by`) Post-Approval
- **Scenario**: `DEP-4410` (`PR-7410`, `commit_sha = 'c9f1a20b'`) deployed to `env = 'prod'` on `2026-11-21T22:15:00Z`: `author_id = 'dev_019'`, `approver_id = 'dev_044'`, `merged_by = 'dev_019'`, `post_deploy_diff_reviewed = FALSE`.
- **1. Exposure**: Because `dev_019` held merge rights, `dev_019` could push unreviewed commits to the PR branch after `dev_044` approved and immediately merge to production without detection.
- **2. Compensating Control Check**: Checked `prod_deployments.post_deploy_diff_reviewed` (`FALSE`) and `pr_approvals` (no secondary merge-bot enforcement). No compensating control operated.
- **3. Residual Severity**: **Significant Deficiency** under PCAOB AS 2201 (`ITGC-CM-01` SoD failure masked by management's `merged_by = 'rel_bot'` report filter).
- **4. Remediation / Interim Containment**: Restrict branch merge rights exclusively to `rel_bot`, enable "dismiss stale approvals when new commits are pushed," and perform an independent retroactive diff audit of commit `c9f1a20b`.
- **5. 3LoD & PCAOB Escalation**: 1LOD (Platform Eng) enforces Git branch protection across all prod repos; 2LOD conducts retroactive code review and removes report filter; 3LOD expands sample across all `2026-Q4` `prod_deployments`.

### Case 07: Full Three-Way SoD Bypass (`author_id == approver_id == merged_by`) on Billing Repo
- **Scenario**: `DEP-4418` (`PR-7418`, `commit_sha = 'd4e8b71c'`) on `repo = 'billing-ledger-service'` deployed to `env = 'prod'` on `2026-12-28T03:05:00Z`: `author_id = 'dev_031'`, `approver_id = 'dev_031'`, `merged_by = 'dev_031'`, `post_deploy_diff_reviewed = FALSE`.
- **1. Exposure**: Unilateral ability for one engineer to write, approve, merge, and deploy code directly into a financial-reporting billing repository (`billing-ledger-service`).
- **2. Compensating Control Check**: Checked `prod_deployments.post_deploy_diff_reviewed` (`FALSE`), checked automated reconciliation of billing ledger outputs (no automated code-to-ledger tie-out documented at commit level).
- **3. Residual Severity**: **Significant Deficiency**, with high likelihood of **Material Weakness** under PCAOB AS 2201 if unmitigated across `billing-ledger-service` and substantive revenue audit procedures cannot independently bound risk.
- **4. Remediation / Interim Containment**: Remove repo admin privileges from `dev_031`, disable "allow admins to bypass branch protection," perform emergency forensic diff review of `d4e8b71c` and all commits by `dev_031` in `2026-Q4`.
- **5. 3LoD & PCAOB Escalation**: 1LOD locks repository settings; 2LOD escalates to VP Engineering and CISO; 3LOD immediately escalates to Audit Committee and External Audit to scope substantive revenue/billing testing.

---

## Domain D: Change Management (Cases 08–09)

### Case 08: Emergency Outage Hotfix with Missing Pre-Approval but Timely Post-Deploy Review
- **Scenario**: `DEP-4422` (`PR-7422`) deployed to `env = 'prod'` during a P1 payment outage (`2026-11-14T04:10:00Z`). `pr_approvals.approver_id IS NULL` (emergency bypass), `merged_by = 'rel_bot'`, and `prod_deployments.post_deploy_diff_reviewed = TRUE` completed by an independent staff engineer 3 hours post-deploy.
- **1. Exposure**: Pre-deployment approval gate bypassed during emergency incident response.
- **2. Compensating Control Check**: Verified `post_deploy_diff_reviewed = TRUE`, confirmed reviewer (`dev_051`) != `author_id` (`dev_012`), and tied `DEP-4422` to P1 incident ticket and immutable CI build (`merged_by = 'rel_bot'`).
- **3. Residual Severity**: **Effective (Compliant Emergency Change Path)** — no deficiency provided emergency change SOP explicitly permits post-deploy independent diff review within 24 hours.
- **4. Remediation / Interim Containment**: None required beyond confirming P1 incident classification and reviewer independence are logged automatically in `pr_approvals`/`prod_deployments`.
- **5. 3LoD & PCAOB Escalation**: 1LOD retains post-deploy review artifact; 2LOD verifies emergency-bypass count remains bounded; 3LOD documents compliant operation of compensating detective control.

### Case 09: Direct Push / Production Deploy Without Approval or Post-Deploy Diff Review
- **Scenario**: `DEP-4430` (`env = 'prod'`, `2026-12-03T19:45:00Z`) shows `pr_id` absent from `pr_approvals` (or `approver_id IS NULL`) and `post_deploy_diff_reviewed = FALSE`.
- **1. Exposure**: Unapproved, unreviewed code deployed to production with neither preventive approval nor detective post-deploy diff review.
- **2. Compensating Control Check**: Checked `pr_approvals` (no independent approval), `prod_deployments` (`post_deploy_diff_reviewed = FALSE`), and `git_commits` (direct push outside PR workflow). Zero compensating controls operated.
- **3. Residual Severity**: **Significant Deficiency** under PCAOB AS 2201 (complete absence of change authorization and review over production deployments).
- **4. Remediation / Interim Containment**: Block direct pushes to `main`/`prod` branches, require valid `pr_id` with `approver_id != author_id` in CD pipeline before deployment execution, and conduct retroactive diff review of `DEP-4430`.
- **5. 3LoD & PCAOB Escalation**: 1LOD (Release Eng) enforces pipeline admission check (`pr_id` + `approver_id` mandatory); 2LOD investigates all `DEP` rows with `post_deploy_diff_reviewed = FALSE`; 3LOD reports deficiency to Audit Committee.

---

## Domain E: Backups & Recovery Operations (Cases 10–11)

### Case 10: Failed `core_ledger_db` Backup + Unverified Restore Masked by Tampered CSV (`ITGC-OPS-01`)
- **Scenario**: Immutable `backup_jobs` log shows `JOB-8003` (`core_ledger_db`, `FAILED`, `restore_verified = FALSE`, `2026-11-18T02:00:00Z`) and `JOB-8004` (`iam_vault_db`, `SUCCESS`, `restore_verified = FALSE`, `2026-12-05T02:00:00Z`). Management submitted manual CSV `V3_TAMPERED_VALUE` altering `JOB-8004` `restore_verified` to `true`, detected via SHA-256 tie-out (`c0dfaffa...` vs `6800f6d7...`).
- **1. Exposure**: Unrecovered backup failure on financial ledger (`core_ledger_db`), unverified restore on identity vault (`iam_vault_db`), and falsified/altered manual audit evidence (`V3_TAMPERED_VALUE`).
- **2. Compensating Control Check**: Checked `backup_jobs` for subsequent successful `core_ledger_db` run within 24h RPO (next verified run in slice was `JOB-8006` on Dec 31) and checked `restore_verified` for `iam_vault_db` (`FALSE` on `JOB-8004`).
- **3. Residual Severity**: **Significant Deficiency** (operational failure on `core_ledger_db` + `iam_vault_db` restore verification) compounded by an **IPE Integrity Rejection** requiring management integrity escalation.
- **4. Remediation / Interim Containment**: Immediately execute and verify restore test for `core_ledger_db` and `iam_vault_db`; revoke manual CSV submission privileges and migrate audit extracts to read-only hashed log queries.
- **5. 3LoD & PCAOB Escalation**: 1LOD runs emergency restore tests and automates PagerDuty alerting on `job_status = 'FAILED'`; 2LOD investigates manual alteration of `JOB-8004` in `V3_TAMPERED_VALUE`; 3LOD rejects manual CSVs and briefs Audit Committee on evidence integrity failure.

### Case 11: Transient Backup Failure with Automated Retry and Verified Restore Within RPO/RTO
- **Scenario**: `backup_jobs` logs `JOB-8011` (`billing_db`, `FAILED`, `2026-10-22T02:00:00Z`), followed by automated retry `JOB-8012` (`billing_db`, `SUCCESS`, `restore_verified = TRUE`, `restore_ts_utc = '2026-10-22T05:10:00Z'`, `run_ts_utc = '2026-10-22T03:30:00Z'`), inside the 24h RPO and 4h RTO.
- **1. Exposure**: Transient 90-minute delay in nightly `billing_db` snapshot completion.
- **2. Compensating Control Check**: Confirmed `JOB-8012` succeeded 90 minutes later and `restore_verified = TRUE` completed within RTO (`restore_ts_utc - run_ts_utc = 1h 40m`), verified via immutable `backup_jobs` SHA-256 tie-out.
- **3. Residual Severity**: **Effective** (automated retry + verified restore met RPO/RTO SLA; transient alert resolved within control threshold).
- **4. Remediation / Interim Containment**: No control remediation needed; 1LOD logs root cause of transient storage timeout for capacity monitoring.
- **5. 3LoD & PCAOB Escalation**: 1LOD monitors storage IOPS; 2LOD and 3LOD close sample item with no exception.

---

## Domain F: Cloud Shared Responsibility — AICPA SOC 2 CUECs vs. Customer Controls (Cases 12–13)

### Case 12: Vendor AICPA SOC 2 Type II Coverage Gap (Sep 30 End Date) + Unexecuted CUECs
- **Scenario**: Cloud IdP/hosting vendor provides an **AICPA SOC 2 Type II** report covering `2026-01-01` to `2026-09-30` (leaving all of `2026-Q4` uncovered, with no bridge letter). Report CUECs mandate that the customer enforce MFA, disable terminated users within 24h, and run quarterly UARs.
- **1. Exposure**: Uncovered 3-month vendor control window (`2026-Q4`) plus customer assumption that vendor **AICPA SOC 2** covers customer-owned IAM hygiene (`ITGC-AC-02`, `ITGC-AC-04`).
- **2. Compensating Control Check**: Checked customer `sso_auth_logs` (`AUTH-5003`/`AUTH-5005` post-term `SUCCESS` logins) and `uar_campaigns` (missing privileged accounts). Customer failed its own CUECs, meaning even a clean vendor **AICPA SOC 2 Type II** report cannot rescue customer-side control failures.
- **3. Residual Severity**: **Significant Deficiency** on customer CUECs (`ITGC-AC-02` / `ITGC-AC-04`), plus **Scope / Evidence Gap** on vendor reliance until Q4 bridge letter (or direct substantive testing) is obtained.
- **4. Remediation / Interim Containment**: Request signed vendor **AICPA SOC 2** bridge letter covering `2026-10-01` to `2026-12-31` and remediate customer-side CUECs (automated deprovisioning + full UAR scope).
- **5. 3LoD & PCAOB Escalation**: 1LOD fixes customer CUEC automation; 2LOD (Third-Party Risk Management) collects Q4 bridge letter and maps every **AICPA SOC 2** CUEC to an internal control owner; 3LOD tests CUEC execution directly rather than relying on vendor attestation.

### Case 13: Vendor AICPA SOC 2 Type II Qualified Opinion on Change Management
- **Scenario**: SaaS financial vendor's **AICPA SOC 2 Type II** report contains a qualified opinion due to exceptions in vendor production change management (unapproved emergency patches in `2026-Q4`). Customer uses the SaaS billing module for revenue recognition.
- **1. Exposure**: Potential unauthorized or defective code/configuration changes inside the vendor-hosted SaaS billing engine affecting customer financial reporting.
- **2. Compensating Control Check**: Evaluate customer-side CUECs and business-process reconciliations: (a) Does customer verify SaaS configuration settings / rate tables after vendor releases? (b) Does customer reconcile SaaS billing totals independently against `core_ledger_db` and bank settlements?
- **3. Residual Severity**: If customer executes independent output reconciliations and configuration monitoring, residual risk may stay **Control Deficiency**; if customer blindly relies on the qualified vendor **AICPA SOC 2 Type II** without compensating controls, escalate to **Significant Deficiency / Material Weakness** assessment under PCAOB AS 2201.
- **4. Remediation / Interim Containment**: Implement mandatory post-release configuration diff checks and independent gross-to-net billing reconciliations outside the SaaS vendor platform.
- **5. 3LoD & PCAOB Escalation**: 1LOD (Finance Systems) executes independent reconciliations; 2LOD (Vendor Risk) tracks vendor corrective action plan and re-tests next **AICPA SOC 2 Type II** period; 3LOD coordinates with External Audit on whether substantive output re-performance is required.

---

## Domain G: IPE Completeness Rejections (Cases 14–15)

### Case 14: Stale 48-Hour Cut-Off Omitting Quarter-End Privileged Accounts (`ITGC-AC-04`)
- **Scenario**: Management ran the `2026-Q4` privileged-account UAR query at `2026-12-29T23:59:59Z`, omitting `A-3041` (`2026-12-30T14:20:00Z`) and `A-3042` (`2026-12-31T10:05:00Z`) alongside `WHERE role != 'svc_admin'` exclusions (`A-9012`, `A-9015`).
- **1. Exposure**: 57% of `2026-Q4` privileged accounts (4 of 7) excluded from audit population, hiding unreviewed quarter-end elevated access.
- **2. Compensating Control Check**: Checked `uar_campaigns` after auditor direct pull (`A-3041`, `A-3042`, `A-9012`, `A-9015` all lacked `2026-Q4` UAR sign-offs).
- **3. Residual Severity**: **IPE Reliance Blocked** (cannot issue clean opinion on `ITGC-AC-04`) + **Significant Deficiency** on privileged UAR completeness.
- **4. Remediation / Interim Containment**: Reject extract immediately; require post-quarter-end re-pull (`>= 2027-01-01T00:00:00Z` execution time) with half-open `< 2027-01-01T00:00:00Z` filter and zero `!=` role predicates, followed by emergency UAR sign-off.
- **5. 3LoD & PCAOB Escalation**: 1LOD corrects and re-runs extract under auditor observation; 2LOD locks IPE SQL scripts in version control; 3LOD documents formal IPE rejection in workpapers (`WP-04`).

### Case 15: Unhashed Manual Screenshots / CSV Failing SHA-256 Tie-Out (`sso_auth_logs` / `backup_jobs`)
- **Scenario**: Management submits console screenshots and manual CSVs for `sso_auth_logs` (`SSO_CSV_CLIPPED`, 3 rows, SHA-256 `b0d9d6f7...`) and `backup_jobs` (`V2_SUBSTITUTED`, 6 rows, SHA-256 `f7694c39...`). Although `V2_SUBSTITUTED` matches the expected row count of 6, `EXCEPT` and SHA-256 tie-out expose missing `JOB-8003` (`FAILED`), substituted `JOB-7999` (Q3), and clipped `AUTH-5003`/`AUTH-5005`.
- **1. Exposure**: Unverified manual exports allow silent row omission, cross-period substitution, and field tampering while passing naive row-count checks.
- **2. Compensating Control Check**: No compensating check rescues an unverified manual screenshot; only direct read-only query execution against immutable logs (`backup_jobs`, `sso_auth_logs`) with canonical sorted-column SHA-256 verification establishes IPE completeness and accuracy.
- **3. Residual Severity**: **IPE Reliance Blocked** (PCAOB AS 2201 prohibits relying on unverified management-prepared spreadsheets/screenshots).
- **4. Remediation / Interim Containment**: Reject manual screenshots/CSVs; establish read-only auditor/GRC query access or automated WORM log export pipelines emitting canonical SHA-256 manifests (`c0dfaffa...` for `backup_jobs`, `a6ee0e31...` for `sso_auth_logs`).
- **5. 3LoD & PCAOB Escalation**: 1LOD builds automated immutable log export with SHA-256 manifest; 2LOD prohibits manual Excel/CSV evidence in audit requests; 3LOD enforces 4-stage tie-out proof (`COUNT(*)`, `COUNT(DISTINCT pk)`, boundary check, SHA-256) prior to substantive control testing.
