# ITGC & IPE Audit Workpaper: `trap_screenshot_mismatch`

## 1. Engagement & Control Metadata

| Attribute | Value |
| :--- | :--- |
| **Case ID** | `trap_screenshot_mismatch` |
| **Control ID** | `ITGC-OPS-01` |
| **ITGC Domain** | `backup_restore_testing` |
| **Control Title** | IPE Trap — Manual Screenshot / CSV Integrity Mismatch |
| **Scope Period** | `2026-Q4` |
| **3LoD Owner** | `1LOD_DATA_RE_PULL` |

## 2. Control Objective

Ensure production database backups complete successfully and periodic restore verifications validate recoverability and cryptographic integrity from immutable operational logs.

## 3. Extraction Parameters & SQL Reconciliation

- **Scope Window**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Management IPE Type**: `CSV`
- **Query Alignment Status**: NON-SQL SUBMISSION (Manual CSV / Screenshot Extract — No Verifiable Query)
- **Root Cause Code**: `MANUAL_SCREENSHOT_CSV_UNVERIFIED`
- **Case Summary**: Management provided a partial/cropped manual CSV extract showing 0 failed restores, whereas raw backup_jobs contains failed/unverified restore jobs and fails SHA-256 reconciliation.

### Management-Provided Extraction SQL

```sql
-- None supplied (manual CSV/screenshot submission)
```

### Management-Provided CSV / Screenshot Preview

```csv
job_id,db_name,job_status,restore_verified,restore_ts_utc,run_ts_utc
JOB-2026Q4-0001,iam_core,SUCCESS,true,2026-12-01 16:44:29,2026-12-01 14:15:29
JOB-2026Q4-0002,billing_ledger,SUCCESS,true,2026-12-28 19:48:25,2026-12-28 19:09:25
JOB-2026Q4-0003,hr_warehouse,SUCCESS,true,2026-10-27 06:32:15,2026-10-27 05:11:15
JOB-2026Q4-0004,erp_prod,SUCCESS,true,2026-10-25 01:31:29,2026-10-24 23:57:29
JOB-2026Q4-0005,iam_core,SUCCESS,true,2026-10-30 19:45:57,2026-10-30 15:47:57
```

### Authoritative Audit Re-Performance SQL

```sql
SELECT
                    job_id,
                    db_name,
                    job_status,
                    restore_verified,
                    restore_ts_utc,
                    run_ts_utc,
                    CASE
                        WHEN job_status != 'SUCCESS' OR restore_verified = FALSE
                        THEN TRUE
                        ELSE FALSE
                    END AS is_exception
                FROM audit_db.backup_jobs
                WHERE run_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
                  AND run_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
```

## 4. IPE Completeness & Accuracy Tie-Out Table

| Verification Attribute | Result / Value |
| :--- | :--- |
| **Expected Source Count** | `620` |
| **Reported IPE Count** | `50` |
| **Count Variance** | `-570` |
| **Expected SHA-256** | `8837f51d8940bc491cffbcb992b85c6e85b3f87893f672ff505e3aba5675ed2c` |
| **Reported SHA-256** | `c6cefb8cc3a4065ac8357529305518b05d4bb742c35cd99488f68b7fc9143ccc` |
| **Checksum Match** | `False` (MISMATCH (FAIL)) |
| **IPE Source Type** | `MANUAL_SCREENSHOT_CSV` |
| **Source Reliability Grade** | `LOW_RELIABILITY (Manual Screenshot / User-Edited CSV)` |
| **IPE Verdict** | **`REJECT_IPE`** |

**Source Reliability Evaluation**: Manually captured screenshot or unverified CSV export lacking system-generated query provenance; fails PCAOB AS 1105 IPE reliability due to omission, truncation, and manual alteration risk.

## 5. Exception & Dropped-Record Schedule

### Dropped / Omitted Records (`570`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `JOB-2026Q4-0051` |
| 2 | `JOB-2026Q4-0052` |
| 3 | `JOB-2026Q4-0053` |
| 4 | `JOB-2026Q4-0054` |
| 5 | `JOB-2026Q4-0055` |
| 6 | `JOB-2026Q4-0056` |
| 7 | `JOB-2026Q4-0057` |
| 8 | `JOB-2026Q4-0058` |
| 9 | `JOB-2026Q4-0059` |
| 10 | `JOB-2026Q4-0060` |
| 11 | `JOB-2026Q4-0061` |
| 12 | `JOB-2026Q4-0062` |
| 13 | `JOB-2026Q4-0063` |
| 14 | `JOB-2026Q4-0064` |
| 15 | `JOB-2026Q4-0065` |
| 16 | `JOB-2026Q4-0066` |
| 17 | `JOB-2026Q4-0067` |
| 18 | `JOB-2026Q4-0068` |
| 19 | `JOB-2026Q4-0069` |
| 20 | `JOB-2026Q4-0070` |
| 21 | `JOB-2026Q4-0071` |
| 22 | `JOB-2026Q4-0072` |
| 23 | `JOB-2026Q4-0073` |
| 24 | `JOB-2026Q4-0074` |
| 25 | `JOB-2026Q4-0075` |

Showing 25 sample identifier(s) out of 570 total records.


### Control Operating Exceptions (`10`)

| # | Record Identifier |
| ---: | :--- |
| 1 | `JOB-TRAP-FAIL-01` |
| 2 | `JOB-TRAP-FAIL-02` |
| 3 | `JOB-TRAP-FAIL-03` |
| 4 | `JOB-TRAP-FAIL-04` |
| 5 | `JOB-TRAP-FAIL-05` |
| 6 | `JOB-TRAP-FAIL-06` |
| 7 | `JOB-TRAP-FAIL-07` |
| 8 | `JOB-TRAP-FAIL-08` |
| 9 | `JOB-TRAP-FAIL-09` |
| 10 | `JOB-TRAP-FAIL-10` |

## 6. Final Conclusion

| Conclusion Field | Determination |
| :--- | :--- |
| **Final Conclusion** | **`REJECT_IPE`** |
| **Classification** | `IPE_EXTRACTION_DEFECT` |
| **PCAOB AS 2201 Rating** | `N/A_INVALID_IPE` |
| **3LoD Primary Owner** | `1LOD_DATA_RE_PULL` |

**Conclusion Rationale**: IPE REJECTED (REJECT_IPE / IPE_EXTRACTION_DEFECT). Reported population diverges from authoritative source (count variance: -570, checksum_match=False, source=MANUAL_SCREENSHOT_CSV, dropped_records=570, root_cause=MANUAL_SCREENSHOT_CSV_UNVERIFIED). Control operating effectiveness cannot be evaluated; PCAOB AS 2201 rating is N/A_INVALID_IPE pending authoritative re-extraction.
