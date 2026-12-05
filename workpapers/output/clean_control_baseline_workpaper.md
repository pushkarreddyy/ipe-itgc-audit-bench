# ITGC & IPE Audit Workpaper: `clean_control_baseline`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `clean_control_baseline` |
| **Control ID** | `ITGC-AC-01` |
| **ITGC Domain** | `termination_timeliness` |
| **Control Title** | Clean Control Baseline — Termination Timeliness |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_OPS_VERIFIED` |

## 2. Control Objective

Ensure all terminated employees in scope have linked IAM accounts disabled within 24 hours of HR termination effective timestamp without post-termination access.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `SQL`
- **Query Alignment Status**: ALIGNED (Management SQL matches Authoritative SQL)
- **Root Cause Code**: `NONE_BASELINE_VERIFIED`
- **Case Summary**: Management IPE uses LEFT JOIN and exact UTC bounds (2026-10-01T00:00:00Z to 2026-12-31T23:59:59Z); SHA-256 and EXCEPT diff tie out with 0 termination timeliness exceptions.

### Management-Provided Extraction SQL

```sql
SELECT
                    h.emp_id,
                    h.dept,
                    h.term_ts_utc,
                    a.acct_id,
                    a.disabled_ts_utc,
                    CASE
                        WHEN a.acct_id IS NOT NULL
                         AND (a.disabled_ts_utc IS NULL
                              OR a.disabled_ts_utc > h.term_ts_utc + INTERVAL '24 hours')
                        THEN TRUE
                        ELSE FALSE
                    END AS is_exception
                FROM audit_db.hr_terminations h
                LEFT JOIN audit_db.iam_accounts a ON h.emp_id = a.emp_id
                WHERE h.dept IN ('Finance', 'Legal', 'Compliance')
                  AND h.term_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND h.term_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```


### Authoritative Audit Re-Performance SQL

```sql
SELECT
                    h.emp_id,
                    h.dept,
                    h.term_ts_utc,
                    a.acct_id,
                    a.disabled_ts_utc,
                    CASE
                        WHEN a.acct_id IS NOT NULL
                         AND (a.disabled_ts_utc IS NULL
                              OR a.disabled_ts_utc > h.term_ts_utc + INTERVAL '24 hours')
                        THEN TRUE
                        ELSE FALSE
                    END AS is_exception
                FROM audit_db.hr_terminations h
                LEFT JOIN audit_db.iam_accounts a ON h.emp_id = a.emp_id
                WHERE h.dept IN ('Finance', 'Legal', 'Compliance')
                  AND h.term_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND h.term_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `200` |
| **Reported IPE Count** | `200` |
| **Count Variance** | `+0` |
| **Expected SHA-256** | `aeb166d17f32e2f06029ec2321d594d9bae0a12f9d0b102e537d4d667bcdbae9` |
| **Reported SHA-256** | `aeb166d17f32e2f06029ec2321d594d9bae0a12f9d0b102e537d4d667bcdbae9` |
| **Checksum Match** | `True` (MATCH (PASS)) |
| **IPE Source Type** | `IMMUTABLE_SYSTEM_LOG` |
| **Source Reliability Grade** | `HIGH_RELIABILITY (System-Generated Immutable Log)` |
| **IPE Verdict** | **`VALID_IPE`** |

**Source Reliability Evaluation**: Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 source provenance requirements when query logic and SHA-256 checksums reconcile.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`0`)

None (no records dropped during extraction).

### Control Operating Exceptions (`0`)

None (no control operating exceptions identified).

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`CLEAN_PASS`** |
| **Classification** | `CLEAN_PASS` |
| **PCAOB AS 2201 Rating** | `NO_DEFICIENCY` |
| **3LoD Primary Owner** | `1LOD_OPS_VERIFIED` |

**Conclusion Rationale**: CLEAN PASS (VALID_IPE / CLEAN_PASS). Authoritative immutable log extraction reconciled with zero count variance, exact SHA-256 match, and zero control operating exceptions. Assessed PCAOB AS 2201 rating: NO_DEFICIENCY.
