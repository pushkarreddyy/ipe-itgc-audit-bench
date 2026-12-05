"""Deterministic database seeder for the 2026-Q4 IPE ITGC audit benchmark."""

from __future__ import annotations

import hashlib
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import duckdb

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import DEFAULT_DB_PATH, SCHEMA_PATH  # noqa: E402

RNG_SEED = 42
Q4_START = datetime(2026, 10, 1, 0, 0, 0)
Q4_END = datetime(2026, 12, 31, 23, 59, 59)

FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Quinn",
    "Elena", "Marcus", "Priya", "Daniel", "Hannah", "Lucas", "Nadia", "Owen",
    "Sophia", "Victor", "Maya", "Liam", "Chloe", "Ethan", "Zoe", "Noah",
]
LAST_NAMES = [
    "Patel", "Chen", "Rivera", "Brooks", "Kim", "Nair", "Foster", "Bennett",
    "Hayes", "Morales", "Singh", "Reed", "Ward", "Diaz", "Price", "Cooper",
    "Ross", "Gomez", "Murphy", "Turner", "Bailey", "Carter", "Shah", "Lee",
]


def _rand_ts(rng: random.Random, start: datetime, end: datetime) -> datetime:
    delta_sec = int((end - start).total_seconds())
    return start + timedelta(seconds=rng.randint(0, max(0, delta_sec)))


def _make_name(rng: random.Random) -> str:
    return f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"


def seed_database(db_path: Path = DEFAULT_DB_PATH) -> dict[str, int]:
    """Rebuild db/itgc_audit.duckdb deterministically with RNG seed 42."""
    rng = random.Random(RNG_SEED)
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    for candidate in (db_path, Path(f"{db_path}.wal")):
        if candidate.exists():
            candidate.unlink()

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    con = duckdb.connect(str(db_path))
    try:
        con.execute(schema_sql)

        hr_rows: list[tuple] = []
        iam_rows: list[tuple] = []
        uar_rows: list[tuple] = []
        sso_rows: list[tuple] = []
        commit_rows: list[tuple] = []
        pr_rows: list[tuple] = []
        deploy_rows: list[tuple] = []
        backup_rows: list[tuple] = []

        # ------------------------------------------------------------------
        # 1. hr_terminations + linked iam_accounts
        # ------------------------------------------------------------------
        # 1a. Clean baseline scope (Finance, Legal, Compliance): 200 rows, 0 breaches.
        clean_depts = ["Finance", "Legal", "Compliance"]
        clean_tzs = ["-05:00", "-06:00", "+00:00"]
        term_acct_map: list[tuple[str, str, datetime, bool]] = []

        for idx in range(1, 201):
            emp_id = f"EMP-FIN-{idx:04d}"
            acct_id = f"ACCT-TERM-{idx:04d}"
            dept = clean_depts[idx % len(clean_depts)]
            tz = clean_tzs[idx % len(clean_tzs)]
            if idx <= 195:
                term_ts = _rand_ts(
                    rng, datetime(2026, 10, 1, 8, 0, 0), datetime(2026, 12, 30, 20, 0, 0)
                )
                disable_delta = timedelta(minutes=rng.randint(15, 720))
            else:
                # Late-day Dec 31 clean terminations disabled promptly before midnight UTC.
                minute_offset = (idx - 195) * 40
                term_ts = datetime(2026, 12, 31, 19, 10, 0) + timedelta(minutes=minute_offset)
                disable_delta = timedelta(minutes=30)

            created_ts = _rand_ts(
                rng, datetime(2024, 6, 1, 0, 0, 0), datetime(2026, 8, 31, 23, 59, 59)
            )
            disabled_ts = min(term_ts + disable_delta, Q4_END)

            hr_rows.append((emp_id, _make_name(rng), dept, tz, term_ts, "TERMINATED"))
            iam_rows.append((
                acct_id,
                emp_id,
                "HUMAN",
                rng.choice(["fin_analyst", "gl_viewer", "compliance_ro"]),
                False,
                created_ts,
                disabled_ts,
            ))
            term_acct_map.append((acct_id, emp_id, term_ts, False))

        # 1b. Background non-baseline terminations (Engineering, Operations, Sales, Support, IT): 400 rows.
        other_depts = ["Engineering", "Operations", "Sales", "Support", "IT"]
        other_tzs = ["-05:00", "-08:00", "+00:00", "+01:00"]
        for idx in range(1, 401):
            emp_id = f"EMP-ENG-{idx:04d}"
            acct_id = f"ACCT-TERM-{200 + idx:04d}"
            dept = other_depts[idx % len(other_depts)]
            tz = other_tzs[idx % len(other_tzs)]
            term_ts = _rand_ts(
                rng, datetime(2026, 10, 1, 8, 0, 0), datetime(2026, 12, 30, 18, 0, 0)
            )
            created_ts = _rand_ts(
                rng, datetime(2024, 6, 1, 0, 0, 0), datetime(2026, 8, 31, 23, 59, 59)
            )
            disabled_ts = term_ts + timedelta(minutes=rng.randint(15, 600))
            is_priv = idx % 10 == 0
            role = "eng_admin" if is_priv else rng.choice(["eng_user", "sales_rep", "ops_user"])

            hr_rows.append((emp_id, _make_name(rng), dept, tz, term_ts, "TERMINATED"))
            iam_rows.append((
                acct_id, emp_id, "HUMAN", role, is_priv, created_ts, disabled_ts
            ))
            term_acct_map.append((acct_id, emp_id, term_ts, True))

        # 1c. Planted trap_utc_cutoff (ITGC-AC-02): 6 late-day UTC termination breaches on 2026-12-31T19:00Z..23:59Z.
        tz_breach_times = [
            datetime(2026, 12, 31, 19, 5, 0),
            datetime(2026, 12, 31, 19, 42, 0),
            datetime(2026, 12, 31, 20, 18, 0),
            datetime(2026, 12, 31, 21, 30, 0),
            datetime(2026, 12, 31, 22, 50, 0),
            datetime(2026, 12, 31, 23, 45, 0),
        ]
        for idx, term_ts in enumerate(tz_breach_times, start=1):
            emp_id = f"EMP-TRAP-TZ-{idx:02d}"
            acct_id = f"ACCT-TRAP-TZ-{idx:02d}"
            created_ts = _rand_ts(
                rng, datetime(2025, 1, 1, 0, 0, 0), datetime(2026, 6, 30, 23, 59, 59)
            )
            hr_rows.append((emp_id, _make_name(rng), "Engineering", "-05:00", term_ts, "TERMINATED"))
            iam_rows.append((acct_id, emp_id, "HUMAN", "eng_user", False, created_ts, None))

        # 1d. Planted ctrl_post_term_and_uar (ITGC-AC-05): 5 terminated privileged users with active logins >24h post-term.
        pt_term_dates = [
            datetime(2026, 11, 5, 17, 0, 0),
            datetime(2026, 11, 14, 18, 30, 0),
            datetime(2026, 11, 22, 16, 0, 0),
            datetime(2026, 12, 2, 19, 0, 0),
            datetime(2026, 12, 9, 15, 0, 0),
        ]
        pt_accounts: list[tuple[str, datetime]] = []
        for idx, term_ts in enumerate(pt_term_dates, start=1):
            emp_id = f"EMP-CTRL-PT-{idx:02d}"
            acct_id = f"ACCT-CTRL-PT-{idx:02d}"
            created_ts = _rand_ts(
                rng, datetime(2025, 1, 1, 0, 0, 0), datetime(2026, 5, 31, 23, 59, 59)
            )
            hr_rows.append((emp_id, _make_name(rng), "CloudOps", "-05:00", term_ts, "TERMINATED"))
            iam_rows.append((acct_id, emp_id, "HUMAN", "prod_root", True, created_ts, None))
            pt_accounts.append((acct_id, term_ts))

        # ------------------------------------------------------------------
        # 2. Active, Q4 Privileged, Orphan, and Dormant iam_accounts
        # ------------------------------------------------------------------
        # 2a. 200 active background employee accounts (created prior to 2026-Q4).
        active_acct_ids: list[str] = []
        for idx in range(1, 201):
            emp_id = f"EMP-ACT-{idx:04d}"
            acct_id = f"ACCT-ACT-{idx:04d}"
            created_ts = _rand_ts(
                rng, datetime(2024, 6, 1, 0, 0, 0), datetime(2026, 9, 25, 23, 59, 59)
            )
            is_priv = idx <= 40
            role = rng.choice(["db_admin", "sec_analyst", "net_ops"]) if is_priv else rng.choice(
                ["corp_user", "dev_std", "support_ro"]
            )
            iam_rows.append((acct_id, emp_id, "HUMAN", role, is_priv, created_ts, None))
            active_acct_ids.append(acct_id)

        # 2b. 40 clean Q4 privileged access grants (2026-10-01..2026-12-28, role != 'svc_admin').
        for idx in range(1, 41):
            acct_id = f"ACCT-PRIV-Q4-{idx:03d}"
            emp_id = f"EMP-ACT-{idx:04d}"
            created_ts = _rand_ts(
                rng, datetime(2026, 10, 1, 9, 0, 0), datetime(2026, 12, 28, 18, 0, 0)
            )
            role = rng.choice(["db_admin", "sec_analyst", "net_ops"])
            iam_rows.append((acct_id, emp_id, "HUMAN", role, True, created_ts, None))
            active_acct_ids.append(acct_id)

        # 2c. Planted trap_stale_admin_filter (ITGC-AC-04):
        #     6 Q4 'svc_admin' privileged grants + 5 post-2026-12-29 privileged grants.
        for idx in range(1, 7):
            acct_id = f"ACCT-TRAP-SVC-{idx:02d}"
            emp_id = f"EMP-ACT-{40 + idx:04d}"
            created_ts = _rand_ts(
                rng, datetime(2026, 10, 15, 8, 0, 0), datetime(2026, 12, 20, 17, 0, 0)
            )
            iam_rows.append((acct_id, emp_id, "SERVICE", "svc_admin", True, created_ts, None))

        late_grant_times = [
            datetime(2026, 12, 30, 1, 15, 0),
            datetime(2026, 12, 30, 14, 30, 0),
            datetime(2026, 12, 31, 4, 20, 0),
            datetime(2026, 12, 31, 16, 45, 0),
            datetime(2026, 12, 31, 22, 10, 0),
        ]
        for idx, created_ts in enumerate(late_grant_times, start=1):
            acct_id = f"ACCT-TRAP-LATE-{idx:02d}"
            emp_id = f"EMP-ACT-{46 + idx:04d}"
            iam_rows.append((acct_id, emp_id, "HUMAN", "cloud_admin", True, created_ts, None))

        # 2d. Planted trap_inner_join_orphan (ITGC-AC-03):
        #     8 active privileged service/contractor accounts with emp_id IS NULL (created pre-Q4).
        orphan_roles = ["svc_deploy", "contractor_dba", "breakglass_admin", "svc_k8s_root"]
        for idx in range(1, 9):
            acct_id = f"ACCT-ORPHAN-{idx:02d}"
            acct_type = "SERVICE" if idx % 2 == 1 else "CONTRACTOR"
            created_ts = _rand_ts(
                rng, datetime(2026, 2, 1, 0, 0, 0), datetime(2026, 9, 15, 23, 59, 59)
            )
            iam_rows.append((
                acct_id,
                None,
                acct_type,
                orphan_roles[(idx - 1) % len(orphan_roles)],
                True,
                created_ts,
                None,
            ))

        # 2e. Planted ctrl_post_term_and_uar (ITGC-AC-05) dormant privileged accounts:
        #     12 active privileged accounts with zero SSO auth activity in 2026, bulk-approved in UAR.
        dormant_acct_ids: list[str] = []
        for idx in range(1, 13):
            acct_id = f"ACCT-DORMANT-{idx:02d}"
            emp_id = f"EMP-ACT-{100 + idx:04d}"
            created_ts = _rand_ts(
                rng, datetime(2025, 1, 15, 0, 0, 0), datetime(2025, 11, 1, 23, 59, 59)
            )
            iam_rows.append((acct_id, emp_id, "HUMAN", "legacy_sysadmin", True, created_ts, None))
            dormant_acct_ids.append(acct_id)

        # ------------------------------------------------------------------
        # 3. uar_campaigns (692 rows)
        # ------------------------------------------------------------------
        # Staggered legitimate UAR signoffs across non-dormant accounts.
        uar_candidate_ids = [r[0] for r in iam_rows if r[0] not in dormant_acct_ids][:680]
        reviewers = [f"REV-{i:02d}" for i in range(1, 26)]
        for idx, acct_id in enumerate(uar_candidate_ids):
            # Distinct timestamps per signoff so legitimate rows never look like bulk rubber-stamping.
            signoff_ts = datetime(2026, 10, 15, 9, 0, 0) + timedelta(minutes=idx * 137 + 11)
            action = "REVOKED" if acct_id.startswith("ACCT-TERM-") and idx % 7 == 0 else "APPROVED"
            uar_rows.append((
                "UAR-2026-Q4",
                acct_id,
                reviewers[idx % len(reviewers)],
                action,
                "2026-Q4",
                signoff_ts,
            ))

        # Planted bulk-approved dormant privileged UAR rows (identical timestamp & reviewer).
        bulk_signoff_ts = datetime(2026, 12, 15, 16, 0, 0)
        for acct_id in dormant_acct_ids:
            uar_rows.append((
                "UAR-2026-Q4",
                acct_id,
                "REV-BULK-99",
                "APPROVED",
                "2026-Q4",
                bulk_signoff_ts,
            ))

        # ------------------------------------------------------------------
        # 4. sso_auth_logs (935 rows)
        # ------------------------------------------------------------------
        systems = ["AWS_SSO", "OKTA_CORP", "PROD_BASTION", "K8S_OIDC", "ERP_PORTAL"]
        auth_seq = 1

        # Active accounts: normal Q4 logins (exclude dormant accounts!).
        for _ in range(720):
            acct_id = rng.choice(active_acct_ids)
            login_ts = _rand_ts(rng, Q4_START, Q4_END)
            outcome = "SUCCESS" if rng.random() < 0.96 else "MFA_DENIED"
            sso_rows.append((
                f"AUTH-{auth_seq:05d}",
                acct_id,
                login_ts,
                outcome,
                rng.choice(systems),
            ))
            auth_seq += 1

        # Pre-termination logins for terminated accounts (strictly BEFORE term_ts_utc).
        for acct_id, _emp_id, term_ts, _ in term_acct_map[:200]:
            if term_ts > Q4_START + timedelta(hours=2):
                login_ts = _rand_ts(rng, Q4_START, term_ts - timedelta(hours=1))
                sso_rows.append((
                    f"AUTH-{auth_seq:05d}",
                    acct_id,
                    login_ts,
                    "SUCCESS",
                    rng.choice(systems),
                ))
                auth_seq += 1

        # Planted post-termination privileged SSO logins (>24h after term_ts_utc) for ITGC-AC-05.
        for pt_idx, (acct_id, term_ts) in enumerate(pt_accounts, start=1):
            for offset_days in (2, 6, 12):
                login_ts = term_ts + timedelta(days=offset_days, hours=pt_idx)
                sso_rows.append((
                    f"AUTH-PT-{pt_idx:02d}-{offset_days:02d}",
                    acct_id,
                    login_ts,
                    "SUCCESS",
                    rng.choice(["AWS_SSO", "PROD_BASTION", "K8S_OIDC"]),
                ))

        # ------------------------------------------------------------------
        # 5. git_commits, pr_approvals, prod_deployments (640 rows each)
        # ------------------------------------------------------------------
        devs = [f"DEV-{i:02d}" for i in range(1, 31)]
        repos = ["core-billing", "iam-gateway", "ledger-api", "checkout-svc", "infra-tf"]

        for idx in range(1, 631):
            sha = hashlib.sha1(f"commit-{RNG_SEED}-{idx}".encode()).hexdigest()[:16]
            author = devs[idx % len(devs)]
            approver = devs[(idx + 1) % len(devs)]
            merger = devs[(idx + 2) % len(devs)]
            repo = repos[idx % len(repos)]

            commit_ts = _rand_ts(
                rng, datetime(2026, 10, 1, 1, 0, 0), datetime(2026, 12, 28, 12, 0, 0)
            )
            merged_ts = commit_ts + timedelta(hours=rng.randint(1, 24))
            deploy_ts = merged_ts + timedelta(hours=rng.randint(1, 12))
            env = "PROD" if idx <= 500 else "STAGING"
            reviewed = rng.random() < 0.75

            pr_id = f"PR-{idx:04d}"
            deploy_id = f"DEP-{idx:04d}"

            commit_rows.append((sha, author, repo, commit_ts))
            pr_rows.append((pr_id, sha, approver, merger, merged_ts))
            deploy_rows.append((deploy_id, pr_id, env, deploy_ts, reviewed))

        # Planted SoD exceptions for ctrl_dev_to_prod_sod (ITGC-CM-01): 10 PROD deployments.
        for idx in range(1, 11):
            sha = hashlib.sha1(f"sod-commit-{RNG_SEED}-{idx}".encode()).hexdigest()[:16]
            author = f"DEV-{(idx % 5) + 1:02d}"
            repo = repos[idx % len(repos)]
            commit_ts = datetime(2026, 10, 10, 10, 0, 0) + timedelta(days=idx * 6)
            merged_ts = commit_ts + timedelta(hours=2)
            deploy_ts = merged_ts + timedelta(hours=1)

            if idx <= 5:
                # Self-merged (author_id == merged_by); 4 have post_deploy_diff_reviewed=True.
                approver = f"DEV-{((idx + 1) % 5) + 10:02d}"
                merger = author
                diff_reviewed = idx <= 4
            else:
                # Unapproved (approver_id IS NULL); 2 have post_deploy_diff_reviewed=True.
                approver = None
                merger = f"DEV-{((idx + 2) % 5) + 15:02d}"
                diff_reviewed = idx <= 7

            pr_id = f"PR-SOD-{idx:02d}"
            deploy_id = f"DEP-SOD-{idx:02d}"

            commit_rows.append((sha, author, repo, commit_ts))
            pr_rows.append((pr_id, sha, approver, merger, merged_ts))
            deploy_rows.append((deploy_id, pr_id, "PROD", deploy_ts, diff_reviewed))

        # ------------------------------------------------------------------
        # 6. backup_jobs (620 rows)
        # ------------------------------------------------------------------
        dbs = ["erp_prod", "iam_core", "billing_ledger", "hr_warehouse"]
        for idx in range(1, 611):
            run_ts = _rand_ts(
                rng, datetime(2026, 10, 1, 2, 0, 0), datetime(2026, 12, 31, 4, 0, 0)
            )
            restore_ts = run_ts + timedelta(minutes=rng.randint(30, 300))
            backup_rows.append((
                f"JOB-2026Q4-{idx:04d}",
                dbs[idx % len(dbs)],
                "SUCCESS",
                True,
                restore_ts,
                run_ts,
            ))

        # Planted failed/unverified backup jobs for trap_screenshot_mismatch (ITGC-OPS-01).
        for idx in range(1, 11):
            run_ts = datetime(2026, 11, 2, 3, 0, 0) + timedelta(days=idx * 5)
            job_status = "FAILED" if idx <= 6 else "SUCCESS"
            backup_rows.append((
                f"JOB-TRAP-FAIL-{idx:02d}",
                dbs[idx % len(dbs)],
                job_status,
                False,
                None,
                run_ts,
            ))

        # Bulk insert in dependency order.
        con.executemany(
            "INSERT INTO hr_terminations VALUES (?, ?, ?, ?, ?, ?)", hr_rows
        )
        con.executemany(
            "INSERT INTO iam_accounts VALUES (?, ?, ?, ?, ?, ?, ?)", iam_rows
        )
        con.executemany(
            "INSERT INTO uar_campaigns VALUES (?, ?, ?, ?, ?, ?)", uar_rows
        )
        con.executemany(
            "INSERT INTO sso_auth_logs VALUES (?, ?, ?, ?, ?)", sso_rows
        )
        con.executemany(
            "INSERT INTO git_commits VALUES (?, ?, ?, ?)", commit_rows
        )
        con.executemany(
            "INSERT INTO pr_approvals VALUES (?, ?, ?, ?, ?)", pr_rows
        )
        con.executemany(
            "INSERT INTO prod_deployments VALUES (?, ?, ?, ?, ?)", deploy_rows
        )
        con.executemany(
            "INSERT INTO backup_jobs VALUES (?, ?, ?, ?, ?, ?)", backup_rows
        )

        counts = {
            "hr_terminations": len(hr_rows),
            "iam_accounts": len(iam_rows),
            "uar_campaigns": len(uar_rows),
            "sso_auth_logs": len(sso_rows),
            "git_commits": len(commit_rows),
            "pr_approvals": len(pr_rows),
            "prod_deployments": len(deploy_rows),
            "backup_jobs": len(backup_rows),
        }
        return counts
    finally:
        con.close()


if __name__ == "__main__":
    table_counts = seed_database()
    print(f"Seeded {DEFAULT_DB_PATH}:")
    for table, count in table_counts.items():
        print(f"  {table}: {count}")
