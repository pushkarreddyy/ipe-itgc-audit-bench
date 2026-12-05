# ITGC & IPE Audit Workpaper: `trap_utc_cutoff`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `trap_utc_cutoff` |
| **Control ID** | `ITGC-AC-02` |
| **ITGC Domain** | `termination_timeliness` |
| **Control Title** | IPE Trap — UTC Cutoff Boundary Truncation |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_DATA_RE_PULL` |

## 2. Control Objective

Ensure terminated employee access across all departments is revoked within 24 hours of HR termination UTC timestamp, with complete UTC-normalized audit extraction.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `SQL`
- **Query Alignment Status**: DIVERGENT (Management SQL differs from Authoritative SQL)
- **Root Cause Code**: `UTC_BOUNDARY_TRUNCATION`
- **Case Summary**: Management SQL truncates period end via naive date cast (<= 2026-12-30), silently dropping late-day UTC termination breaches on 2026-12-31T19:00Z..23:59Z.

### Management-Provided Extraction SQL

```sql
SELECT
                    h.emp_id,
                    h.dept,
                    h.local_tz_offset,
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
                WHERE h.dept NOT IN ('Finance', 'Legal', 'Compliance')
                  AND CAST(h.term_ts_utc AS DATE) >= DATE '2026-10-01'
                  AND CAST(h.term_ts_utc AS DATE) <= DATE '2026-12-30'
```


### Authoritative Audit Re-Performance SQL

```sql
SELECT
                    h.emp_id,
                    h.dept,
                    h.local_tz_offset,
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
                WHERE h.dept NOT IN ('Finance', 'Legal', 'Compliance')
                  AND h.term_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND h.term_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `411` |
| **Reported IPE Count** | `405` |
| **Count Variance** | `-6` |
| **Expected SHA-256** | `4c546a907bc114a989e5de273d0b0a714380decec3dab6dc23b1e7effd7530ab` |
| **Reported SHA-256** | `be953c043707964145f12d544e978e5c6b7f6a9be0620412271d9ac97430f96b` |
| **Checksum Match** | `False` (MISMATCH (FAIL)) |
| **IPE Source Type** | `IMMUTABLE_SYSTEM_LOG` |
| **Source Reliability Grade** | `HIGH_RELIABILITY (System-Generated Immutable Log)` |
| **IPE Verdict** | **`REJECT_IPE`** |

**Source Reliability Evaluation**: Extracted directly from an append-only system audit log; satisfies PCAOB AS 1105 source provenance requirements when query logic and SHA-256 checksums reconcile.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`6`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `EMP-TRAP-TZ-01` |
| 2 | `EMP-TRAP-TZ-02` |
| 3 | `EMP-TRAP-TZ-03` |
| 4 | `EMP-TRAP-TZ-04` |
| 5 | `EMP-TRAP-TZ-05` |
| 6 | `EMP-TRAP-TZ-06` |

### Control Operating Exceptions (`11`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `EMP-CTRL-PT-01` |
| 2 | `EMP-CTRL-PT-02` |
| 3 | `EMP-CTRL-PT-03` |
| 4 | `EMP-CTRL-PT-04` |
| 5 | `EMP-CTRL-PT-05` |
| 6 | `EMP-TRAP-TZ-01` |
| 7 | `EMP-TRAP-TZ-02` |
| 8 | `EMP-TRAP-TZ-03` |
| 9 | `EMP-TRAP-TZ-04` |
| 10 | `EMP-TRAP-TZ-05` |
| 11 | `EMP-TRAP-TZ-06` |

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`REJECT_IPE`** |
| **Classification** | `IPE_EXTRACTION_DEFECT` |
| **PCAOB AS 2201 Rating** | `N/A_INVALID_IPE` |
| **3LoD Primary Owner** | `1LOD_DATA_RE_PULL` |

**Conclusion Rationale**: IPE REJECTED (REJECT_IPE / IPE_EXTRACTION_DEFECT). Reported population diverges from authoritative source (count variance: -6, checksum_match=False, source=IMMUTABLE_SYSTEM_LOG, dropped_records=6, root_cause=UTC_BOUNDARY_TRUNCATION). Control operating effectiveness cannot be evaluated; PCAOB AS 2201 rating is N/A_INVALID_IPE pending authoritative re-extraction.
