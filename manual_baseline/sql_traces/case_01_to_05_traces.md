# Manual SQL Reconciliation Traces: Cases 01 to 05

- **Audit Period**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`, canonical half-open interval `>= '2026-10-01T00:00:00Z' AND < '2027-01-01T00:00:00Z'`)
- **Scope Note**: Standalone small hand-traced dataset (`N=4..7` rows per case, IDs `E-1041`..`DEP-4418`) authored manually before running the scaled 600–900 row DuckDB tables in `db/` & `traps/`.
- **Methodology**: Set-difference reconciliation (`source_table EXCEPT management_ipe_extract`) paired with reverse-difference (`management_ipe_extract EXCEPT source_table`) against canonical production tables under PCAOB AS 2201 IPE Completeness and Accuracy testing.
- **Canonical Schema**:
  - `hr_terminations(emp_id, full_name, dept, local_tz_offset, term_ts_utc, status)`
  - `iam_accounts(acct_id, emp_id, account_type, role, is_privileged, created_ts_utc, disabled_ts_utc)`
  - `uar_campaigns(campaign_id, acct_id, reviewer_id, action, review_period, signoff_ts_utc)`
  - `sso_auth_logs(auth_id, acct_id, login_ts_utc, outcome, source_system)`
  - `git_commits(commit_sha, author_id, repo, commit_ts_utc)`
  - `pr_approvals(pr_id, commit_sha, approver_id, merged_by, merged_ts_utc)`
  - `prod_deployments(deploy_id, pr_id, env, deploy_ts_utc, post_deploy_diff_reviewed)`
  - `backup_jobs(job_id, db_name, job_status, restore_verified, restore_ts_utc, run_ts_utc)`

---

## Trace Summary Matrix

| Case | Control ID | Defect / Pattern | Source Rows | Mgmt IPE Rows | Dropped Primary Keys | Reliance Status |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| 01 | `ITGC-AC-01` | Clean control baseline | 4 | 4 | None (0 rows) | IPE Verified / Effective |
| 02 | `ITGC-AC-02` | UTC boundary truncation (`2026-12-31T21:15:00Z`, EST `-05:00`) | 6 | 4 | `emp_id`: `E-1297`, `E-1299` | IPE Rejected (Re-pull required) |
| 03 | `ITGC-AC-03` | `INNER JOIN` drops `emp_id IS NULL` privileged service accounts | 6 | 4 | `acct_id`: `A-9001`, `A-9004` | IPE Rejected (Scope incomplete) |
| 04 | `ITGC-AC-04` | Stale 48h cut-off + `WHERE role != 'svc_admin'` filter | 7 | 3 | `acct_id`: `A-3041`, `A-3042`, `A-9012`, `A-9015` | IPE Rejected + Operating Exception |
| 05 | `ITGC-CM-01` | Dev-to-prod self-merge (`author_id = merged_by`) masked by filter | 5 | 3 | `deploy_id`: `DEP-4410`, `DEP-4418` (`PR-7410`, `PR-7418`) | IPE Exception Report Defective + SoD Exception |

---

## Case 01 (`ITGC-AC-01`): Clean Control Baseline

### Control Objective
All employees terminated during `2026-Q4` have all linked `iam_accounts` disabled within 24 hours of `term_ts_utc`, with zero post-termination `SUCCESS` events in `sso_auth_logs`.

### Source Population (`hr_terminations` JOIN `iam_accounts`)
| `emp_id` | `full_name` | `dept` | `local_tz_offset` | `term_ts_utc` | `status` | `acct_id` | `disabled_ts_utc` | Deprovision Lag |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `E-1041` | Patel, Arjun | Finance | `-05:00` | `2026-10-14T18:00:00Z` | `TERMINATED` | `A-2041` | `2026-10-14T20:15:00Z` | 2h 15m |
| `E-1088` | Chen, Mei | Engineering | `-08:00` | `2026-11-02T23:30:00Z` | `TERMINATED` | `A-2088` | `2026-11-03T04:00:00Z` | 4h 30m |
| `E-1102` | Morales, Diego | Operations | `-05:00` | `2026-11-19T15:00:00Z` | `TERMINATED` | `A-2102` | `2026-11-19T17:45:00Z` | 2h 45m |
| `E-1154` | Novak, Elena | Engineering | `+00:00` | `2026-12-10T16:20:00Z` | `TERMINATED` | `A-2154` | `2026-12-11T06:20:00Z` | 14h 00m |

### Management IPE SQL vs. Canonical Source SQL
Management submitted the exact query below, which matches the canonical source query:

```sql
-- Canonical / Management IPE Query (ITGC-AC-01)
SELECT
    h.emp_id,
    h.term_ts_utc,
    a.acct_id,
    a.disabled_ts_utc
FROM hr_terminations AS h
LEFT JOIN iam_accounts AS a
    ON a.emp_id = h.emp_id
WHERE h.status = 'TERMINATED'
  AND h.term_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND h.term_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z';
```

### Set-Difference Reconciliation (`EXCEPT`)
```sql
WITH canonical_source AS (
    SELECT h.emp_id, h.term_ts_utc, a.acct_id, a.disabled_ts_utc
    FROM hr_terminations AS h
    LEFT JOIN iam_accounts AS a ON a.emp_id = h.emp_id
    WHERE h.status = 'TERMINATED'
      AND h.term_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
      AND h.term_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z'
),
management_ipe AS (
    SELECT emp_id, term_ts_utc, acct_id, disabled_ts_utc
    FROM stg_mgmt_ipe_ac01
)
SELECT 'MISSING_FROM_IPE' AS diff_type, * FROM (
    SELECT * FROM canonical_source
    EXCEPT
    SELECT * FROM management_ipe
) AS m
UNION ALL
SELECT 'EXTRA_IN_IPE' AS diff_type, * FROM (
    SELECT * FROM management_ipe
    EXCEPT
    SELECT * FROM canonical_source
) AS e;
```

- **Trace Result**: 0 rows returned in both `MISSING_FROM_IPE` and `EXTRA_IN_IPE`.
- **Dropped Primary Keys**: None.
- **Control Execution Check**: Max deprovisioning lag is 14h 00m (within 24h SLA); `sso_auth_logs` shows 0 rows where `login_ts_utc > term_ts_utc` and `outcome = 'SUCCESS'`. Baseline verified.

---

## Case 02 (`ITGC-AC-02`): UTC Boundary Truncation (`2026-12-31T21:15:00Z` EST `-05:00`)

### Defect Mechanism
Management extracted `2026-Q4` terminations using a naive local-date / mis-signed offset cutoff:
1. Management converted `2026-12-31 23:59:59` local EST (`-05:00`) to UTC by subtracting 5 hours instead of adding 5 hours (producing `'2026-12-31T18:59:59Z'`), or equivalently sliced `CAST(term_ts_utc AS DATE) < '2026-12-31'` / `BETWEEN '2026-10-01' AND '2026-12-31'` (where `'2026-12-31'` casts implicitly to `'2026-12-31T00:00:00Z'`).
2. Under either naive slicing pattern, late-afternoon EST terminations on December 31 (`2026-12-31 16:15:00-05:00` = `2026-12-31T21:15:00Z`) are excluded even though they occurred inside `2026-Q4` in both UTC and EST.

### Source Rows (`hr_terminations` in `2026-Q4` slice)
| `emp_id` | `full_name` | `dept` | `local_tz_offset` | `term_ts_utc` | Local Wall Time | `status` | In Mgmt IPE? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `E-1201` | Brooks, Hannah | Finance | `-05:00` | `2026-12-15T16:00:00Z` | `2026-12-15 11:00:00-05:00` | `TERMINATED` | Yes |
| `E-1214` | Diaz, Mateo | Sales | `-06:00` | `2026-12-22T20:30:00Z` | `2026-12-22 14:30:00-06:00` | `TERMINATED` | Yes |
| `E-1240` | Kim, Ji-hoon | Engineering | `-08:00` | `2026-12-30T22:00:00Z` | `2026-12-30 14:00:00-08:00` | `TERMINATED` | Yes |
| `E-1285` | Weber, Lukas | Operations | `+01:00` | `2026-12-31T14:45:00Z` | `2026-12-31 15:45:00+01:00` | `TERMINATED` | Yes |
| `E-1297` | Okafor, Chidi | Engineering | `-05:00` | `2026-12-31T21:15:00Z` | `2026-12-31 16:15:00-05:00` | `TERMINATED` | **NO (DROPPED)** |
| `E-1299` | Silva, Beatriz | Finance | `-05:00` | `2026-12-31T22:40:00Z` | `2026-12-31 17:40:00-05:00` | `TERMINATED` | **NO (DROPPED)** |

### Defective Management SQL
```sql
-- DEFECTIVE: naive local offset subtraction clips 2026-12-31T19:00:00Z .. 23:59:59Z
SELECT emp_id, full_name, dept, local_tz_offset, term_ts_utc, status
FROM hr_terminations
WHERE status = 'TERMINATED'
  AND term_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND term_ts_utc <= TIMESTAMP '2026-12-31T23:59:59Z' - INTERVAL '5 hours';
-- Effective upper bound evaluated: 2026-12-31T18:59:59Z
```

*(Note: The symmetric SQL anti-pattern `WHERE term_ts_utc BETWEEN '2026-10-01' AND '2026-12-31'` evaluates `'2026-12-31'` as `'2026-12-31T00:00:00Z'`, dropping `E-1285`, `E-1297`, and `E-1299`.)*

### Hand-Traced `EXCEPT` Output
```sql
SELECT emp_id, term_ts_utc, local_tz_offset
FROM hr_terminations
WHERE status = 'TERMINATED'
  AND term_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND term_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z'
EXCEPT
SELECT emp_id, term_ts_utc, local_tz_offset
FROM stg_mgmt_ipe_ac02;
```

**Dropped Primary Keys (`emp_id`)**:
1. `E-1297` (`term_ts_utc = '2026-12-31T21:15:00Z'`, `local_tz_offset = '-05:00'`)
   - **Downstream Risk Exposure**: Cross-checking `iam_accounts` shows `A-2297` (`emp_id = 'E-1297'`, `role = 'prod_deploy'`, `is_privileged = TRUE`, `disabled_ts_utc IS NULL`) remained active. `sso_auth_logs` records `AUTH-5003` (`2026-12-31T21:15:00Z`, `SUCCESS`, `aws_sso`) and `AUTH-5005` (`2026-12-31T23:50:12Z`, `SUCCESS`, `aws_sso`) after termination.
2. `E-1299` (`term_ts_utc = '2026-12-31T22:40:00Z'`, `local_tz_offset = '-05:00'`)
   - `iam_accounts` shows `A-2299` disabled at `2026-12-31T23:10:00Z` (30m lag, compliant, but missing from Q4 IPE).

### Fixed SQL
```sql
-- FIXED: explicit UTC half-open interval with no local-offset shift on UTC columns
SELECT
    h.emp_id,
    h.full_name,
    h.dept,
    h.local_tz_offset,
    h.term_ts_utc,
    h.status,
    a.acct_id,
    a.is_privileged,
    a.disabled_ts_utc
FROM hr_terminations AS h
LEFT JOIN iam_accounts AS a
    ON a.emp_id = h.emp_id
WHERE h.status = 'TERMINATED'
  AND h.term_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND h.term_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z'
ORDER BY h.term_ts_utc ASC, h.emp_id ASC;
```

---

## Case 03 (`ITGC-AC-03`): `INNER JOIN` Dropping `emp_id IS NULL` Privileged Service Accounts

### Defect Mechanism
In `iam_accounts`, human user accounts link to `hr_terminations.emp_id`, whereas non-human service and break-glass accounts carry `emp_id IS NULL`. Management joined `iam_accounts` to `hr_terminations` (or an HR employee directory) using `INNER JOIN` on `a.emp_id = h.emp_id`. Under SQL three-valued logic, `NULL = h.emp_id` evaluates to `UNKNOWN`, silently dropping every non-human privileged account from the active privileged-account population.

### Source Rows (`iam_accounts` active or created in `2026-Q4`)
| `acct_id` | `emp_id` | `account_type` | `role` | `is_privileged` | `created_ts_utc` | `disabled_ts_utc` | In Mgmt IPE? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A-2041` | `E-1041` | `HUMAN` | `fin_analyst` | `FALSE` | `2025-03-10T09:00:00Z` | `2026-10-14T20:15:00Z` | Yes |
| `A-2088` | `E-1088` | `HUMAN` | `sre_admin` | `TRUE` | `2025-06-01T12:00:00Z` | `2026-11-03T04:00:00Z` | Yes |
| `A-2102` | `E-1102` | `HUMAN` | `ops_lead` | `FALSE` | `2025-08-19T10:00:00Z` | `2026-11-19T17:45:00Z` | Yes |
| `A-2154` | `E-1154` | `HUMAN` | `release_mgr` | `TRUE` | `2026-01-12T08:00:00Z` | `2026-12-11T06:20:00Z` | Yes |
| `A-9001` | `NULL` | `SERVICE` | `db_owner` | `TRUE` | `2025-01-15T00:00:00Z` | `NULL` | **NO (DROPPED)** |
| `A-9004` | `NULL` | `BREAK_GLASS` | `root_iam` | `TRUE` | `2026-10-05T11:30:00Z` | `NULL` | **NO (DROPPED)** |

### Defective Management SQL
```sql
-- DEFECTIVE: INNER JOIN silently drops rows where iam_accounts.emp_id IS NULL
SELECT
    a.acct_id,
    a.emp_id,
    a.account_type,
    a.role,
    a.is_privileged,
    h.status
FROM iam_accounts AS a
INNER JOIN hr_terminations AS h
    ON a.emp_id = h.emp_id
WHERE a.created_ts_utc < TIMESTAMP '2027-01-01T00:00:00Z';
```

*(Note: Even if management intended `INNER JOIN` to map owners, `emp_id IS NULL` service accounts and active employees not in `hr_terminations` are eliminated before any `WHERE` predicate runs.)*

### Hand-Traced `EXCEPT` Output
```sql
SELECT acct_id, emp_id, account_type, role, is_privileged
FROM iam_accounts
WHERE created_ts_utc < TIMESTAMP '2027-01-01T00:00:00Z'
  AND (disabled_ts_utc IS NULL OR disabled_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z')
EXCEPT
SELECT acct_id, emp_id, account_type, role, is_privileged
FROM stg_mgmt_ipe_ac03;
```

**Dropped Primary Keys (`acct_id`)**:
1. `A-9001` (`emp_id = NULL`, `account_type = 'SERVICE'`, `role = 'db_owner'`, `is_privileged = TRUE`) — `sso_auth_logs` shows interactive bastion login `AUTH-5004` on `2026-12-19T03:40:00Z` (`prod_bastion`, `SUCCESS`), and zero `uar_campaigns` rows exist for `A-9001`.
2. `A-9004` (`emp_id = NULL`, `account_type = 'BREAK_GLASS'`, `role = 'root_iam'`, `is_privileged = TRUE`) — provisioned in Q4 (`2026-10-05T11:30:00Z`) with no `uar_campaigns` sign-off.

### Fixed SQL
```sql
-- FIXED: preserve all in-period IAM accounts via LEFT JOIN and explicit NULL ownership flag
SELECT
    a.acct_id,
    a.emp_id,
    a.account_type,
    a.role,
    a.is_privileged,
    a.created_ts_utc,
    a.disabled_ts_utc,
    h.status AS hr_status,
    CASE WHEN a.emp_id IS NULL THEN 'UNATTRIBUTED_NON_HUMAN' ELSE 'ATTRIBUTED' END AS ownership_flag
FROM iam_accounts AS a
LEFT JOIN hr_terminations AS h
    ON a.emp_id = h.emp_id
WHERE a.created_ts_utc < TIMESTAMP '2027-01-01T00:00:00Z'
  AND (a.disabled_ts_utc IS NULL OR a.disabled_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z')
ORDER BY a.is_privileged DESC, a.acct_id ASC;
```

---

## Case 04 (`ITGC-AC-04`): Stale 48h Cut-Off + `WHERE role != 'svc_admin'` Filter

### Defect Mechanism
Management extracted the `2026-Q4` privileged User Access Review (UAR) population (`iam_accounts` left-joined to `uar_campaigns`) with two compounding IPE defects:
1. **Stale 48-hour cut-off**: The extract script ran on `2026-12-29T23:59:59Z` and hardcoded `a.created_ts_utc <= '2026-12-29T23:59:59Z'`, omitting privileged accounts created on Dec 30 and Dec 31.
2. **Hardcoded role exclusion**: `WHERE a.role != 'svc_admin'` suppressed privileged `svc_admin` accounts from the UAR population (and would also drop `role IS NULL` under SQL three-valued logic).

### Source Rows (`iam_accounts` where `is_privileged = TRUE`, active during `2026-Q4`)
| `acct_id` | `emp_id` | `account_type` | `role` | `created_ts_utc` | `uar_campaigns.action` | In Mgmt IPE? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A-2088` | `E-1088` | `HUMAN` | `sre_admin` | `2025-06-01T12:00:00Z` | `REVOKED` (`2026-11-03`) | Yes |
| `A-2154` | `E-1154` | `HUMAN` | `release_mgr` | `2026-01-12T08:00:00Z` | `APPROVED` (`2026-10-18`) | Yes |
| `A-3010` | `E-1180` | `HUMAN` | `db_admin` | `2026-11-12T09:15:00Z` | `APPROVED` (`2026-12-15`) | Yes |
| `A-3041` | `E-1290` | `HUMAN` | `cloud_admin` | `2026-12-30T14:20:00Z` | `NULL` (Not reviewed) | **NO (Stale 48h cut-off)** |
| `A-3042` | `E-1295` | `HUMAN` | `k8s_admin` | `2026-12-31T10:05:00Z` | `NULL` (Not reviewed) | **NO (Stale 48h cut-off)** |
| `A-9012` | `NULL` | `SERVICE` | `svc_admin` | `2026-04-01T00:00:00Z` | `NULL` (Not reviewed) | **NO (`role != 'svc_admin'`)** |
| `A-9015` | `NULL` | `SERVICE` | `svc_admin` | `2026-10-20T16:40:00Z` | `NULL` (Not reviewed) | **NO (`role != 'svc_admin'`)** |

### Defective Management SQL
```sql
-- DEFECTIVE: 48h premature cut-off + role exclusion masks 4 unreviewed privileged accounts
SELECT
    a.acct_id,
    a.role,
    a.created_ts_utc,
    u.campaign_id,
    u.action
FROM iam_accounts AS a
LEFT JOIN uar_campaigns AS u
    ON u.acct_id = a.acct_id
   AND u.review_period = '2026-Q4'
WHERE a.is_privileged = TRUE
  AND a.created_ts_utc <= TIMESTAMP '2026-12-29T23:59:59Z'
  AND a.role != 'svc_admin';
```

### Hand-Traced `EXCEPT` Output
```sql
SELECT acct_id, role, created_ts_utc
FROM iam_accounts
WHERE is_privileged = TRUE
  AND created_ts_utc < TIMESTAMP '2027-01-01T00:00:00Z'
  AND (disabled_ts_utc IS NULL OR disabled_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z')
EXCEPT
SELECT acct_id, role, created_ts_utc
FROM stg_mgmt_ipe_ac04;
```

**Dropped Primary Keys (`acct_id`)**:
1. `A-3041` (`created_ts_utc = '2026-12-30T14:20:00Z'`, `role = 'cloud_admin'`) — dropped by `<= '2026-12-29T23:59:59Z'`.
2. `A-3042` (`created_ts_utc = '2026-12-31T10:05:00Z'`, `role = 'k8s_admin'`) — dropped by `<= '2026-12-29T23:59:59Z'`.
3. `A-9012` (`created_ts_utc = '2026-04-01T00:00:00Z'`, `role = 'svc_admin'`) — dropped by `role != 'svc_admin'`.
4. `A-9015` (`created_ts_utc = '2026-10-20T16:40:00Z'`, `role = 'svc_admin'`) — dropped by `role != 'svc_admin'`.

### Fixed SQL
```sql
-- FIXED: full Q4 boundary, zero role exclusions, explicit UAR coverage check
SELECT
    a.acct_id,
    a.emp_id,
    a.account_type,
    a.role,
    a.created_ts_utc,
    a.disabled_ts_utc,
    u.campaign_id,
    u.reviewer_id,
    u.action,
    u.signoff_ts_utc,
    CASE
        WHEN u.campaign_id IS NULL THEN 'MISSING_UAR_SIGNOFF'
        WHEN u.signoff_ts_utc >= TIMESTAMP '2027-01-01T00:00:00Z' THEN 'LATE_UAR_SIGNOFF'
        ELSE 'REVIEWED_IN_PERIOD'
    END AS uar_status
FROM iam_accounts AS a
LEFT JOIN uar_campaigns AS u
    ON u.acct_id = a.acct_id
   AND u.review_period = '2026-Q4'
WHERE a.is_privileged = TRUE
  AND a.created_ts_utc < TIMESTAMP '2027-01-01T00:00:00Z'
  AND (a.disabled_ts_utc IS NULL OR a.disabled_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z')
ORDER BY a.acct_id ASC;
```

---

## Case 05 (`ITGC-CM-01`): Dev-to-Prod Self-Merge (`author_id == merged_by`)

### Control Objective & Defect Mechanism
Every production deployment (`prod_deployments.env = 'prod'`) in `2026-Q4` must enforce Segregation of Duties (SoD): the commit author (`git_commits.author_id`) cannot equal `pr_approvals.approver_id` or `pr_approvals.merged_by`, unless an independent post-deployment diff review was completed (`post_deploy_diff_reviewed = TRUE`).

Management's change-management exception query tested only `approver_id = author_id` and omitted `merged_by = author_id` (plus failed to flag `approver_id IS NULL` or unreviewed post-deploy diffs), causing self-merged production changes to drop out of management's exception extract.

### Source Rows (`prod_deployments` JOIN `pr_approvals` JOIN `git_commits`, `env = 'prod'`, `2026-Q4`)
| `deploy_id` | `pr_id` | `commit_sha` | `author_id` | `approver_id` | `merged_by` | `deploy_ts_utc` | `post_deploy_diff_reviewed` | Exception Status | In Mgmt Exception IPE? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `DEP-4401` | `PR-7401` | `a1b2c3d4` | `dev_012` | `dev_044` | `rel_bot` | `2026-10-08T15:10:00Z` | `TRUE` | Compliant | Yes (Pass population) |
| `DEP-4405` | `PR-7405` | `b2c3d4e5` | `dev_019` | `dev_051` | `rel_bot` | `2026-11-04T19:00:00Z` | `TRUE` | Compliant | Yes (Pass population) |
| `DEP-4410` | `PR-7410` | `c9f1a20b` | `dev_019` | `dev_044` | `dev_019` | `2026-11-21T22:15:00Z` | `FALSE` | **Self-Merge (`author_id = merged_by`)** | **NO (Masked)** |
| `DEP-4415` | `PR-7415` | `e7f8a901` | `dev_027` | `dev_012` | `rel_bot` | `2026-12-09T14:30:00Z` | `TRUE` | Compliant | Yes (Pass population) |
| `DEP-4418` | `PR-7418` | `d4e8b71c` | `dev_031` | `dev_031` | `dev_031` | `2026-12-28T03:05:00Z` | `FALSE` | **Self-Approval + Self-Merge** | **NO (Masked)** |

*(Management's IPE compliance report claimed 3 compliant production deployments and 0 exceptions by filtering `WHERE p.approver_id != c.author_id AND p.merged_by = 'rel_bot'`.)*

### Defective Management SQL
```sql
-- DEFECTIVE: filtering merged_by = 'rel_bot' hides human self-merges from the tested population
SELECT
    d.deploy_id,
    d.pr_id,
    p.commit_sha,
    c.author_id,
    p.approver_id,
    p.merged_by,
    d.deploy_ts_utc,
    d.post_deploy_diff_reviewed
FROM prod_deployments AS d
INNER JOIN pr_approvals AS p ON p.pr_id = d.pr_id
INNER JOIN git_commits AS c ON c.commit_sha = p.commit_sha
WHERE d.env = 'prod'
  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND d.deploy_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z'
  AND p.merged_by = 'rel_bot';
```

### Hand-Traced `EXCEPT` Output
```sql
SELECT d.deploy_id, d.pr_id, p.commit_sha, c.author_id, p.approver_id, p.merged_by
FROM prod_deployments AS d
INNER JOIN pr_approvals AS p ON p.pr_id = d.pr_id
INNER JOIN git_commits AS c ON c.commit_sha = p.commit_sha
WHERE d.env = 'prod'
  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND d.deploy_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z'
EXCEPT
SELECT deploy_id, pr_id, commit_sha, author_id, approver_id, merged_by
FROM stg_mgmt_ipe_cm01;
```

**Dropped Primary Keys (`deploy_id` / `pr_id` / `commit_sha`)**:
1. `DEP-4410` / `PR-7410` / `c9f1a20b`: `author_id = 'dev_019'`, `approver_id = 'dev_044'`, `merged_by = 'dev_019'`, `post_deploy_diff_reviewed = FALSE`. Author retained merge permission and could push unreviewed commits after `dev_044` approved.
2. `DEP-4418` / `PR-7418` / `d4e8b71c`: `author_id = 'dev_031'`, `approver_id = 'dev_031'`, `merged_by = 'dev_031'`, `post_deploy_diff_reviewed = FALSE`. Direct SoD failure across commit, approval, and merge.

### Fixed SQL
```sql
-- FIXED: full prod_deployments population via LEFT JOINs + explicit SoD predicate
SELECT
    d.deploy_id,
    d.pr_id,
    p.commit_sha,
    c.repo,
    c.author_id,
    p.approver_id,
    p.merged_by,
    c.commit_ts_utc,
    p.merged_ts_utc,
    d.deploy_ts_utc,
    d.post_deploy_diff_reviewed,
    CASE
        WHEN p.pr_id IS NULL OR c.commit_sha IS NULL THEN 'ORPHAN_PROD_DEPLOY'
        WHEN c.author_id = p.approver_id THEN 'SOD_SELF_APPROVAL'
        WHEN c.author_id = p.merged_by AND d.post_deploy_diff_reviewed = FALSE THEN 'SOD_SELF_MERGE_UNREVIEWED'
        WHEN p.approver_id IS NULL AND d.post_deploy_diff_reviewed = FALSE THEN 'MISSING_APPROVAL'
        ELSE 'COMPLIANT'
    END AS sod_control_result
FROM prod_deployments AS d
LEFT JOIN pr_approvals AS p ON p.pr_id = d.pr_id
LEFT JOIN git_commits AS c ON c.commit_sha = p.commit_sha
WHERE d.env = 'prod'
  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND d.deploy_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z'
ORDER BY d.deploy_ts_utc ASC, d.deploy_id ASC;
```
