# ITGC & IPE Audit Workpaper: `ctrl_post_term_and_uar`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `ctrl_post_term_and_uar` |
| **Control ID** | `ITGC-AC-05` |
| **ITGC Domain** | `post_term_login_and_uar` |
| **Control Title** | Control Exception — Post-Termination Privileged Logins & UAR |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_REMEDIATE_2LOD_ESCALATE_3LOD_RETEST` |

## 2. Control Objective

Ensure terminated personnel do not retain active privileged SSO access beyond 24 hours post-termination and periodic User Access Reviews (UARs) critically evaluate dormant privileged entitlements rather than bulk rubber-stamping.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `SQL`
- **Query Alignment Status**: ALIGNED (Management SQL matches Authoritative SQL)
- **Root Cause Code**: `POST_TERM_ACCESS_AND_BULK_DORMANT_UAR`
- **Case Summary**: IPE ties out cleanly, exposing active privileged SSO logins >24h post-termination and bulk-approved dormant privileged UAR rows; periodic UAR review failed as a compensating control.

### Management-Provided Extraction SQL

```sql
WITH post_term_logins AS (
                    SELECT
                        'POST_TERM_LOGIN' AS finding_type,
                        l.auth_id AS event_id,
                        a.acct_id,
                        a.emp_id,
                        a.role,
                        h.term_ts_utc AS ref_ts_utc,
                        l.login_ts_utc AS event_ts_utc,
                        l.source_system AS detail,
                        CASE
                            WHEN l.login_ts_utc > h.term_ts_utc + INTERVAL '24 hours'
                            THEN TRUE
                            ELSE FALSE
                        END AS is_exception
                    FROM audit_db.sso_auth_logs l
                    JOIN audit_db.iam_accounts a ON l.acct_id = a.acct_id
                    JOIN audit_db.hr_terminations h ON a.emp_id = h.emp_id
                    WHERE a.is_privileged = TRUE
                      AND l.outcome = 'SUCCESS'
                      AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                      AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
                ),
                bulk_signoff_groups AS (
                    SELECT
                        u.campaign_id,
                        u.reviewer_id,
                        u.signoff_ts_utc
                    FROM audit_db.uar_campaigns u
                    JOIN audit_db.iam_accounts a ON u.acct_id = a.acct_id
                    WHERE u.review_period = '2026-Q4'
                      AND u.action = 'APPROVED'
                      AND a.is_privileged = TRUE
                    GROUP BY u.campaign_id, u.reviewer_id, u.signoff_ts_utc
                    HAVING COUNT(*) >= 5
                ),
                dormant_uar AS (
                    SELECT
                        'BULK_DORMANT_UAR' AS finding_type,
                        u.campaign_id || ':' || u.acct_id AS event_id,
                        a.acct_id,
                        a.emp_id,
                        a.role,
                        a.created_ts_utc AS ref_ts_utc,
                        u.signoff_ts_utc AS event_ts_utc,
                        u.reviewer_id AS detail,
                        CASE
                            WHEN u.action = 'APPROVED'
                             AND b.reviewer_id IS NOT NULL
                             AND l.auth_id IS NULL
                            THEN TRUE
                            ELSE FALSE
                        END AS is_exception
                    FROM audit_db.uar_campaigns u
                    JOIN audit_db.iam_accounts a ON u.acct_id = a.acct_id
                    LEFT JOIN bulk_signoff_groups b
                      ON u.campaign_id = b.campaign_id
                     AND u.reviewer_id = b.reviewer_id
                     AND u.signoff_ts_utc = b.signoff_ts_utc
                    LEFT JOIN audit_db.sso_auth_logs l
                      ON u.acct_id = l.acct_id
                     AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                     AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
                    WHERE u.review_period = '2026-Q4'
                      AND a.is_privileged = TRUE
                )
                SELECT * FROM post_term_logins
                UNION ALL
                SELECT * FROM dormant_uar
```


### Authoritative Audit Re-Performance SQL

```sql
WITH post_term_logins AS (
                    SELECT
                        'POST_TERM_LOGIN' AS finding_type,
                        l.auth_id AS event_id,
                        a.acct_id,
                        a.emp_id,
                        a.role,
                        h.term_ts_utc AS ref_ts_utc,
                        l.login_ts_utc AS event_ts_utc,
                        l.source_system AS detail,
                        CASE
                            WHEN l.login_ts_utc > h.term_ts_utc + INTERVAL '24 hours'
                            THEN TRUE
                            ELSE FALSE
                        END AS is_exception
                    FROM audit_db.sso_auth_logs l
                    JOIN audit_db.iam_accounts a ON l.acct_id = a.acct_id
                    JOIN audit_db.hr_terminations h ON a.emp_id = h.emp_id
                    WHERE a.is_privileged = TRUE
                      AND l.outcome = 'SUCCESS'
                      AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                      AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
                ),
                bulk_signoff_groups AS (
                    SELECT
                        u.campaign_id,
                        u.reviewer_id,
                        u.signoff_ts_utc
                    FROM audit_db.uar_campaigns u
                    JOIN audit_db.iam_accounts a ON u.acct_id = a.acct_id
                    WHERE u.review_period = '2026-Q4'
                      AND u.action = 'APPROVED'
                      AND a.is_privileged = TRUE
                    GROUP BY u.campaign_id, u.reviewer_id, u.signoff_ts_utc
                    HAVING COUNT(*) >= 5
                ),
                dormant_uar AS (
                    SELECT
                        'BULK_DORMANT_UAR' AS finding_type,
                        u.campaign_id || ':' || u.acct_id AS event_id,
                        a.acct_id,
                        a.emp_id,
                        a.role,
                        a.created_ts_utc AS ref_ts_utc,
                        u.signoff_ts_utc AS event_ts_utc,
                        u.reviewer_id AS detail,
                        CASE
                            WHEN u.action = 'APPROVED'
                             AND b.reviewer_id IS NOT NULL
                             AND l.auth_id IS NULL
                            THEN TRUE
                            ELSE FALSE
                        END AS is_exception
                    FROM audit_db.uar_campaigns u
                    JOIN audit_db.iam_accounts a ON u.acct_id = a.acct_id
                    LEFT JOIN bulk_signoff_groups b
                      ON u.campaign_id = b.campaign_id
                     AND u.reviewer_id = b.reviewer_id
                     AND u.signoff_ts_utc = b.signoff_ts_utc
                    LEFT JOIN audit_db.sso_auth_logs l
                      ON u.acct_id = l.acct_id
                     AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                     AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
                    WHERE u.review_period = '2026-Q4'
                      AND a.is_privileged = TRUE
                )
                SELECT * FROM post_term_logins
                UNION ALL
                SELECT * FROM dormant_uar
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `200` |
| **Reported IPE Count** | `200` |
| **Count Variance** | `+0` |
| **Expected SHA-256** | `8c920e6f30a01c5620dfee6ad8920f9e676b15e061ced367c8a9a6ca17e5c480` |
| **Reported SHA-256** | `8c920e6f30a01c5620dfee6ad8920f9e676b15e061ced367c8a9a6ca17e5c480` |
| **Checksum Match** | `True` (MATCH (PASS)) |
| **IPE Source Type** | `IMMUTABLE_SYSTEM_LOG` |
| **Source Reliability Grade** | `HIGH_RELIABILITY (System-Generated Immutable Log)` |
| **IPE Verdict** | **`VALID_IPE`** |

**Source Reliability Evaluation**: Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 source provenance requirements when query logic and SHA-256 checksums reconcile.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`0`)

None (no records dropped during extraction).

### Control Operating Exceptions (`27`)
- **Exception Breakdown**: `post_term_privileged_logins`=15, `bulk_approved_dormant_uar`=12


| # | Record Identifier |
| ---: | :--- |
| 1 | `AUTH-PT-01-02` |
| 2 | `AUTH-PT-01-06` |
| 3 | `AUTH-PT-01-12` |
| 4 | `AUTH-PT-02-02` |
| 5 | `AUTH-PT-02-06` |
| 6 | `AUTH-PT-02-12` |
| 7 | `AUTH-PT-03-02` |
| 8 | `AUTH-PT-03-06` |
| 9 | `AUTH-PT-03-12` |
| 10 | `AUTH-PT-04-02` |
| 11 | `AUTH-PT-04-06` |
| 12 | `AUTH-PT-04-12` |
| 13 | `AUTH-PT-05-02` |
| 14 | `AUTH-PT-05-06` |
| 15 | `AUTH-PT-05-12` |
| 16 | `UAR-2026-Q4:ACCT-DORMANT-01` |
| 17 | `UAR-2026-Q4:ACCT-DORMANT-02` |
| 18 | `UAR-2026-Q4:ACCT-DORMANT-03` |
| 19 | `UAR-2026-Q4:ACCT-DORMANT-04` |
| 20 | `UAR-2026-Q4:ACCT-DORMANT-05` |
| 21 | `UAR-2026-Q4:ACCT-DORMANT-06` |
| 22 | `UAR-2026-Q4:ACCT-DORMANT-07` |
| 23 | `UAR-2026-Q4:ACCT-DORMANT-08` |
| 24 | `UAR-2026-Q4:ACCT-DORMANT-09` |
| 25 | `UAR-2026-Q4:ACCT-DORMANT-10` |
| 26 | `UAR-2026-Q4:ACCT-DORMANT-11` |
| 27 | `UAR-2026-Q4:ACCT-DORMANT-12` |

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`EXCEPTION_NOTED`** |
| **Classification** | `CONTROL_OPERATING_EXCEPTION` |
| **PCAOB AS 2201 Rating** | `MATERIAL_WEAKNESS` |
| **3LoD Primary Owner** | `1LOD_REMEDIATE_2LOD_ESCALATE_3LOD_RETEST` |

**Conclusion Rationale**: IPE VERIFIED (VALID_IPE); CONTROL OPERATING EXCEPTION NOTED (CONTROL_OPERATING_EXCEPTION). Population tie-out passed with zero count or hash variance, but 27 operating exception(s) were identified (root_cause=POST_TERM_ACCESS_AND_BULK_DORMANT_UAR). Assessed PCAOB AS 2201 rating: MATERIAL_WEAKNESS.
