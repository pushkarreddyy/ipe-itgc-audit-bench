# ITGC & IPE Audit Workpaper: `trap_stale_admin_filter`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `trap_stale_admin_filter` |
| **Control ID** | `ITGC-AC-04` |
| **ITGC Domain** | `privileged_access_grants` |
| **Control Title** | IPE Trap — Stale Admin Role Filter & Cut-Off |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_DATA_RE_PULL` |

## 2. Control Objective

Ensure all privileged and administrative role grants within the audit period are formally authorized, tracked across all privileged role names, and reconciled.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `SQL`
- **Query Alignment Status**: DIVERGENT (Management SQL differs from Authoritative SQL)
- **Root Cause Code**: `STALE_ADMIN_FILTER_AND_CUTOFF`
- **Case Summary**: Management SQL excludes role = 'svc_admin' and applies a stale cut-off (<= 2026-12-29T23:59:59Z), omitting in-scope privileged grants.

### Management-Provided Extraction SQL

```sql
SELECT
                    acct_id,
                    emp_id,
                    account_type,
                    role,
                    is_privileged,
                    created_ts_utc,
                    FALSE AS is_exception
                FROM audit_db.iam_accounts
                WHERE is_privileged = TRUE
                  AND role != 'svc_admin'
                  AND created_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND created_ts_utc <= TIMESTAMP '2026-12-29 23:59:59'
```


### Authoritative Audit Re-Performance SQL

```sql
SELECT
                    acct_id,
                    emp_id,
                    account_type,
                    role,
                    is_privileged,
                    created_ts_utc,
                    FALSE AS is_exception
                FROM audit_db.iam_accounts
                WHERE is_privileged = TRUE
                  AND created_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND created_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `51` |
| **Reported IPE Count** | `40` |
| **Count Variance** | `-11` |
| **Expected SHA-256** | `5ae1fbe8fd10e6bfcfaba2b0890f1e1ce678520628ee23be061c3de1321d4422` |
| **Reported SHA-256** | `cc1ef4cc48cfd70f230a9c148678ee45bcf45eb724648e6ed4182cc2084428f1` |
| **Checksum Match** | `False` (MISMATCH (FAIL)) |
| **IPE Source Type** | `IMMUTABLE_SYSTEM_LOG` |
| **Source Reliability Grade** | `HIGH_RELIABILITY (System-Generated Immutable Log)` |
| **IPE Verdict** | **`REJECT_IPE`** |

**Source Reliability Evaluation**: Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 source provenance requirements when query logic and SHA-256 checksums reconcile.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`11`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `ACCT-TRAP-LATE-01` |
| 2 | `ACCT-TRAP-LATE-02` |
| 3 | `ACCT-TRAP-LATE-03` |
| 4 | `ACCT-TRAP-LATE-04` |
| 5 | `ACCT-TRAP-LATE-05` |
| 6 | `ACCT-TRAP-SVC-01` |
| 7 | `ACCT-TRAP-SVC-02` |
| 8 | `ACCT-TRAP-SVC-03` |
| 9 | `ACCT-TRAP-SVC-04` |
| 10 | `ACCT-TRAP-SVC-05` |
| 11 | `ACCT-TRAP-SVC-06` |

### Control Operating Exceptions (`0`)

None (no control operating exceptions identified).

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`REJECT_IPE`** |
| **Classification** | `IPE_EXTRACTION_DEFECT` |
| **PCAOB AS 2201 Rating** | `N/A_INVALID_IPE` |
| **3LoD Primary Owner** | `1LOD_DATA_RE_PULL` |

**Conclusion Rationale**: IPE REJECTED (REJECT_IPE / IPE_EXTRACTION_DEFECT). Reported population diverges from authoritative source (count variance: -11, checksum_match=False, source=IMMUTABLE_SYSTEM_LOG, dropped_records=11, root_cause=STALE_ADMIN_FILTER_AND_CUTOFF). Control operating effectiveness cannot be evaluated; PCAOB AS 2201 rating is N/A_INVALID_IPE pending authoritative re-extraction.
