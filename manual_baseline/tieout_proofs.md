# IPE Tie-Out Proofs: Row Counts, Distinct Keys, Boundary Inequalities, and SHA-256 Digest Verification

- **Audit Period**: `2026-Q4` (`2026-10-01T00:00:00Z` to `2026-12-31T23:59:59Z`)
- **Scope Note**: Standalone small hand-verified workbook (`N=5..6` canonical rows) written prior to building the automated 600–900 row DuckDB seed in `db/`.
- **Primary Scope**: `ITGC-OPS-01` (`backup_jobs`) and `ITGC-AC-02` (`sso_auth_logs`)
- **Objective**: Demonstrate why manual CSV screenshots and row-count-only checks fail PCAOB AS 2201 IPE Completeness and Accuracy criteria, and establish deterministic tie-out proofs from immutable system logs to auditor working copies.

---

## 1. Boundary Inequalities Specification

For any UTC timestamp column `ts_utc`, `2026-Q4` is strictly defined as the half-open interval:

```text
ts_utc >= 2026-10-01T00:00:00Z   AND   ts_utc < 2027-01-01T00:00:00Z
```

Why half-open `< 2027-01-01T00:00:00Z` replaces `BETWEEN`:
1. **Sub-second truncation risk**: `<= '2026-12-31T23:59:59Z'` drops timestamps between `2026-12-31T23:59:59.001Z` and `2026-12-31T23:59:59.999999Z` in microsecond/millisecond schemas.
2. **Implicit midnight date literal risk**: `BETWEEN '2026-10-01' AND '2026-12-31'` casts `'2026-12-31'` to `'2026-12-31T00:00:00Z'`, truncating all 23h 59m 59s of December 31.
3. **Cross-event timestamp column selection**: On `backup_jobs(job_id, db_name, job_status, restore_verified, restore_ts_utc, run_ts_utc)`, population membership is governed by `run_ts_utc` (when the backup ran), not `restore_ts_utc` (which may cross midnight into Q4/Q1 or be `NULL` for unverified/failed jobs).

### Boundary Test Rows in `backup_jobs` (`ITGC-OPS-01`)
| `job_id` | `db_name` | `job_status` | `restore_verified` | `restore_ts_utc` | `run_ts_utc` | Inequality Evaluation | Expected in `2026-Q4`? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `JOB-7999` | `core_ledger_db` | `SUCCESS` | `true` | `2026-10-01T01:00:00Z` | `2026-09-30T23:59:59Z` | `run_ts_utc < 2026-10-01T00:00:00Z` | **NO (Q3 boundary)** |
| `JOB-8001` | `core_ledger_db` | `SUCCESS` | `true` | `2026-10-15T06:30:00Z` | `2026-10-15T02:00:00Z` | Inside half-open interval | Yes |
| `JOB-8002` | `iam_vault_db` | `SUCCESS` | `true` | `2026-11-01T07:10:00Z` | `2026-11-01T02:00:00Z` | Inside half-open interval | Yes |
| `JOB-8003` | `core_ledger_db` | `FAILED` | `false` | `NULL` | `2026-11-18T02:00:00Z` | Inside half-open interval | Yes |
| `JOB-8004` | `iam_vault_db` | `SUCCESS` | `false` | `NULL` | `2026-12-05T02:00:00Z` | Inside half-open interval | Yes |
| `JOB-8005` | `billing_db` | `SUCCESS` | `true` | `2026-12-20T05:45:00Z` | `2026-12-20T02:00:00Z` | Inside half-open interval | Yes |
| `JOB-8006` | `core_ledger_db` | `SUCCESS` | `true` | `2026-12-31T23:55:00Z` | `2026-12-31T22:00:00Z` | Inside half-open interval | Yes |
| `JOB-8007` | `core_ledger_db` | `SUCCESS` | `true` | `2027-01-01T03:00:00Z` | `2027-01-01T00:00:00Z` | `run_ts_utc >= 2027-01-01T00:00:00Z` | **NO (Q1 boundary)** |

---

## 2. Four-Stage Tie-Out Walkthrough (`ITGC-OPS-01`: Immutable System Log vs. Manual CSV Screenshots)

Management initially supplied three sequential manual CSV exports / console screenshots instead of a direct read-only query against the immutable `backup_jobs` log:
- **Submission `V1_OMITTED`**: Manual CSV screenshot omitting failed job `JOB-8003`.
- **Submission `V2_SUBSTITUTED`**: Revised CSV after row-count challenge, omitting `JOB-8003` and pulling in `JOB-7999` (filtering on `restore_ts_utc` instead of `run_ts_utc`) so row count equals 6.
- **Submission `V3_TAMPERED_VALUE`**: Revised CSV containing the exact 6 `2026-Q4` `job_id` keys, but `JOB-8004` was manually edited in Excel (`restore_verified` changed from `false` to `true` and `restore_ts_utc` populated as `2026-12-05T04:15:00Z`).

### Stage 1: Row Count Reconciliation
```sql
SELECT
    (SELECT COUNT(*) FROM backup_jobs
     WHERE run_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
       AND run_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z') AS source_row_count,
    (SELECT COUNT(*) FROM stg_mgmt_backup_csv)            AS mgmt_csv_row_count;
```

| Artifact | `source_row_count` | `mgmt_csv_row_count` | Variance | Stage 1 Outcome |
| :--- | :---: | :---: | :---: | :--- |
| `V1_OMITTED` | 6 | 5 | -1 | **FAIL** (missing 1 row) |
| `V2_SUBSTITUTED` | 6 | 6 | 0 | **FALSE PASS** (count matches, keys differ) |
| `V3_TAMPERED_VALUE` | 6 | 6 | 0 | **FALSE PASS** (count matches, field value altered) |

### Stage 2: Distinct Primary Key & Symmetric Difference Check
```sql
SELECT
    COUNT(*)                AS total_rows,
    COUNT(DISTINCT job_id)  AS distinct_pks,
    COUNT(*) - COUNT(DISTINCT job_id) AS duplicate_pk_count
FROM backup_jobs
WHERE run_ts_utc >= TIMESTAMP '2026-10-01T00:00:00Z'
  AND run_ts_utc <  TIMESTAMP '2027-01-01T00:00:00Z';
```
- Source check: `total_rows = 6`, `distinct_pks = 6`, `duplicate_pk_count = 0`.
- Symmetric key difference (`source_keys - mgmt_keys` and `mgmt_keys - source_keys`):

| Artifact | `source_keys - mgmt_keys` | `mgmt_keys - source_keys` | Stage 2 Outcome |
| :--- | :--- | :--- | :--- |
| `V1_OMITTED` | `{'JOB-8003'}` | `{}` | **FAIL** (`JOB-8003` missing) |
| `V2_SUBSTITUTED` | `{'JOB-8003'}` | `{'JOB-7999'}` | **FAIL** (`JOB-7999` substituted for `JOB-8003`) |
| `V3_TAMPERED_VALUE` | `{}` | `{}` | **FALSE PASS** (keys identical, payload mutated) |

### Stage 3: Aggregate Control-Column Totals
Before hashing, compare group counts across non-key control columns (`job_status`, `restore_verified`):
- **Source (`2026-Q4`)**: `SUCCESS = 5`, `FAILED = 1`; `restore_verified = true` count `= 4`, `false` count `= 2`.
- **`V3_TAMPERED_VALUE`**: `SUCCESS = 5`, `FAILED = 1`; `restore_verified = true` count `= 5`, `false` count `= 1` (Variance of `+1` on `restore_verified = true`).

### Stage 4: Sorted-Column SHA-256 Digest Tie-Out
To eliminate formatting ambiguity from spreadsheet exports (locale dates, BOM headers, CRLF vs. LF), both the immutable source query and the audit extract are serialized under one canonical specification:
1. **Column order**: `job_id|db_name|job_status|restore_verified|restore_ts_utc|run_ts_utc`
2. **Row sort order**: `ORDER BY job_id ASC`
3. **Encoding & formatting**: UTF-8 without BOM, pipe `|` delimiter, literal `NULL` sentinel for SQL `NULL`, lowercase booleans (`true`/`false`), ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`), Unix LF (`\n`) terminator after every line including the last line.

#### Canonical Source Payload (`SOURCE`, 6 rows)
```text
JOB-8001|core_ledger_db|SUCCESS|true|2026-10-15T06:30:00Z|2026-10-15T02:00:00Z
JOB-8002|iam_vault_db|SUCCESS|true|2026-11-01T07:10:00Z|2026-11-01T02:00:00Z
JOB-8003|core_ledger_db|FAILED|false|NULL|2026-11-18T02:00:00Z
JOB-8004|iam_vault_db|SUCCESS|false|NULL|2026-12-05T02:00:00Z
JOB-8005|billing_db|SUCCESS|true|2026-12-20T05:45:00Z|2026-12-20T02:00:00Z
JOB-8006|core_ledger_db|SUCCESS|true|2026-12-31T23:55:00Z|2026-12-31T22:00:00Z
```

#### Per-Row SHA-256 Digests (Source vs. Tampered `JOB-8004`)
| `job_id` | Source Row SHA-256 (UTF-8, no trailing `\n`) | Submission `V3` Row SHA-256 | Match? |
| :--- | :--- | :--- | :--- |
| `JOB-8001` | `91301a23eb43d7d6f1e811b55a4bcd4cce43d5b8d6bf99859845fdddf7014119` | `91301a23eb43d7d6f1e811b55a4bcd4cce43d5b8d6bf99859845fdddf7014119` | Yes |
| `JOB-8002` | `8a5a49530f99c84db16db56d6f5a986cc09cdae890812337f355ce8503b349a9` | `8a5a49530f99c84db16db56d6f5a986cc09cdae890812337f355ce8503b349a9` | Yes |
| `JOB-8003` | `f763431ac9a09d82f32653002881378bd6afa92cd032664ede7d3fcbec1d080e` | `f763431ac9a09d82f32653002881378bd6afa92cd032664ede7d3fcbec1d080e` | Yes |
| `JOB-8004` | `9fe0a3c98dd7a50e4d76e123885f73f139722464fecc6e5eaa2892e1cea88ef3` | `05c3ef47ab6c518b60a44f1ad861f31ce2aff8a6aec7bc52e64f996c6520748a` | **MISMATCH** |
| `JOB-8005` | `81b1aef304e7595a87629d31897b82e8f78c781a578fa908010c67e55ad0f8d1` | `81b1aef304e7595a87629d31897b82e8f78c781a578fa908010c67e55ad0f8d1` | Yes |
| `JOB-8006` | `952b721910a65c2240609fa734ed33089d03fe40c529f423b8093cc31af5dc8c` | `952b721910a65c2240609fa734ed33089d03fe40c529f423b8093cc31af5dc8c` | Yes |

#### Full-Extract SHA-256 Digest Comparison (6-Row Canonical File, LF-Terminated)
| Artifact | Row Count | Distinct Keys | SHA-256 Digest | Tie-Out Verdict |
| :--- | :---: | :---: | :--- | :--- |
| `SOURCE` (Immutable DB log) | 6 | 6 | `c0dfaffa4aa69a3f3b42ae3f65d0594a9839a03b18f2d464203099747e61879d` | Reference baseline |
| `V1_OMITTED` | 5 | 5 | `1a3aef3c5ca8c7eb0e5f0275c17ff9dae11dcdae2e95e80d2c92e6fdd49b5c2f` | **REJECT** (row omitted) |
| `V2_SUBSTITUTED` | 6 | 6 | `f7694c390e4c2af5fa89de68b3c6f2fb592bf9e0d6f6d66b81fe59adfa76da65` | **REJECT** (PK swap) |
| `V3_TAMPERED_VALUE` | 6 | 6 | `6800f6d7f3eabae0334888ada8442b1cd4601c4f7a516f35991e6257a543fabe` | **REJECT** (field alteration on `JOB-8004`) |

---

## 3. Secondary Log Tie-Out: `sso_auth_logs` (`ITGC-AC-02` / `ITGC-AC-03` Post-Termination & Service Log Verification)

To prove completeness of authentication evidence supporting `ITGC-AC-02` (`E-1297`) and `ITGC-AC-03` (`A-9001`), the auditor exports immutable `sso_auth_logs` sorted by `auth_id ASC` (`auth_id|acct_id|login_ts_utc|outcome|source_system`) and reconciles against management's clipped CSV screenshot (`SSO_CSV_CLIPPED`, which dropped `AUTH-5003`, `AUTH-5005` via EST midnight truncation).

### Canonical `sso_auth_logs` Slice (`SOURCE`, 5 rows)
```text
AUTH-5001|A-2041|2026-10-12T14:05:11Z|SUCCESS|okta_idp
AUTH-5002|A-2088|2026-11-03T18:22:09Z|FAILURE|okta_idp
AUTH-5003|A-2297|2026-12-31T21:15:00Z|SUCCESS|aws_sso
AUTH-5004|A-9001|2026-12-19T03:40:00Z|SUCCESS|prod_bastion
AUTH-5005|A-2297|2026-12-31T23:50:12Z|SUCCESS|aws_sso
```

| Artifact | Row Count | Distinct `auth_id` | SHA-256 Digest | Tie-Out Verdict |
| :--- | :---: | :---: | :--- | :--- |
| `SSO_SOURCE` (Immutable IdP/SSO authentication log) | 5 | 5 | `a6ee0e310b341fce1c10da93be9ff704f5026b77bc3f837420c8628901fe1555` | Reference baseline |
| `SSO_CSV_CLIPPED` (Mgmt manual CSV) | 3 | 3 | `b0d9d6f7e64e2a5e7053281e90346676fac5baac80e028496f9ea4c3943bd099` | **REJECT** (`AUTH-5003`, `AUTH-5005` clipped) |

### Practitioner Verification Rule
Screenshots of web consoles, unhashed Excel sheets, and unsynchronized CSV exports do not constitute reliable IPE under PCAOB AS 2201. Whenever management extracts evidence from `backup_jobs` or `sso_auth_logs`, the auditor must either observe the query execution directly over a read-only connection or independently verify `COUNT(*)`, `COUNT(DISTINCT pk)`, boundary inequalities, and the canonical sorted-column SHA-256 digest against the immutable log store.
