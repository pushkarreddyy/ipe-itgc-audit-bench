# ITGC & IPE Audit Workpaper: `ctrl_dev_to_prod_sod`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `ctrl_dev_to_prod_sod` |
| **Control ID** | `ITGC-CM-01` |
| **ITGC Domain** | `change_mgmt_sod` |
| **Control Title** | Control Exception — Dev-to-Prod Segregation of Duties (SoD) |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_REMEDIATE_2LOD_MONITOR_3LOD_RETEST` |

## 2. Control Objective

Ensure preventive Segregation of Duties (SoD) across the software delivery lifecycle so no individual can author code, self-approve, and merge/deploy changes directly to production.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `SQL`
- **Query Alignment Status**: ALIGNED (Management SQL matches Authoritative SQL)
- **Root Cause Code**: `PREVENTIVE_DEV_TO_PROD_SOD_BYPASS`
- **Case Summary**: IPE ties out cleanly, exposing PROD deployments with author_id == merged_by or NULL approver_id. Recorded post_deploy_diff_reviewed=true on a subset is detective-only and insufficient to cure the pre-deployment preventive SoD gap.

### Management-Provided Extraction SQL

```sql
SELECT
                    d.deploy_id,
                    d.pr_id,
                    p.commit_sha,
                    g.repo,
                    g.author_id,
                    p.approver_id,
                    p.merged_by,
                    d.deploy_ts_utc,
                    d.post_deploy_diff_reviewed,
                    CASE
                        WHEN p.approver_id IS NULL
                          OR g.author_id = p.merged_by
                          OR g.author_id = p.approver_id
                        THEN TRUE
                        ELSE FALSE
                    END AS is_exception
                FROM audit_db.prod_deployments d
                JOIN audit_db.pr_approvals p ON d.pr_id = p.pr_id
                JOIN audit_db.git_commits g ON p.commit_sha = g.commit_sha
                WHERE d.env = 'PROD'
                  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND d.deploy_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```


### Authoritative Audit Re-Performance SQL

```sql
SELECT
                    d.deploy_id,
                    d.pr_id,
                    p.commit_sha,
                    g.repo,
                    g.author_id,
                    p.approver_id,
                    p.merged_by,
                    d.deploy_ts_utc,
                    d.post_deploy_diff_reviewed,
                    CASE
                        WHEN p.approver_id IS NULL
                          OR g.author_id = p.merged_by
                          OR g.author_id = p.approver_id
                        THEN TRUE
                        ELSE FALSE
                    END AS is_exception
                FROM audit_db.prod_deployments d
                JOIN audit_db.pr_approvals p ON d.pr_id = p.pr_id
                JOIN audit_db.git_commits g ON p.commit_sha = g.commit_sha
                WHERE d.env = 'PROD'
                  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND d.deploy_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `510` |
| **Reported IPE Count** | `510` |
| **Count Variance** | `+0` |
| **Expected SHA-256** | `6a67f87e069d838fbdaab0c078ede6a0199d6f3db2b73c3c8e3492a094d1bf48` |
| **Reported SHA-256** | `6a67f87e069d838fbdaab0c078ede6a0199d6f3db2b73c3c8e3492a094d1bf48` |
| **Checksum Match** | `True` (MATCH (PASS)) |
| **IPE Source Type** | `IMMUTABLE_SYSTEM_LOG` |
| **Source Reliability Grade** | `HIGH_RELIABILITY (System-Generated Immutable Log)` |
| **IPE Verdict** | **`VALID_IPE`** |

**Source Reliability Evaluation**: Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 source provenance requirements when query logic and SHA-256 checksums reconcile.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`0`)

None (no records dropped during extraction).

### Control Operating Exceptions (`10`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `DEP-SOD-01` |
| 2 | `DEP-SOD-02` |
| 3 | `DEP-SOD-03` |
| 4 | `DEP-SOD-04` |
| 5 | `DEP-SOD-05` |
| 6 | `DEP-SOD-06` |
| 7 | `DEP-SOD-07` |
| 8 | `DEP-SOD-08` |
| 9 | `DEP-SOD-09` |
| 10 | `DEP-SOD-10` |

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`EXCEPTION_NOTED`** |
| **Classification** | `CONTROL_OPERATING_EXCEPTION` |
| **PCAOB AS 2201 Rating** | `SIGNIFICANT_DEFICIENCY` |
| **3LoD Primary Owner** | `1LOD_REMEDIATE_2LOD_MONITOR_3LOD_RETEST` |

**Conclusion Rationale**: IPE VERIFIED (VALID_IPE); CONTROL OPERATING EXCEPTION NOTED (CONTROL_OPERATING_EXCEPTION). Population tie-out passed with zero count or hash variance, but 10 operating exception(s) were identified (root_cause=PREVENTIVE_DEV_TO_PROD_SOD_BYPASS). Assessed PCAOB AS 2201 rating: SIGNIFICANT_DEFICIENCY.
