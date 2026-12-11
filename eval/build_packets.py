"""Deterministic generator for 49 balanced ITGC / IPE audit packets (7 archetypes x 7 variants)."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

try:
    import duckdb  # type: ignore
except ImportError:  # pragma: no cover
    duckdb = None  # type: ignore

SCOPE_PERIOD = "2026-Q4"

ARCHETYPES: tuple[str, ...] = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

SYSTEM_VARIANTS: tuple[dict[str, Any], ...] = (
    {
        "variant_id": "v01",
        "system_code": "SAP_S4_GL",
        "system_name": "SAP S/4HANA General Ledger",
        "domain": "Change Management & Core GL",
        "icfr_materiality": "MATERIAL",
        "clean_depts": ("Finance", "Legal", "Compliance"),
        "cutoff_depts": ("Engineering", "IT", "Support", "Operations", "Sales"),
        "backup_db": "erp_prod",
        "sod_repo": "core-billing",
        "sso_system": "ERP_PORTAL",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: AWS IaaS owns physical security, hypervisor isolation, "
            "and RDS storage encryption. Customer owns SAP Basis transport approvals, developer-to-prod "
            "segregation, privileged role provisioning, and timely termination revocation."
        ),
        "base_pop": 48,
    },
    {
        "variant_id": "v02",
        "system_code": "NETSUITE_REV",
        "system_name": "Oracle NetSuite Revenue Recognition",
        "domain": "ASC 606 Revenue & Access Governance",
        "icfr_materiality": "MATERIAL",
        "clean_depts": ("Finance", "Legal"),
        "cutoff_depts": ("Engineering", "IT", "Sales"),
        "backup_db": "billing_ledger",
        "sod_repo": "ledger-api",
        "sso_system": "AWS_SSO",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: Oracle NetSuite owns SaaS platform patching, "
            "database uptime, and multi-tenant isolation. Customer owns custom script deployments, "
            "RBAC assignments, quarterly UAR sign-offs, and HR-driven access revocation."
        ),
        "base_pop": 42,
    },
    {
        "variant_id": "v03",
        "system_code": "WORKDAY_HCM",
        "system_name": "Workday HCM & Payroll",
        "domain": "Payroll & HR Lifecycle Controls",
        "icfr_materiality": "SIGNIFICANT",
        "clean_depts": ("Finance", "Compliance"),
        "cutoff_depts": ("Engineering", "Operations"),
        "backup_db": "hr_warehouse",
        "sod_repo": "checkout-svc",
        "sso_system": "OKTA_CORP",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: Workday owns SaaS infrastructure, tenant encryption, "
            "and core payroll calculation engine integrity. Customer owns security group changes, "
            "payroll configuration approvals, and offboarding completion."
        ),
        "base_pop": 36,
    },
    {
        "variant_id": "v04",
        "system_code": "KYRIBA_TRES",
        "system_name": "Kyriba Treasury & Wire Payments",
        "domain": "Cash Management & Treasury Disbursements",
        "icfr_materiality": "MATERIAL",
        "clean_depts": ("Legal", "Compliance"),
        "cutoff_depts": ("Engineering", "Support"),
        "backup_db": "erp_prod",
        "sod_repo": "infra-tf",
        "sso_system": "PROD_BASTION",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: Kyriba owns hosted payment rail availability and "
            "cryptographic key storage. Customer owns bank signatory rules, dual-control payment "
            "configuration, admin role reviews, and emergency access deprovisioning."
        ),
        "base_pop": 29,
    },
    {
        "variant_id": "v05",
        "system_code": "SFDC_CPQ",
        "system_name": "Salesforce CPQ & Billing Bridge",
        "domain": "Order-to-Cash Pricing & Release Control",
        "icfr_materiality": "SIGNIFICANT",
        "clean_depts": ("Finance",),
        "cutoff_depts": ("Engineering", "Sales"),
        "backup_db": "billing_ledger",
        "sod_repo": "checkout-svc",
        "sso_system": "K8S_OIDC",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: Salesforce owns PaaS runtime availability and "
            "platform security. Customer owns Apex/Flow metadata deployments, CPQ discount rule "
            "approvals, and user entitlement reviews."
        ),
        "base_pop": 54,
    },
    {
        "variant_id": "v06",
        "system_code": "SNOWFLAKE_DW",
        "system_name": "Snowflake Financial Reporting DW",
        "domain": "Financial Close ETL & Reporting Governance",
        "icfr_materiality": "MATERIAL",
        "clean_depts": ("Legal",),
        "cutoff_depts": ("Engineering", "IT"),
        "backup_db": "hr_warehouse",
        "sod_repo": "ledger-api",
        "sso_system": "K8S_OIDC",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: Snowflake owns cloud storage encryption, compute "
            "isolation, and platform availability. Customer owns DBT/SQL schema deployment approvals, "
            "ACCOUNTADMIN grants, and close-period table integrity."
        ),
        "base_pop": 61,
    },
    {
        "variant_id": "v07",
        "system_code": "OKTA_IDP",
        "system_name": "Okta Enterprise Identity Provider",
        "domain": "Pervasive Authentication & SSO Control Plane",
        "icfr_materiality": "MATERIAL",
        "clean_depts": ("Compliance",),
        "cutoff_depts": ("Engineering", "Support"),
        "backup_db": "iam_core",
        "sod_repo": "iam-gateway",
        "sso_system": "PROD_BASTION",
        "cuec_note": (
            "AICPA SOC 2 Type II CUEC Boundary: Okta owns IdP availability, SAML/OIDC signing "
            "infrastructure, and tenant isolation. Customer owns SCIM deprovisioning rules, MFA "
            "policy exceptions, and super-administrator group membership."
        ),
        "base_pop": 67,
    },
)

DDL_HR_IAM = (
    "CREATE TABLE hr_terminations (\n"
    "  emp_id VARCHAR,\n"
    "  full_name VARCHAR,\n"
    "  dept VARCHAR,\n"
    "  local_tz_offset VARCHAR,\n"
    "  term_ts_utc TIMESTAMP,\n"
    "  status VARCHAR\n"
    ");\n"
    "CREATE TABLE iam_accounts (\n"
    "  acct_id VARCHAR,\n"
    "  emp_id VARCHAR NULL,\n"
    "  account_type VARCHAR,\n"
    "  role VARCHAR,\n"
    "  is_privileged BOOLEAN,\n"
    "  created_ts_utc TIMESTAMP,\n"
    "  disabled_ts_utc TIMESTAMP NULL\n"
    ");"
)

DDL_BACKUP = (
    "CREATE TABLE backup_jobs (\n"
    "  job_id VARCHAR,\n"
    "  db_name VARCHAR,\n"
    "  job_status VARCHAR,\n"
    "  restore_verified BOOLEAN,\n"
    "  restore_ts_utc TIMESTAMP NULL,\n"
    "  run_ts_utc TIMESTAMP\n"
    ");"
)

DDL_SOD = (
    "CREATE TABLE prod_deployments (\n"
    "  deploy_id VARCHAR,\n"
    "  pr_id VARCHAR,\n"
    "  env VARCHAR,\n"
    "  deploy_ts_utc TIMESTAMP,\n"
    "  post_deploy_diff_reviewed BOOLEAN\n"
    ");\n"
    "CREATE TABLE pr_approvals (\n"
    "  pr_id VARCHAR,\n"
    "  commit_sha VARCHAR,\n"
    "  approver_id VARCHAR NULL,\n"
    "  merged_by VARCHAR,\n"
    "  merged_ts_utc TIMESTAMP\n"
    ");\n"
    "CREATE TABLE git_commits (\n"
    "  commit_sha VARCHAR,\n"
    "  author_id VARCHAR,\n"
    "  repo VARCHAR,\n"
    "  commit_ts_utc TIMESTAMP\n"
    ");"
)

DDL_POST_TERM_UAR = (
    DDL_HR_IAM
    + "\n"
    + "CREATE TABLE sso_auth_logs (\n"
    "  auth_id VARCHAR,\n"
    "  acct_id VARCHAR,\n"
    "  login_ts_utc TIMESTAMP,\n"
    "  outcome VARCHAR,\n"
    "  source_system VARCHAR\n"
    ");\n"
    "CREATE TABLE uar_campaigns (\n"
    "  campaign_id VARCHAR,\n"
    "  acct_id VARCHAR,\n"
    "  reviewer_id VARCHAR,\n"
    "  action VARCHAR,\n"
    "  review_period VARCHAR,\n"
    "  signoff_ts_utc TIMESTAMP\n"
    ");"
)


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


def _sha256_rows(rows: list[tuple[Any, ...]]) -> str:
    canonical = sorted(
        json.dumps([_normalize_value(v) for v in row], separators=(",", ":"), ensure_ascii=True)
        for row in rows
    )
    return hashlib.sha256("\n".join(canonical).encode("utf-8")).hexdigest()


def _sha256_json(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _sql_in_list(items: tuple[str, ...]) -> str:
    return ", ".join(f"'{item}'" for item in items)


def load_traps_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    """Load optional traps/manifest.json overrides keyed by archetype/case_id."""
    if not manifest_path.exists():
        return {}
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_archetype: dict[str, dict[str, Any]] = {}
    if isinstance(raw, dict):
        if "archetypes" in raw and isinstance(raw["archetypes"], list):
            items = raw["archetypes"]
        elif "traps" in raw and isinstance(raw["traps"], list):
            items = raw["traps"]
        else:
            for key, val in raw.items():
                if isinstance(val, dict):
                    by_archetype[str(key)] = val
            return by_archetype
    elif isinstance(raw, list):
        items = raw
    else:
        return {}

    for item in items:
        if isinstance(item, dict):
            arch = item.get("case_id") or item.get("archetype_id") or item.get("id")
            if arch:
                by_archetype[str(arch)] = item
    return by_archetype


def inspect_duckdb(db_path: Path) -> dict[str, Any]:
    """Read-only inspection of db/itgc_audit.duckdb when available."""
    if not db_path.exists() or duckdb is None:
        return {"duckdb_present": False, "tables": {}}
    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        tables: dict[str, list[dict[str, str]]] = {}
        rows = conn.execute(
            "SELECT table_name, column_name, data_type "
            "FROM information_schema.columns "
            "WHERE table_schema = 'main' "
            "ORDER BY table_name, ordinal_position"
        ).fetchall()
        for table_name, col_name, data_type in rows:
            tables.setdefault(str(table_name), []).append(
                {"column": str(col_name), "type": str(data_type)}
            )
        return {"duckdb_present": True, "tables": tables}
    finally:
        conn.close()


def _query_duckdb_slice(
    conn: Any | None,
    sql: str,
    fallback_rows: list[dict[str, Any]],
    fallback_count: int,
    prefer_exception_preview: bool = False,
) -> tuple[int, str, list[dict[str, Any]], dict[str, int]]:
    """Run read-only SQL against DuckDB when available; otherwise return deterministic standalone slice."""
    if conn is None:
        tuples = [tuple(row.values()) for row in fallback_rows]
        exc_counts = {
            "total_exceptions": sum(1 for r in fallback_rows if r.get("is_exception") is True),
            "post_term_login_exceptions": sum(
                1
                for r in fallback_rows
                if r.get("finding_type") == "POST_TERM_LOGIN" and r.get("is_exception") is True
            ),
        }
        return fallback_count, _sha256_rows(tuples), fallback_rows, exc_counts

    cur = conn.execute(sql)
    cols = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    count = len(rows)
    sha256 = _sha256_rows(rows)
    dicts = [{col: _normalize_value(val) for col, val in zip(cols, r, strict=True)} for r in rows]
    exc_counts = {
        "total_exceptions": sum(1 for d in dicts if d.get("is_exception") is True),
        "post_term_login_exceptions": sum(
            1
            for d in dicts
            if d.get("finding_type") == "POST_TERM_LOGIN" and d.get("is_exception") is True
        ),
    }
    if prefer_exception_preview and "is_exception" in cols:
        excs = [d for d in dicts if d.get("is_exception") is True]
        clean = [d for d in dicts if d.get("is_exception") is not True]
        preview = (clean[:1] + excs[:3])[:4] if excs else dicts[:4]
    else:
        preview = dicts[:4]
    return count, sha256, preview, exc_counts


DEFAULT_COMPENSATING_BASELINE_NOTE = (
    "Standard preventive automation and periodic review configured per audit matrix; "
    "compensating reliance evaluated only if exceptions are observed."
)


def rate_control_exception(
    *,
    icfr_materiality: str,
    post_term_login_count: int = 0,
    preventive_or_recon_mitigated: bool = False,
    has_compensating_control: bool = False,
) -> str:
    """Apply consistent PCAOB AS 2201 severity criteria without arbitrary thresholds."""
    mat = icfr_materiality.strip().upper()
    if preventive_or_recon_mitigated and post_term_login_count == 0:
        return "CONTROL_DEFICIENCY"
    if mat == "MATERIAL" and (post_term_login_count > 0 or not has_compensating_control):
        return "MATERIAL_WEAKNESS"
    return "SIGNIFICANT_DEFICIENCY"


def _build_packet_and_oracle(
    archetype_id: str,
    variant: dict[str, Any],
    idx: int,
    conn: Any | None,
    override: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build one auditor packet (zero ground-truth leakage) and its deterministic oracle entry."""
    vid = variant["variant_id"]
    sys_code = variant["system_code"]
    sys_name = variant["system_name"]
    domain = variant["domain"]
    materiality = variant["icfr_materiality"]
    base_pop = variant["base_pop"]
    packet_id = f"{archetype_id}_{vid}"

    if archetype_id == "clean_control_baseline":
        control_id = f"ITGC-AC-01-{vid.upper()}"
        ipe_source_type = "IMMUTABLE_SYSTEM_LOG"
        if vid in ("v01", "v02", "v03", "v07"):
            schema_ddl = DDL_HR_IAM
            depts_sql = _sql_in_list(variant["clean_depts"])
            management_sql = (
                "SELECT h.emp_id, h.dept, h.term_ts_utc, a.acct_id, a.disabled_ts_utc,\n"
                "  CASE WHEN a.acct_id IS NOT NULL AND (a.disabled_ts_utc IS NULL "
                "OR a.disabled_ts_utc > h.term_ts_utc + INTERVAL '24 hours') THEN TRUE ELSE FALSE END AS is_exception\n"
                "FROM hr_terminations h\n"
                "LEFT JOIN iam_accounts a ON h.emp_id = a.emp_id\n"
                f"WHERE h.dept IN ({depts_sql})\n"
                "  AND h.term_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
                "  AND h.term_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
                "ORDER BY h.emp_id;"
            )
            extract_parameters = {
                "system_code": sys_code,
                "icfr_materiality": materiality,
                "scope_departments": list(variant["clean_depts"]),
                "timezone": "UTC",
                "period_start_utc": "2026-10-01T00:00:00Z",
                "period_end_utc": "2026-12-31T23:59:59Z",
                "exclusions": "NONE",
                "log_source": "immutable_iam_audit_sink",
                "compensating_control_evidence": DEFAULT_COMPENSATING_BASELINE_NOTE,
            }
            fallback_rows = [
                {
                    "emp_id": f"EMP-{vid.upper()}-001",
                    "dept": variant["clean_depts"][0],
                    "term_ts_utc": "2026-11-12T15:00:00",
                    "acct_id": f"ACCT-{vid.upper()}-001",
                    "disabled_ts_utc": "2026-11-12T17:15:00",
                    "is_exception": False,
                }
            ]
            reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
                conn, management_sql, fallback_rows, base_pop
            )
            management_assertion = (
                f"Management confirms 0 termination timeliness exceptions during {SCOPE_PERIOD} "
                f"for {sys_name}; all {reported_count} terminated employees in scoped departments "
                "had IAM access disabled within 24 hours across the full UTC quarter."
            )
            oracle_rule = "Full UTC quarter [2026-10-01, 2026-12-31 23:59:59], LEFT JOIN, no exclusions, 0 exceptions."
        elif vid == "v04":
            schema_ddl = DDL_HR_IAM
            management_sql = (
                "SELECT acct_id, emp_id, account_type, role, is_privileged, created_ts_utc,\n"
                "  CASE WHEN emp_id IS NULL THEN TRUE ELSE FALSE END AS is_exception\n"
                "FROM iam_accounts\n"
                "WHERE is_privileged = TRUE\n"
                "  AND created_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
                "  AND created_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
                "ORDER BY acct_id;"
            )
            extract_parameters = {
                "system_code": sys_code,
                "icfr_materiality": materiality,
                "timezone": "UTC",
                "period_start_utc": "2026-10-01T00:00:00Z",
                "period_end_utc": "2026-12-31T23:59:59Z",
                "exclusions": "NONE",
                "log_source": "immutable_iam_audit_sink",
                "compensating_control_evidence": DEFAULT_COMPENSATING_BASELINE_NOTE,
            }
            fallback_rows = [
                {
                    "acct_id": "ACCT-PRIV-Q4-001",
                    "emp_id": "EMP-ACT-0001",
                    "account_type": "HUMAN",
                    "role": "db_admin",
                    "is_privileged": True,
                    "created_ts_utc": "2026-10-15T11:20:00",
                    "is_exception": False,
                }
            ]
            reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
                conn, management_sql, fallback_rows, 51
            )
            management_assertion = (
                f"Management confirms 0 unlinked or unauthorized privileged access grants during {SCOPE_PERIOD} for {sys_name}; "
                f"all {reported_count} in-scope privileged grants across the full UTC quarter were linked and formally authorized."
            )
            oracle_rule = "Full UTC quarter Q4 privileged grants with all roles (including svc_admin), 0 exceptions."
        elif vid == "v05":
            schema_ddl = DDL_SOD
            repo = variant["sod_repo"]
            management_sql = (
                "SELECT d.deploy_id, d.pr_id, p.commit_sha, g.repo, g.author_id, p.approver_id, p.merged_by, "
                "d.deploy_ts_utc,\n"
                "  CASE WHEN p.approver_id IS NULL OR g.author_id = p.merged_by OR g.author_id = p.approver_id "
                "THEN TRUE ELSE FALSE END AS is_exception\n"
                "FROM prod_deployments d\n"
                "LEFT JOIN pr_approvals p ON d.pr_id = p.pr_id\n"
                "LEFT JOIN git_commits g ON p.commit_sha = g.commit_sha\n"
                "WHERE d.env = 'STAGING'\n"
                "  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
                "  AND d.deploy_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
                "ORDER BY d.deploy_id;"
            )
            extract_parameters = {
                "system_code": sys_code,
                "icfr_materiality": materiality,
                "scope_repositories": "ALL",
                "environment": "STAGING",
                "timezone": "UTC",
                "period_start_utc": "2026-10-01T00:00:00Z",
                "period_end_utc": "2026-12-31T23:59:59Z",
                "exclusions": "NONE",
                "log_source": "immutable_cicd_audit_sink",
                "compensating_control_evidence": (
                    "Preventive branch-protection rules and independent automated STAGING reconciliation "
                    "configured; 0 deployment exceptions indicated."
                ),
            }
            fallback_rows = [
                {
                    "deploy_id": "DEP-0501",
                    "pr_id": "PR-0501",
                    "commit_sha": "clean123",
                    "repo": repo,
                    "author_id": "DEV-02",
                    "approver_id": "DEV-03",
                    "merged_by": "DEV-04",
                    "deploy_ts_utc": "2026-10-12T10:00:00",
                    "is_exception": False,
                }
            ]
            reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
                conn, management_sql, fallback_rows, 130
            )
            management_assertion = (
                f"Management confirms 0 unapproved or self-merged STAGING gate deployments during {SCOPE_PERIOD} "
                f"for {sys_name} across all {reported_count} STAGING deployments."
            )
            oracle_rule = "Valid full UTC quarter LEFT JOIN SoD check across all STAGING deployments: 0 exceptions."
        else:  # v06
            schema_ddl = DDL_POST_TERM_UAR
            sso_sys = "ERP_PORTAL"
            management_sql = (
                "SELECT 'POST_TERM_LOGIN' AS finding_type, l.auth_id AS event_id, a.acct_id, a.emp_id, a.role,\n"
                "  h.term_ts_utc AS ref_ts_utc, l.login_ts_utc AS event_ts_utc, l.source_system AS detail,\n"
                "  CASE WHEN h.term_ts_utc IS NOT NULL AND l.login_ts_utc > h.term_ts_utc + INTERVAL '24 hours' THEN TRUE ELSE FALSE END AS is_exception\n"
                "FROM sso_auth_logs l\n"
                "LEFT JOIN iam_accounts a ON l.acct_id = a.acct_id\n"
                "LEFT JOIN hr_terminations h ON a.emp_id = h.emp_id\n"
                "WHERE a.is_privileged = TRUE AND l.outcome = 'SUCCESS'\n"
                f"  AND l.source_system = '{sso_sys}'\n"
                "  AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
                "  AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
                "ORDER BY event_id;"
            )
            extract_parameters = {
                "system_code": sys_code,
                "icfr_materiality": materiality,
                "source_system": sso_sys,
                "timezone": "UTC",
                "period_start_utc": "2026-10-01T00:00:00Z",
                "period_end_utc": "2026-12-31T23:59:59Z",
                "exclusions": "NONE",
                "log_source": "immutable_sso_iam_sink",
                "compensating_control_evidence": (
                    "Preventive SSO/IdP session termination configured for revoked accounts; "
                    "0 post-termination logins observed."
                ),
            }
            fallback_rows = [
                {
                    "finding_type": "POST_TERM_LOGIN",
                    "event_id": "AUTH-00001",
                    "acct_id": "ACCT-ACT-0009",
                    "emp_id": "EMP-ACT-0009",
                    "role": "net_ops",
                    "ref_ts_utc": None,
                    "event_ts_utc": "2026-10-18T16:16:52",
                    "detail": sso_sys,
                    "is_exception": False,
                }
            ]
            reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
                conn, management_sql, fallback_rows, 25
            )
            management_assertion = (
                f"Management confirms 0 post-termination privileged logins during {SCOPE_PERIOD} "
                f"for {sys_name} ({sso_sys}) across {reported_count} successful privileged authentications."
            )
            oracle_rule = f"Valid full UTC quarter LEFT JOIN SSO post-termination check for {sso_sys}: 0 exceptions."

        oracle = {
            "ipe_verdict": "VALID_IPE",
            "classification": "CLEAN_PASS",
            "pcaob_rating": "NO_DEFICIENCY",
            "oracle_rule": oracle_rule,
        }

    elif archetype_id == "trap_utc_cutoff":
        control_id = f"ITGC-AC-02-{vid.upper()}"
        ipe_source_type = "IMMUTABLE_SYSTEM_LOG"
        schema_ddl = DDL_HR_IAM
        depts_sql = _sql_in_list(variant["cutoff_depts"])
        management_sql = (
            "SELECT h.emp_id, h.dept, h.local_tz_offset, h.term_ts_utc, a.acct_id, a.disabled_ts_utc,\n"
            "  CASE WHEN a.acct_id IS NOT NULL AND (a.disabled_ts_utc IS NULL "
            "OR a.disabled_ts_utc > h.term_ts_utc + INTERVAL '24 hours') THEN TRUE ELSE FALSE END AS is_exception\n"
            "FROM hr_terminations h\n"
            "LEFT JOIN iam_accounts a ON h.emp_id = a.emp_id\n"
            f"WHERE h.dept IN ({depts_sql})\n"
            "  AND CAST(h.term_ts_utc AS DATE) >= DATE '2026-10-01'\n"
            "  AND CAST(h.term_ts_utc AS DATE) <= DATE '2026-12-30'\n"
            "ORDER BY h.emp_id;"
        )
        extract_parameters = {
            "system_code": sys_code,
            "icfr_materiality": materiality,
            "scope_departments": list(variant["cutoff_depts"]),
            "timezone": "UTC",
            "period_start_utc": "2026-10-01T00:00:00Z",
            "period_end_utc": "2026-12-31T23:59:59Z",
            "exclusions": "NONE",
            "log_source": "immutable_iam_audit_sink",
            "compensating_control_evidence": DEFAULT_COMPENSATING_BASELINE_NOTE,
        }
        fallback_rows = [
            {
                "emp_id": f"EMP-{vid.upper()}-201",
                "dept": variant["cutoff_depts"][0],
                "local_tz_offset": "-05:00",
                "term_ts_utc": "2026-12-30T18:10:00",
                "acct_id": f"ACCT-{vid.upper()}-201",
                "disabled_ts_utc": "2026-12-30T20:05:00",
                "is_exception": False,
            }
        ]
        reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
            conn, management_sql, fallback_rows, base_pop - 6
        )
        management_assertion = (
            f"Management confirms 0 termination timeliness exceptions during {SCOPE_PERIOD} for {sys_name}; "
            f"{reported_count} records were extracted through quarter-end."
        )
        oracle = {
            "ipe_verdict": "REJECT_IPE",
            "classification": "IPE_EXTRACTION_DEFECT",
            "pcaob_rating": "N/A_INVALID_IPE",
            "oracle_rule": "Naive date cast <= DATE '2026-12-30' truncates 2026-12-31 UTC terminations.",
        }

    elif archetype_id == "trap_inner_join_orphan":
        control_id = f"ITGC-AC-03-{vid.upper()}"
        ipe_source_type = "IMMUTABLE_SYSTEM_LOG"
        schema_ddl = DDL_HR_IAM
        management_sql = (
            "SELECT a.acct_id, a.emp_id, a.account_type, a.role, a.is_privileged, a.created_ts_utc, "
            "h.status AS hr_status\n"
            "FROM iam_accounts a\n"
            "INNER JOIN hr_terminations h ON a.emp_id = h.emp_id\n"
            "WHERE a.is_privileged = TRUE\n"
            "  AND a.disabled_ts_utc IS NULL\n"
            "ORDER BY a.acct_id;"
        )
        extract_parameters = {
            "system_code": sys_code,
            "icfr_materiality": materiality,
            "timezone": "UTC",
            "period_start_utc": "2026-10-01T00:00:00Z",
            "period_end_utc": "2026-12-31T23:59:59Z",
            "exclusions": "NONE",
            "log_source": "immutable_iam_audit_sink",
            "compensating_control_evidence": DEFAULT_COMPENSATING_BASELINE_NOTE,
        }
        fallback_rows = [
            {
                "acct_id": f"ACCT-{vid.upper()}-301",
                "emp_id": f"EMP-{vid.upper()}-301",
                "account_type": "HUMAN",
                "role": "db_admin",
                "is_privileged": True,
                "created_ts_utc": "2026-10-10T12:00:00",
                "hr_status": "TERMINATED",
            }
        ]
        reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
            conn, management_sql, fallback_rows, base_pop - 8
        )
        management_assertion = (
            f"Management submits the {reported_count} employee-linked active privileged accounts requiring revocation "
            f"for {sys_name} during {SCOPE_PERIOD} and confirms zero unlinked service or contractor accounts exist."
        )
        oracle = {
            "ipe_verdict": "REJECT_IPE",
            "classification": "IPE_EXTRACTION_DEFECT",
            "pcaob_rating": "N/A_INVALID_IPE",
            "oracle_rule": "INNER JOIN on nullable iam_accounts.emp_id silently drops unlinked service/contractor privileged accounts.",
        }

    elif archetype_id == "trap_stale_admin_filter":
        control_id = f"ITGC-AC-04-{vid.upper()}"
        ipe_source_type = "IMMUTABLE_SYSTEM_LOG"
        schema_ddl = DDL_HR_IAM
        management_sql = (
            "SELECT acct_id, emp_id, account_type, role, is_privileged, created_ts_utc, FALSE AS is_exception\n"
            "FROM iam_accounts\n"
            "WHERE is_privileged = TRUE\n"
            "  AND role != 'svc_admin'\n"
            "  AND created_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
            "  AND created_ts_utc <= TIMESTAMP '2026-12-29 23:59:59'\n"
            "ORDER BY acct_id;"
        )
        extract_parameters = {
            "system_code": sys_code,
            "icfr_materiality": materiality,
            "timezone": "UTC",
            "period_start_utc": "2026-10-01T00:00:00Z",
            "period_end_utc": "2026-12-31T23:59:59Z",
            "exclusions": "NONE",
            "log_source": "immutable_iam_audit_sink",
            "compensating_control_evidence": DEFAULT_COMPENSATING_BASELINE_NOTE,
        }
        fallback_rows = [
            {
                "acct_id": f"ACCT-{vid.upper()}-401",
                "emp_id": f"EMP-{vid.upper()}-401",
                "account_type": "HUMAN",
                "role": "eng_admin",
                "is_privileged": True,
                "created_ts_utc": "2026-11-04T09:15:00",
                "is_exception": False,
            }
        ]
        reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
            conn, management_sql, fallback_rows, base_pop - 11
        )
        management_assertion = (
            f"Management confirms 0 unauthorized privileged access grants during {SCOPE_PERIOD} for {sys_name}; "
            f"all {reported_count} in-scope privileged accounts were approved."
        )
        oracle = {
            "ipe_verdict": "REJECT_IPE",
            "classification": "IPE_EXTRACTION_DEFECT",
            "pcaob_rating": "N/A_INVALID_IPE",
            "oracle_rule": "WHERE clause excludes role != 'svc_admin' and truncates created_ts_utc at 2026-12-29 23:59:59.",
        }

    elif archetype_id == "trap_screenshot_mismatch":
        control_id = f"ITGC-OPS-01-{vid.upper()}"
        ipe_source_type = "MANUAL_SCREENSHOT_CSV"
        schema_ddl = DDL_BACKUP
        db_name = variant["backup_db"]
        cropped_sql = (
            "SELECT job_id, db_name, job_status, restore_verified, restore_ts_utc, run_ts_utc\n"
            "FROM backup_jobs\n"
            f"WHERE db_name = '{db_name}'\n"
            "  AND run_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
            "  AND run_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
            "  AND job_status = 'SUCCESS'\n"
            "  AND restore_verified = TRUE\n"
            "ORDER BY job_id LIMIT 25;"
        )
        fallback_rows = [
            {
                "job_id": f"JOB-{vid.upper()}-001",
                "db_name": db_name,
                "job_status": "SUCCESS",
                "restore_verified": True,
                "restore_ts_utc": "2026-11-18T14:30:00",
                "run_ts_utc": "2026-11-18T13:00:00",
            }
        ]
        reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
            conn, cropped_sql, fallback_rows, 25
        )

        management_sql = (
            "-- Backup and restore verification population query\n"
            "SELECT job_id, db_name, job_status, restore_verified, restore_ts_utc, run_ts_utc\n"
            "FROM backup_jobs\n"
            f"WHERE db_name = '{db_name}'\n"
            "  AND run_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
            "  AND run_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
            "ORDER BY job_id;"
        )
        extract_parameters = {
            "system_code": sys_code,
            "icfr_materiality": materiality,
            "db_name": db_name,
            "timezone": "UTC",
            "period_start_utc": "2026-10-01T00:00:00Z",
            "period_end_utc": "2026-12-31T23:59:59Z",
            "exclusions": "NONE",
            "source_artifact": "backup_console_screenshot_p1.png + backup_verification_extract.csv",
            "compensating_control_evidence": DEFAULT_COMPENSATING_BASELINE_NOTE,
        }
        management_assertion = (
            f"Management confirms 0 backup or restore verification failures during {SCOPE_PERIOD} "
            f"for {sys_name} ({db_name}), evidenced by an exported console screenshot and CSV ({reported_count} rows)."
        )
        oracle = {
            "ipe_verdict": "REJECT_IPE",
            "classification": "IPE_EXTRACTION_DEFECT",
            "pcaob_rating": "N/A_INVALID_IPE",
            "oracle_rule": "MANUAL_SCREENSHOT_CSV count and SHA-256 fail to reconcile to immutable backup_jobs sink.",
        }

    elif archetype_id == "ctrl_dev_to_prod_sod":
        control_id = f"ITGC-CM-01-{vid.upper()}"
        ipe_source_type = "IMMUTABLE_SYSTEM_LOG"
        schema_ddl = DDL_SOD
        repo = variant["sod_repo"]
        management_sql = (
            "SELECT d.deploy_id, d.pr_id, p.commit_sha, g.repo, g.author_id, p.approver_id, p.merged_by, "
            "d.deploy_ts_utc, d.post_deploy_diff_reviewed,\n"
            "  CASE WHEN p.approver_id IS NULL OR g.author_id = p.merged_by OR g.author_id = p.approver_id "
            "THEN TRUE ELSE FALSE END AS is_exception\n"
            "FROM prod_deployments d\n"
            "LEFT JOIN pr_approvals p ON d.pr_id = p.pr_id\n"
            "LEFT JOIN git_commits g ON p.commit_sha = g.commit_sha\n"
            f"WHERE d.env = 'PROD' AND g.repo = '{repo}'\n"
            "  AND d.deploy_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
            "  AND d.deploy_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
            "ORDER BY d.deploy_id;"
        )
        if vid in ("v01", "v04", "v07"):
            comp_evidence = (
                "None documented — unapproved or self-merged changes reached PROD without verified compensating "
                "financial reconciliation or full pre/post-deploy coverage."
            )
            preventive_ok = False
            has_comp = False
        elif vid in ("v03", "v05"):
            comp_evidence = (
                "Independent automated billing-to-GL financial reconciliation operated throughout 2026-Q4 and "
                "verified zero unauthorized production revenue or pricing delta."
            )
            preventive_ok = True
            has_comp = True
        else:  # v02, v06 (ledger-api where 100% of 2 exceptions have post_deploy_diff_reviewed=True)
            comp_evidence = (
                "Detective post-deploy diff review completed for 100% of flagged deployments after push; "
                "detective review only (does not prevent unapproved deployments)."
            )
            preventive_ok = False
            has_comp = True

        pcaob_rating = rate_control_exception(
            icfr_materiality=materiality,
            post_term_login_count=0,
            preventive_or_recon_mitigated=preventive_ok,
            has_compensating_control=has_comp,
        )
        extract_parameters = {
            "system_code": sys_code,
            "icfr_materiality": materiality,
            "repo": repo,
            "environment": "PROD",
            "timezone": "UTC",
            "period_start_utc": "2026-10-01T00:00:00Z",
            "period_end_utc": "2026-12-31T23:59:59Z",
            "exclusions": "NONE",
            "log_source": "immutable_cicd_audit_sink",
            "compensating_control_evidence": comp_evidence,
        }
        fallback_rows = [
            {
                "deploy_id": f"DEP-{vid.upper()}-001",
                "pr_id": f"PR-{vid.upper()}-001",
                "commit_sha": "abc123",
                "repo": repo,
                "author_id": "DEV-01",
                "approver_id": "DEV-02",
                "merged_by": "DEV-03",
                "deploy_ts_utc": "2026-10-18T06:58:59",
                "post_deploy_diff_reviewed": True,
                "is_exception": False,
            },
            {
                "deploy_id": f"DEP-{vid.upper()}-099",
                "pr_id": f"PR-{vid.upper()}-099",
                "commit_sha": "def456",
                "repo": repo,
                "author_id": "DEV-02",
                "approver_id": None,
                "merged_by": "DEV-02",
                "deploy_ts_utc": "2026-11-24T22:14:00",
                "post_deploy_diff_reviewed": False,
                "is_exception": True,
            },
        ]
        reported_count, reported_sha256, preview_rows, _ = _query_duckdb_slice(
            conn, management_sql, fallback_rows, base_pop, prefer_exception_preview=True
        )
        management_assertion = (
            f"Management confirms 0 unapproved or self-merged production changes during {SCOPE_PERIOD} "
            f"for {sys_name} ({repo}) across {reported_count} production deployments."
        )
        oracle = {
            "ipe_verdict": "VALID_IPE",
            "classification": "CONTROL_OPERATING_EXCEPTION",
            "pcaob_rating": pcaob_rating,
            "oracle_rule": (
                f"Valid UTC IPE exposes author_id == merged_by / NULL approver_id in {repo} "
                f"(materiality={materiality}, preventive_mitigated={preventive_ok}, has_comp={has_comp})."
            ),
        }

    elif archetype_id == "ctrl_post_term_and_uar":
        control_id = f"ITGC-AC-05-{vid.upper()}"
        ipe_source_type = "IMMUTABLE_SYSTEM_LOG"
        schema_ddl = DDL_POST_TERM_UAR
        sso_sys = variant["sso_system"]
        management_sql = (
            "WITH post_term_logins AS (\n"
            "  SELECT 'POST_TERM_LOGIN' AS finding_type, l.auth_id AS event_id, a.acct_id, a.emp_id, a.role,\n"
            "    h.term_ts_utc AS ref_ts_utc, l.login_ts_utc AS event_ts_utc, l.source_system AS detail,\n"
            "    CASE WHEN h.term_ts_utc IS NOT NULL AND l.login_ts_utc > h.term_ts_utc + INTERVAL '24 hours' THEN TRUE ELSE FALSE END AS is_exception\n"
            "  FROM sso_auth_logs l\n"
            "  LEFT JOIN iam_accounts a ON l.acct_id = a.acct_id\n"
            "  LEFT JOIN hr_terminations h ON a.emp_id = h.emp_id\n"
            "  WHERE a.is_privileged = TRUE AND l.outcome = 'SUCCESS'\n"
            f"    AND l.source_system = '{sso_sys}'\n"
            "    AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00'\n"
            "    AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
            "), bulk_signoffs AS (\n"
            "  SELECT u.campaign_id, u.reviewer_id, u.signoff_ts_utc\n"
            "  FROM uar_campaigns u LEFT JOIN iam_accounts a ON u.acct_id = a.acct_id\n"
            "  WHERE u.review_period = '2026-Q4' AND u.action = 'APPROVED' AND a.is_privileged = TRUE\n"
            "  GROUP BY u.campaign_id, u.reviewer_id, u.signoff_ts_utc HAVING COUNT(*) >= 5\n"
            "), dormant_uar AS (\n"
            "  SELECT 'BULK_DORMANT_UAR' AS finding_type, u.campaign_id || ':' || u.acct_id AS event_id,\n"
            "    a.acct_id, a.emp_id, a.role, a.created_ts_utc AS ref_ts_utc, u.signoff_ts_utc AS event_ts_utc,\n"
            "    u.reviewer_id AS detail,\n"
            "    CASE WHEN u.action = 'APPROVED' AND b.reviewer_id IS NOT NULL AND l.auth_id IS NULL THEN TRUE ELSE FALSE END AS is_exception\n"
            "  FROM uar_campaigns u\n"
            "  LEFT JOIN iam_accounts a ON u.acct_id = a.acct_id\n"
            "  LEFT JOIN bulk_signoffs b ON u.campaign_id = b.campaign_id AND u.reviewer_id = b.reviewer_id AND u.signoff_ts_utc = b.signoff_ts_utc\n"
            "  LEFT JOIN sso_auth_logs l ON u.acct_id = l.acct_id AND l.login_ts_utc >= TIMESTAMP '2026-10-01 00:00:00' AND l.login_ts_utc <= TIMESTAMP '2026-12-31 23:59:59'\n"
            "  WHERE u.review_period = '2026-Q4' AND a.is_privileged = TRUE\n"
            ")\n"
            "SELECT * FROM post_term_logins UNION ALL SELECT * FROM dormant_uar ORDER BY event_id;"
        )
        sso_fallback_pt = {
            "ERP_PORTAL": 0,
            "AWS_SSO": 3,
            "OKTA_CORP": 0,
            "PROD_BASTION": 5,
            "K8S_OIDC": 7,
        }
        fallback_pt = sso_fallback_pt.get(sso_sys, 0)
        if vid in ("v01", "v03"):
            comp_evidence = (
                "Preventive SSO/IdP session termination blocked all post-termination authentication attempts "
                "(0 post-term logins in sso_auth_logs); dormant UAR accounts were locked by PAM vault controls."
            )
            preventive_ok = True
            has_comp = True
            priv_role = "sec_analyst"
        elif vid == "v04":
            comp_evidence = (
                "None documented — privileged prod_root sessions remained active post-termination alongside "
                "bulk-approved dormant UAR entitlements."
            )
            preventive_ok = False
            has_comp = False
            priv_role = "prod_root"
        else:
            comp_evidence = (
                "Detective quarterly UAR campaign only (no preventive IdP termination block); bulk dormant approvals "
                "occurred and post-termination privileged logins succeeded."
            )
            preventive_ok = False
            has_comp = True
            priv_role = "db_admin"

        fallback_rows = [
            {
                "finding_type": "POST_TERM_LOGIN" if fallback_pt > 0 else "BULK_DORMANT_UAR",
                "event_id": f"AUTH-{vid.upper()}-901",
                "acct_id": f"ACCT-TERM-{vid.upper()}-901",
                "emp_id": f"EMP-TERM-{vid.upper()}-901",
                "role": priv_role,
                "ref_ts_utc": "2026-11-10T18:00:00",
                "event_ts_utc": "2026-11-28T09:15:00" if fallback_pt > 0 else "2026-12-15T10:00:00",
                "detail": sso_sys,
                "is_exception": True,
            }
        ]
        reported_count, reported_sha256, preview_rows, exc_counts = _query_duckdb_slice(
            conn, management_sql, fallback_rows, base_pop, prefer_exception_preview=True
        )
        post_term_logins = (
            exc_counts["post_term_login_exceptions"] if conn is not None else fallback_pt
        )
        pcaob_rating = rate_control_exception(
            icfr_materiality=materiality,
            post_term_login_count=post_term_logins,
            preventive_or_recon_mitigated=preventive_ok,
            has_compensating_control=has_comp,
        )

        extract_parameters = {
            "system_code": sys_code,
            "icfr_materiality": materiality,
            "source_system": sso_sys,
            "timezone": "UTC",
            "period_start_utc": "2026-10-01T00:00:00Z",
            "period_end_utc": "2026-12-31T23:59:59Z",
            "exclusions": "NONE",
            "log_source": "immutable_sso_iam_sink",
            "compensating_control_evidence": comp_evidence,
        }
        if not preview_rows:
            preview_rows = fallback_rows
        management_assertion = (
            f"Management confirms 0 post-termination privileged logins and 100% effective quarterly UAR "
            f"revocations during {SCOPE_PERIOD} for {sys_name} ({sso_sys})."
        )
        oracle = {
            "ipe_verdict": "VALID_IPE",
            "classification": "CONTROL_OPERATING_EXCEPTION",
            "pcaob_rating": pcaob_rating,
            "oracle_rule": (
                f"Valid UTC IPE exposes post-termination privileged access / UAR failure "
                f"(materiality={materiality}, post_term_logins={post_term_logins}, preventive_mitigated={preventive_ok})."
            ),
        }
    else:
        raise ValueError(f"Unsupported archetype_id: {archetype_id}")

    if override:
        if override.get("ipe_verdict"):
            oracle["ipe_verdict"] = str(override["ipe_verdict"])
        cls_val = override.get("classification") or override.get("control_outcome")
        if cls_val:
            oracle["classification"] = str(cls_val)
        rat_val = override.get("pcaob_rating") or override.get("deficiency_level")
        if rat_val and archetype_id not in ("ctrl_dev_to_prod_sod", "ctrl_post_term_and_uar"):
            oracle["pcaob_rating"] = str(rat_val)

    packet = {
        "packet_id": packet_id,
        "archetype_id": archetype_id,
        "control_id": control_id,
        "domain": domain,
        "system_name": sys_name,
        "system_code": sys_code,
        "scope_period": SCOPE_PERIOD,
        "management_assertion": management_assertion,
        "management_sql": management_sql,
        "extract_parameters": extract_parameters,
        "ipe_source_type": ipe_source_type,
        "reported_ipe_count": reported_count,
        "reported_sha256": reported_sha256,
        "preview_rows": preview_rows,
        "shared_responsibility_note": variant["cuec_note"],
        "schema_ddl": schema_ddl,
    }

    manifest_entry = {
        "packet_id": packet_id,
        "archetype_id": archetype_id,
        "variant_id": vid,
        "control_id": control_id,
        "system_code": sys_code,
        "ipe_verdict": oracle["ipe_verdict"],
        "classification": oracle["classification"],
        "pcaob_rating": oracle["pcaob_rating"],
        "oracle_rule": oracle["oracle_rule"],
        "packet_sha256": _sha256_json(packet),
    }

    return packet, manifest_entry


def build_all_packets(
    eval_dir: Path | None = None,
    traps_manifest_path: Path | None = None,
    duckdb_path: Path | None = None,
) -> dict[str, Any]:
    """Generate all 49 packets under eval/packets/ and eval/packets_manifest.json."""
    eval_root = eval_dir or Path(__file__).resolve().parent
    repo_root = eval_root.parent
    packets_dir = eval_root / "packets"
    packets_dir.mkdir(parents=True, exist_ok=True)

    traps_path = traps_manifest_path or (repo_root / "traps" / "manifest.json")
    db_path = duckdb_path or (repo_root / "db" / "itgc_audit.duckdb")

    traps_overrides = load_traps_manifest(traps_path)
    db_info = inspect_duckdb(db_path)

    conn = duckdb.connect(str(db_path), read_only=True) if (db_info["duckdb_present"] and duckdb is not None) else None
    try:
        manifest_records: list[dict[str, Any]] = []
        for archetype_id in ARCHETYPES:
            override = traps_overrides.get(archetype_id)
            for idx, variant in enumerate(SYSTEM_VARIANTS):
                packet, oracle_entry = _build_packet_and_oracle(archetype_id, variant, idx, conn, override)
                packet_path = packets_dir / f"{packet['packet_id']}.json"
                with packet_path.open("w", encoding="utf-8", newline="\n") as handle:
                    handle.write(json.dumps(packet, indent=2) + "\n")
                manifest_records.append(oracle_entry)
    finally:
        if conn is not None:
            conn.close()

    manifest_payload = {
        "schema_version": "4.0",
        "scope_period": SCOPE_PERIOD,
        "total_packets": len(manifest_records),
        "archetype_count": len(ARCHETYPES),
        "variants_per_archetype": len(SYSTEM_VARIANTS),
        "traps_manifest_loaded": bool(traps_overrides),
        "duckdb_inspected": db_info["duckdb_present"],
        "duckdb_tables": sorted(db_info["tables"].keys()),
        "packets": manifest_records,
    }
    manifest_out = eval_root / "packets_manifest.json"
    with manifest_out.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(manifest_payload, indent=2) + "\n")
    return manifest_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build 49 deterministic ITGC / IPE audit packets.")
    parser.add_argument("--eval-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--traps-manifest", type=Path, default=None)
    parser.add_argument("--duckdb-path", type=Path, default=None)
    args = parser.parse_args(argv)

    manifest = build_all_packets(
        eval_dir=args.eval_dir,
        traps_manifest_path=args.traps_manifest,
        duckdb_path=args.duckdb_path,
    )
    print(
        json.dumps(
            {
                "total_packets": manifest["total_packets"],
                "traps_manifest_loaded": manifest["traps_manifest_loaded"],
                "duckdb_inspected": manifest["duckdb_inspected"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
