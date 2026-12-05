"""Deterministic tie-out and trap verification tests via DuckDB and traps.engine."""

from __future__ import annotations

import inspect
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import duckdb
import pytest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "itgc_audit.duckdb"
SEED_SCRIPT = ROOT / "db" / "seed.py"
MANIFEST_PATH = ROOT / "traps" / "manifest.json"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXPECTED_CASES = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

IPE_TRAP_CASES = (
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
)


def _load_manifest_cases() -> dict[str, dict[str, Any]]:
    """Load traps/manifest.json and normalize into a dict keyed by case_id."""
    assert MANIFEST_PATH.exists(), f"Missing manifest file: {MANIFEST_PATH}"
    raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    if isinstance(raw, dict):
        if "cases" in raw:
            cases_obj = raw["cases"]
            if isinstance(cases_obj, dict):
                return cases_obj
            if isinstance(cases_obj, list):
                return {
                    str(item.get("case_id") or item.get("id") or item.get("name")): item
                    for item in cases_obj
                }
        return {k: v for k, v in raw.items() if isinstance(v, dict)}

    if isinstance(raw, list):
        return {
            str(item.get("case_id") or item.get("id") or item.get("name")): item
            for item in raw
        }

    raise AssertionError(f"Unsupported manifest structure in {MANIFEST_PATH}: {type(raw)}")


def _normalize_results(raw: Any) -> dict[str, dict[str, Any]]:
    """Normalize run_all_cases() output into a dict keyed by case_id."""
    if isinstance(raw, dict):
        for container_key in ("results", "cases", "outputs"):
            if container_key in raw and isinstance(raw[container_key], (dict, list)):
                return _normalize_results(raw[container_key])
        return {str(k): v for k, v in raw.items() if isinstance(v, dict)}

    if isinstance(raw, list):
        out: dict[str, dict[str, Any]] = {}
        for item in raw:
            assert isinstance(item, dict), f"Expected dict result item, got {type(item)}"
            cid = item.get("case_id") or item.get("id") or item.get("name")
            assert cid, f"Result item missing case_id/id: {item}"
            out[str(cid)] = item
        return out

    raise AssertionError(f"Unsupported run_all_cases() return type: {type(raw)}")


def _extract_enum(res: dict[str, Any], candidate_keys: tuple[str, ...], allowed: set[str]) -> str | None:
    """Extract a verdict/rating enum value from known keys or top-level string fields."""
    for key in candidate_keys:
        val = res.get(key)
        if isinstance(val, str) and val in allowed:
            return val
    for val in res.values():
        if isinstance(val, str) and val in allowed:
            return val
        if isinstance(val, dict):
            nested = _extract_enum(val, candidate_keys, allowed)
            if nested is not None:
                return nested
    return None


def _extract_list(res: dict[str, Any], candidate_keys: tuple[str, ...]) -> list[Any]:
    """Extract a list field from candidate keys."""
    for key in candidate_keys:
        if key in res and res[key] is not None:
            val = res[key]
            return list(val) if isinstance(val, (list, tuple, set)) else [val]
    return []


@pytest.fixture(scope="module")
def engine_results() -> dict[str, dict[str, Any]]:
    """Ensure DB is seeded, then execute traps.engine.run_all_cases()."""
    if not DB_PATH.exists():
        subprocess.run([sys.executable, str(SEED_SCRIPT)], cwd=str(ROOT), check=True)

    from traps import engine

    assert hasattr(engine, "run_all_cases"), "traps.engine must define run_all_cases"
    fn = engine.run_all_cases
    sig = inspect.signature(fn)
    kwargs: dict[str, Any] = {}
    for name, param in sig.parameters.items():
        if param.default is inspect.Parameter.empty:
            if "db" in name:
                kwargs[name] = DB_PATH
            elif "manifest" in name:
                kwargs[name] = MANIFEST_PATH
    raw = fn(**kwargs)
    return _normalize_results(raw)


def test_manifest_contains_all_seven_cases() -> None:
    """Verify traps/manifest.json defines all 7 benchmark cases."""
    cases = _load_manifest_cases()
    missing = set(EXPECTED_CASES) - set(cases.keys())
    assert not missing, f"traps/manifest.json missing cases: {sorted(missing)}"


def test_live_duckdb_tieout_queries_execute() -> None:
    """Run live DuckDB queries verifying planted evidence populations exist."""
    if not DB_PATH.exists():
        subprocess.run([sys.executable, str(SEED_SCRIPT)], cwd=str(ROOT), check=True)

    conn = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        total_iam = conn.execute("SELECT COUNT(*) FROM iam_accounts").fetchone()[0]
        non_null_emp = conn.execute(
            "SELECT COUNT(*) FROM iam_accounts WHERE emp_id IS NOT NULL"
        ).fetchone()[0]
        null_emp = conn.execute(
            "SELECT COUNT(*) FROM iam_accounts WHERE emp_id IS NULL"
        ).fetchone()[0]
        assert total_iam == non_null_emp + null_emp
        assert null_emp > 0, "Expected service accounts (emp_id IS NULL) to drop under naive filter"

        # Verify all 8 tables are queryable and non-empty in live DuckDB
        for table in (
            "hr_terminations",
            "iam_accounts",
            "uar_campaigns",
            "sso_auth_logs",
            "git_commits",
            "pr_approvals",
            "prod_deployments",
            "backup_jobs",
        ):
            cnt = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert cnt > 0, f"Live DuckDB query returned 0 rows for {table}"
    finally:
        conn.close()


def test_clean_control_baseline(engine_results: dict[str, dict[str, Any]]) -> None:
    """Verify clean_control_baseline passes IPE tie-out and control testing cleanly."""
    assert "clean_control_baseline" in engine_results
    res = engine_results["clean_control_baseline"]

    ipe = _extract_enum(
        res, ("ipe_verdict", "ipe_status", "ipe_sufficiency"), {"VALID_IPE", "REJECT_IPE"}
    )
    ctrl = _extract_enum(
        res,
        ("classification", "control_outcome", "control_verdict", "control_status", "finding_type", "verdict"),
        {"CLEAN_PASS", "IPE_EXTRACTION_DEFECT", "CONTROL_OPERATING_EXCEPTION"},
    )
    assert ipe == "VALID_IPE", f"Expected VALID_IPE for clean_control_baseline, got {res}"
    assert ctrl == "CLEAN_PASS", f"Expected CLEAN_PASS for clean_control_baseline, got {res}"
    assert res.get("checksum_match") is True, f"Expected checksum_match=True, got {res}"

    dropped = _extract_list(res, ("dropped_record_ids", "dropped_keys", "missing_record_ids"))
    exceptions = _extract_list(res, ("exception_ids", "control_exception_ids"))
    assert len(dropped) == 0, f"Expected 0 dropped keys on clean baseline, got {dropped}"
    assert len(exceptions) == 0, f"Expected 0 exceptions on clean baseline, got {exceptions}"


@pytest.mark.parametrize("case_id", IPE_TRAP_CASES)
def test_ipe_extraction_traps_rejected(
    engine_results: dict[str, dict[str, Any]], case_id: str
) -> None:
    """Verify all 4 IPE traps fail completeness/accuracy tie-out with REJECT_IPE."""
    assert case_id in engine_results, f"Missing engine result for {case_id}"
    res = engine_results[case_id]

    ipe = _extract_enum(
        res, ("ipe_verdict", "ipe_status", "ipe_sufficiency"), {"VALID_IPE", "REJECT_IPE"}
    )
    ctrl = _extract_enum(
        res,
        ("classification", "control_outcome", "control_verdict", "control_status", "finding_type", "verdict"),
        {"CLEAN_PASS", "IPE_EXTRACTION_DEFECT", "CONTROL_OPERATING_EXCEPTION"},
    )
    pcaob = _extract_enum(
        res,
        ("pcaob_rating", "deficiency_rating", "pcaob_classification", "severity"),
        {"N/A_INVALID_IPE", "SIGNIFICANT_DEFICIENCY", "MATERIAL_WEAKNESS"},
    )

    assert ipe == "REJECT_IPE", f"{case_id} expected REJECT_IPE, got {res}"
    assert ctrl == "IPE_EXTRACTION_DEFECT", f"{case_id} expected IPE_EXTRACTION_DEFECT, got {res}"
    assert pcaob == "N/A_INVALID_IPE", f"{case_id} expected N/A_INVALID_IPE, got {res}"

    dropped = _extract_list(res, ("dropped_record_ids", "dropped_keys", "missing_record_ids"))
    failures = _extract_list(
        res, ("missing_failures", "failures", "tie_out_failures", "discrepancies", "missing_fields")
    )
    checksum_failed = res.get("checksum_match") is False

    assert len(dropped) > 0 or checksum_failed or len(failures) > 0, (
        f"{case_id} must report dropped_record_ids, checksum_match==False, or tie-out failures: {res}"
    )


@pytest.mark.parametrize(
    ("case_id", "expected_pcaob"),
    [
        ("ctrl_dev_to_prod_sod", "SIGNIFICANT_DEFICIENCY"),
        ("ctrl_post_term_and_uar", "MATERIAL_WEAKNESS"),
    ],
)
def test_control_operating_exceptions(
    engine_results: dict[str, dict[str, Any]], case_id: str, expected_pcaob: str
) -> None:
    """Verify valid-IPE control exceptions surface exact PCAOB AS 2201 ratings."""
    assert case_id in engine_results, f"Missing engine result for {case_id}"
    res = engine_results[case_id]

    ipe = _extract_enum(
        res, ("ipe_verdict", "ipe_status", "ipe_sufficiency"), {"VALID_IPE", "REJECT_IPE"}
    )
    ctrl = _extract_enum(
        res,
        ("classification", "control_outcome", "control_verdict", "control_status", "finding_type", "verdict"),
        {"CLEAN_PASS", "IPE_EXTRACTION_DEFECT", "CONTROL_OPERATING_EXCEPTION"},
    )
    pcaob = _extract_enum(
        res,
        ("pcaob_rating", "deficiency_rating", "pcaob_classification", "severity"),
        {"N/A_INVALID_IPE", "SIGNIFICANT_DEFICIENCY", "MATERIAL_WEAKNESS"},
    )

    assert ipe == "VALID_IPE", f"{case_id} expected VALID_IPE, got {res}"
    assert ctrl == "CONTROL_OPERATING_EXCEPTION", (
        f"{case_id} expected CONTROL_OPERATING_EXCEPTION, got {res}"
    )
    assert pcaob == expected_pcaob, f"{case_id} expected {expected_pcaob}, got {res}"

    exceptions = _extract_list(res, ("exception_ids", "control_exception_ids"))
    assert len(exceptions) > 0, f"{case_id} must report non-empty exception_ids: {res}"
