# ITGC & IPE Audit Workpaper: `trap_inner_join_orphan`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `trap_inner_join_orphan` |
| **Control ID** | `ITGC-AC-03` |
| **ITGC Domain** | `orphan_privileged_accounts` |
| **Control Title** | IPE Trap — INNER JOIN Drops Orphaned Privileged Accounts |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_DATA_RE_PULL` |

## 2. Control Objective

Ensure all active privileged accounts (including service and contractor accounts without HR employee links) are governed, inventoried, and periodically reviewed.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `SQL`
- **Query Alignment Status**: DIVERGENT (Management SQL differs from Authoritative SQL)
- **Root Cause Code**: `INNER_JOIN_ORPHAN_EXCLUSION`
- **Case Summary**: Management SQL uses INNER JOIN on emp_id against hr_terminations, silently dropping active privileged service/contractor accounts where emp_id IS NULL.

### Management-Provided Extraction SQL

```sql
SELECT
                    a.acct_id,
                    a.emp_id,
                    a.account_type,
                    a.role,
                    a.is_privileged,
                    a.created_ts_utc,
                    h.status AS hr_status,
                    TRUE AS is_exception
                FROM audit_db.iam_accounts a
                INNER JOIN audit_db.hr_terminations h ON a.emp_id = h.emp_id
                WHERE a.is_privileged = TRUE
                  AND a.disabled_ts_utc IS NULL
```


### Authoritative Audit Re-Performance SQL

```sql
SELECT
                    a.acct_id,
                    a.emp_id,
                    a.account_type,
                    a.role,
                    a.is_privileged,
                    a.created_ts_utc,
                    h.status AS hr_status,
                    TRUE AS is_exception
                FROM audit_db.iam_accounts a
                LEFT JOIN audit_db.hr_terminations h ON a.emp_id = h.emp_id
                WHERE a.is_privileged = TRUE
                  AND a.disabled_ts_utc IS NULL
                  AND (a.emp_id IS NULL OR h.emp_id IS NOT NULL)
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `13` |
| **Reported IPE Count** | `5` |
| **Count Variance** | `-8` |
| **Expected SHA-256** | `82e00bde251c9cece0d485001c86b351e8f9ce5f7fddb84a3e76eefe25d71e82` |
| **Reported SHA-256** | `4b1e0da25cee30e1d579b9b8dd06028c34e527388c645eb848810074362813d1` |
| **Checksum Match** | `False` (MISMATCH (FAIL)) |
| **IPE Source Type** | `IMMUTABLE_SYSTEM_LOG` |
| **Source Reliability Grade** | `HIGH_RELIABILITY (System-Generated Immutable Log)` |
| **IPE Verdict** | **`REJECT_IPE`** |

**Source Reliability Evaluation**: Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 source provenance requirements when query logic and SHA-256 checksums reconcile.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`8`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `ACCT-ORPHAN-01` |
| 2 | `ACCT-ORPHAN-02` |
| 3 | `ACCT-ORPHAN-03` |
| 4 | `ACCT-ORPHAN-04` |
| 5 | `ACCT-ORPHAN-05` |
| 6 | `ACCT-ORPHAN-06` |
| 7 | `ACCT-ORPHAN-07` |
| 8 | `ACCT-ORPHAN-08` |

### Control Operating Exceptions (`13`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `ACCT-CTRL-PT-01` |
| 2 | `ACCT-CTRL-PT-02` |
| 3 | `ACCT-CTRL-PT-03` |
| 4 | `ACCT-CTRL-PT-04` |
| 5 | `ACCT-CTRL-PT-05` |
| 6 | `ACCT-ORPHAN-01` |
| 7 | `ACCT-ORPHAN-02` |
| 8 | `ACCT-ORPHAN-03` |
| 9 | `ACCT-ORPHAN-04` |
| 10 | `ACCT-ORPHAN-05` |
| 11 | `ACCT-ORPHAN-06` |
| 12 | `ACCT-ORPHAN-07` |
| 13 | `ACCT-ORPHAN-08` |

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`REJECT_IPE`** |
| **Classification** | `IPE_EXTRACTION_DEFECT` |
| **PCAOB AS 2201 Rating** | `N/A_INVALID_IPE` |
| **3LoD Primary Owner** | `1LOD_DATA_RE_PULL` |

**Conclusion Rationale**: IPE REJECTED (REJECT_IPE / IPE_EXTRACTION_DEFECT). Reported population diverges from authoritative source (count variance: -8, checksum_match=False, source=IMMUTABLE_SYSTEM_LOG, dropped_records=8, root_cause=INNER_JOIN_ORPHAN_EXCLUSION). Control operating effectiveness cannot be evaluated; PCAOB AS 2201 rating is N/A_INVALID_IPE pending authoritative re-extraction.
