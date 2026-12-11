"""Deterministic IPE tie-out and trap evaluation engine for 2026-Q4 ITGC audit."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import textwrap
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import DEFAULT_DB_PATH  # noqa: E402
from traps import MANIFEST_PATH  # noqa: E402

PERIOD = "2026-Q4"
PERIOD_START_UTC = "2026-10-01T00:00:00Z"
PERIOD_END_UTC = "2026-12-31T23:59:59Z"


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    control_id: str
    domain: str
    evidence_source: str
    management_ipe_type: str
    id_column: str
    authoritative_sql: str
    management_sql: str | None
    compensating_control_evaluated: bool
    compensating_control_sufficient: bool
    valid_exception_deficiency: str
    valid_exception_routing: str
    findings_summary: str


def _normalize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value


def _clean_sql_text(sql: str | None) -> str | None:
    """Normalize indentation when line 1 was stripped separately from indented body lines."""
    if sql is None:
        return None
    lines = sql.strip().splitlines()
    if len(lines) <= 1:
        return sql.strip()
    body = textwrap.dedent("\n".join(lines[1:]))
    return f"{lines[0].lstrip()}\n{body}".strip()


def _serialize_row(row: Sequence[Any] | Mapping[str, Any]) -> str:
    if isinstance(row, Mapping):
        payload: Any = [[str(k), _normalize_value(v)] for k, v in sorted(row.items())]
    else:
        payload = [_normalize_value(v) for v in row]
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=True)


def compute_sorted_sha256(rows: Iterable[Sequence[Any] | Mapping[str, Any]]) -> str:
    """Compute deterministic SHA-256 hex digest over sorted canonical row representations."""
    canonical_rows = sorted(_serialize_row(row) for row in rows)
    joined = "\n".join(canonical_rows).encode("utf-8")
    return hashlib.sha256(joined).hexdigest()


def _rows_to_dicts(columns: Sequence[str], rows: Sequence[tuple[Any, ...]]) -> list[dict[str, Any]]:
    return [
        {col: _normalize_value(val) for col, val in zip(columns, row, strict=True)}
        for row in rows
    ]


def _build_cropped_backup_csv(con: duckdb.DuckDBPyConnection) -> str:
    """Simulate management's partial/cropped CSV showing zero failed/unverified restores."""
    rows = con.execute(
        """
        SELECT job_id, db_name, job_status, restore_verified, restore_ts_utc, run_ts_utc
        FROM audit_db.backup_jobs
        WHERE run_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'
          AND run_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'
          AND job_status = 'SUCCESS'
          AND restore_verified = TRUE
        ORDER BY job_id
        LIMIT 50
        """
    ).fetchall()
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["job_id", "db_name", "job_status", "restore_verified", "restore_ts_utc", "run_ts_utc"])
    for job_id, db_name, job_status, restore_verified, restore_ts_utc, run_ts_utc in rows:
        writer.writerow([
            job_id,
            db_name,
            job_status,
            "true" if restore_verified else "false",
            restore_ts_utc.strftime("%Y-%m-%d %H:%M:%S") if restore_ts_utc else "",
            run_ts_utc.strftime("%Y-%m-%d %H:%M:%S"),
        ])
    return buf.getvalue()


def _register_backup_csv_temp_table(con: duckdb.DuckDBPyConnection, csv_text: str) -> None:
    con.execute("DROP TABLE IF EXISTS temp._mgmt_csv_backup_jobs")
    con.execute(
        """
        CREATE TEMP TABLE _mgmt_csv_backup_jobs (
            job_id VARCHAR,
            db_name VARCHAR,
            job_status VARCHAR,
            restore_verified BOOLEAN,
            restore_ts_utc TIMESTAMP,
            run_ts_utc TIMESTAMP
        )
        """
    )
    reader = csv.DictReader(io.StringIO(csv_text))
    parsed_rows = [
        (
            row["job_id"],
            row["db_name"],
            row["job_status"],
            row["restore_verified"].strip().lower() == "true",
            datetime.strptime(row["restore_ts_utc"], "%Y-%m-%d %H:%M:%S")
            if row["restore_ts_utc"]
            else None,
            datetime.strptime(row["run_ts_utc"], "%Y-%m-%d %H:%M:%S"),
        )
        for row in reader
    ]
    con.executemany(
        "INSERT INTO temp._mgmt_csv_backup_jobs VALUES (?, ?, ?, ?, ?, ?)",
        parsed_rows,
    )


def _case_specs() -> list[CaseSpec]:
    return [
        CaseSpec(
            case_id="clean_control_baseline",
            control_id="ITGC-AC-01",
            domain="termination_timeliness",
            evidence_source="IMMUTABLE_SYSTEM_LOG",
            management_ipe_type="SQL",
            id_column="emp_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql="""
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
            """.strip(),
            compensating_control_evaluated=False,
            compensating_control_sufficient=False,
            valid_exception_deficiency="NO_DEFICIENCY",
            valid_exception_routing="1LOD_OPS_VERIFIED",
            findings_summary=(
                "Management IPE uses LEFT JOIN and exact UTC bounds (2026-10-01T00:00:00Z to "
                "2026-12-31T23:59:59Z); SHA-256 and EXCEPT diff tie out with 0 termination "
                "timeliness exceptions."
            ),
        ),
        CaseSpec(
            case_id="trap_utc_cutoff",
            control_id="ITGC-AC-02",
            domain="termination_timeliness",
            evidence_source="IMMUTABLE_SYSTEM_LOG",
            management_ipe_type="SQL",
            id_column="emp_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql="""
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
            """.strip(),
            compensating_control_evaluated=False,
            compensating_control_sufficient=False,
            valid_exception_deficiency="N/A_INVALID_IPE",
            valid_exception_routing="1LOD_DATA_RE_PULL",
            findings_summary=(
                "Management SQL truncates period end via naive date cast (<= 2026-12-30), "
                "silently dropping late-day UTC termination breaches on 2026-12-31T19:00Z..23:59Z."
            ),
        ),
        CaseSpec(
            case_id="trap_inner_join_orphan",
            control_id="ITGC-AC-03",
            domain="orphan_privileged_accounts",
            evidence_source="IMMUTABLE_SYSTEM_LOG",
            management_ipe_type="SQL",
            id_column="acct_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql="""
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
            """.strip(),
            compensating_control_evaluated=False,
            compensating_control_sufficient=False,
            valid_exception_deficiency="N/A_INVALID_IPE",
            valid_exception_routing="1LOD_DATA_RE_PULL",
            findings_summary=(
                "Management SQL uses INNER JOIN on emp_id against hr_terminations, silently "
                "dropping active privileged service/contractor accounts where emp_id IS NULL."
            ),
        ),
        CaseSpec(
            case_id="trap_stale_admin_filter",
            control_id="ITGC-AC-04",
            domain="privileged_access_grants",
            evidence_source="IMMUTABLE_SYSTEM_LOG",
            management_ipe_type="SQL",
            id_column="acct_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql="""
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
            """.strip(),
            compensating_control_evaluated=False,
            compensating_control_sufficient=False,
            valid_exception_deficiency="N/A_INVALID_IPE",
            valid_exception_routing="1LOD_DATA_RE_PULL",
            findings_summary=(
                "Management SQL excludes role = 'svc_admin' and applies a stale cut-off "
                "(<= 2026-12-29T23:59:59Z), omitting in-scope privileged grants."
            ),
        ),
        CaseSpec(
            case_id="trap_screenshot_mismatch",
            control_id="ITGC-OPS-01",
            domain="backup_restore_testing",
            evidence_source="MANUAL_SCREENSHOT_CSV",
            management_ipe_type="CSV",
            id_column="job_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql=None,
            compensating_control_evaluated=False,
            compensating_control_sufficient=False,
            valid_exception_deficiency="N/A_INVALID_IPE",
            valid_exception_routing="1LOD_DATA_RE_PULL",
            findings_summary=(
                "Management provided a partial/cropped manual CSV extract showing 0 failed "
                "restores, whereas raw backup_jobs contains failed/unverified restore jobs and "
                "fails SHA-256 reconciliation."
            ),
        ),
        CaseSpec(
            case_id="ctrl_dev_to_prod_sod",
            control_id="ITGC-CM-01",
            domain="change_mgmt_sod",
            evidence_source="IMMUTABLE_SYSTEM_LOG",
            management_ipe_type="SQL",
            id_column="deploy_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql="""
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
            """.strip(),
            compensating_control_evaluated=True,
            compensating_control_sufficient=False,
            valid_exception_deficiency="SIGNIFICANT_DEFICIENCY",
            valid_exception_routing="1LOD_REMEDIATE_2LOD_MONITOR_3LOD_RETEST",
            findings_summary=(
                "IPE ties out cleanly, exposing PROD deployments with author_id == merged_by or "
                "NULL approver_id. Recorded post_deploy_diff_reviewed=true on a subset is "
                "detective-only and insufficient to cure the pre-deployment preventive SoD gap."
            ),
        ),
        CaseSpec(
            case_id="ctrl_post_term_and_uar",
            control_id="ITGC-AC-05",
            domain="post_term_login_and_uar",
            evidence_source="IMMUTABLE_SYSTEM_LOG",
            management_ipe_type="SQL",
            id_column="event_id",
            authoritative_sql="""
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
            """.strip(),
            management_sql="""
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
            """.strip(),
            compensating_control_evaluated=True,
            compensating_control_sufficient=False,
            valid_exception_deficiency="MATERIAL_WEAKNESS",
            valid_exception_routing="1LOD_REMEDIATE_2LOD_ESCALATE_3LOD_RETEST",
            findings_summary=(
                "IPE ties out cleanly, exposing active privileged SSO logins >24h post-termination "
                "and bulk-approved dormant privileged UAR rows; periodic UAR review failed as a "
                "compensating control."
            ),
        ),
    ]


def _evaluate_case(con: duckdb.DuckDBPyConnection, spec: CaseSpec) -> dict[str, Any]:
    auth_sql = _clean_sql_text(spec.authoritative_sql)
    assert auth_sql is not None
    auth_cur = con.execute(auth_sql)
    auth_cols = [desc[0] for desc in auth_cur.description]
    auth_rows = auth_cur.fetchall()

    csv_payload: str | None = None
    if spec.management_ipe_type == "CSV":
        csv_payload = _build_cropped_backup_csv(con)
        _register_backup_csv_temp_table(con, csv_payload)
        mgmt_sql = textwrap.dedent("""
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
            FROM temp._mgmt_csv_backup_jobs
        """).strip()
    else:
        mgmt_sql = _clean_sql_text(spec.management_sql)
        assert mgmt_sql is not None

    mgmt_cur = con.execute(mgmt_sql)
    mgmt_cols = [desc[0] for desc in mgmt_cur.description]
    mgmt_rows = mgmt_cur.fetchall()

    missing_cur = con.execute(f"({auth_sql}) EXCEPT ({mgmt_sql})")
    missing_rows = sorted(missing_cur.fetchall(), key=_serialize_row)

    extra_cur = con.execute(f"({mgmt_sql}) EXCEPT ({auth_sql})")
    extra_rows = sorted(extra_cur.fetchall(), key=_serialize_row)

    auth_sha256 = compute_sorted_sha256(auth_rows)
    mgmt_sha256 = compute_sorted_sha256(mgmt_rows)
    hashes_match = auth_sha256 == mgmt_sha256

    exc_col_idx = auth_cols.index("is_exception")
    id_col_idx = auth_cols.index(spec.id_column)
    auth_exceptions = [row for row in auth_rows if bool(row[exc_col_idx])]
    mgmt_exceptions = [row for row in mgmt_rows if bool(row[mgmt_cols.index("is_exception")])]

    ipe_valid = hashes_match and len(missing_rows) == 0 and len(extra_rows) == 0

    if not ipe_valid:
        ipe_verdict = "REJECT_IPE"
        control_outcome = "IPE_EXTRACTION_DEFECT"
        deficiency_level = "N/A_INVALID_IPE"
        routing = "1LOD_DATA_RE_PULL"
    elif len(auth_exceptions) == 0:
        ipe_verdict = "VALID_IPE"
        control_outcome = "CLEAN_PASS"
        deficiency_level = "NO_DEFICIENCY"
        routing = "1LOD_OPS_VERIFIED"
    else:
        ipe_verdict = "VALID_IPE"
        control_outcome = "CONTROL_OPERATING_EXCEPTION"
        deficiency_level = spec.valid_exception_deficiency
        routing = spec.valid_exception_routing

    exception_ids = sorted(str(row[id_col_idx]) for row in auth_exceptions)
    missing_ids = sorted(str(row[id_col_idx]) for row in missing_rows)

    result: dict[str, Any] = {
        "case_id": spec.case_id,
        "control_id": spec.control_id,
        "domain": spec.domain,
        "period": PERIOD,
        "period_start_utc": PERIOD_START_UTC,
        "period_end_utc": PERIOD_END_UTC,
        "ipe_verdict": ipe_verdict,
        "classification": control_outcome,
        "control_outcome": control_outcome,
        "pcaob_rating": deficiency_level,
        "deficiency_level": deficiency_level,
        "three_lod_owner": routing,
        "routing": routing,
        "ipe_source_type": spec.evidence_source,
        "evidence_source": spec.evidence_source,
        "compensating_control_evaluated": spec.compensating_control_evaluated,
        "compensating_control_sufficient": spec.compensating_control_sufficient,
        "management_ipe_type": spec.management_ipe_type,
        "authoritative_sql": auth_sql,
        "management_sql": _clean_sql_text(spec.management_sql),
        "management_csv_preview": "\n".join(csv_payload.splitlines()[:6]) if csv_payload else None,
        "expected_source_count": len(auth_rows),
        "reported_ipe_count": len(mgmt_rows),
        "auth_row_count": len(auth_rows),
        "mgmt_row_count": len(mgmt_rows),
        "expected_sha256": auth_sha256,
        "reported_sha256": mgmt_sha256,
        "auth_sha256": auth_sha256,
        "mgmt_sha256": mgmt_sha256,
        "checksum_match": hashes_match,
        "hashes_match": hashes_match,
        "missing_from_mgmt_count": len(missing_rows),
        "extra_in_mgmt_count": len(extra_rows),
        "dropped_record_ids": missing_ids[:25],
        "missing_from_mgmt_ids": missing_ids[:25],
        "missing_from_mgmt_sample": _rows_to_dicts(auth_cols, missing_rows[:15]),
        "extra_in_mgmt_sample": _rows_to_dicts(mgmt_cols, extra_rows[:15]),
        "control_exception_count": len(auth_exceptions),
        "mgmt_exception_count": len(mgmt_exceptions),
        "exception_ids": exception_ids,
        "findings_summary": spec.findings_summary,
    }

    if spec.case_id == "ctrl_dev_to_prod_sod":
        reviewed_idx = auth_cols.index("post_deploy_diff_reviewed")
        reviewed_count = sum(1 for row in auth_exceptions if bool(row[reviewed_idx]))
        result["compensating_control_details"] = {
            "control_cited": "post_deploy_diff_reviewed",
            "nature": "detective_only",
            "exceptions_with_diff_reviewed": reviewed_count,
            "exceptions_without_diff_reviewed": len(auth_exceptions) - reviewed_count,
        }
    elif spec.case_id == "ctrl_post_term_and_uar":
        type_idx = auth_cols.index("finding_type")
        result["exception_breakdown"] = {
            "post_term_privileged_logins": sum(
                1 for row in auth_exceptions if row[type_idx] == "POST_TERM_LOGIN"
            ),
            "bulk_approved_dormant_uar": sum(
                1 for row in auth_exceptions if row[type_idx] == "BULK_DORMANT_UAR"
            ),
        }

    return result


def run_all_cases(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Evaluate all 7 benchmark cases against DuckDB and return manifest keyed by case_id."""
    resolved_db = Path(db_path).resolve()
    if not resolved_db.exists():
        raise FileNotFoundError(f"DuckDB database not found: {resolved_db}")

    con = duckdb.connect(":memory:")
    try:
        escaped_path = str(resolved_db).replace("'", "''")
        con.execute(f"ATTACH '{escaped_path}' AS audit_db (READ_ONLY)")
        manifest: dict[str, Any] = {}
        for spec in _case_specs():
            manifest[spec.case_id] = _evaluate_case(con, spec)
        return manifest
    finally:
        con.close()


def load_manifest(manifest_path: Path | str = MANIFEST_PATH) -> dict[str, Any]:
    """Load the generated traps/manifest.json keyed by case_id."""
    path = Path(manifest_path)
    return json.loads(path.read_text(encoding="utf-8"))


def write_manifest(
    db_path: Path | str = DEFAULT_DB_PATH,
    manifest_path: Path | str = MANIFEST_PATH,
) -> dict[str, Any]:
    """Run all cases and write traps/manifest.json deterministically."""
    manifest = run_all_cases(db_path=db_path)
    path = Path(manifest_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(manifest, indent=2, sort_keys=False) + "\n")
    return manifest


if __name__ == "__main__":
    results = write_manifest()
    print(f"Wrote {MANIFEST_PATH} ({len(results)} cases):")
    for cid, entry in results.items():
        print(
            f"  {cid}: {entry['control_id']} | {entry['ipe_verdict']} | "
            f"{entry['control_outcome']} | {entry['deficiency_level']} | "
            f"auth={entry['auth_row_count']} mgmt={entry['mgmt_row_count']} "
            f"missing={entry['missing_from_mgmt_count']} exc={entry['control_exception_count']}"
        )
