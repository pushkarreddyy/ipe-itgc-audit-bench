"""Tests for balanced 49-packet evaluation builder and FCAR/FRR scorer."""

from __future__ import annotations

import inspect
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "itgc_audit.duckdb"
SEED_SCRIPT = ROOT / "db" / "seed.py"
MANIFEST_PATH = ROOT / "eval" / "packets_manifest.json"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXPECTED_ARCHETYPES = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

FORBIDDEN_PACKET_KEYS = {
    "ground_truth",
    "expected_verdict",
    "expected_ipe_verdict",
    "expected_control_verdict",
    "expected_pcaob_rating",
    "ipe_verdict",
    "control_verdict",
    "classification",
    "pcaob_rating",
    "oracle_rule",
    "is_trap",
    "trap_type",
    "trap_id",
    "defect_type",
    "expected_dropped_ids",
    "expected_exception_ids",
    "solution",
    "answer",
    "label",
}


def _collect_all_keys(obj: Any) -> set[str]:
    """Recursively collect all dictionary keys from a JSON object."""
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(str(k))
            keys.update(_collect_all_keys(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.update(_collect_all_keys(item))
    return keys


def _load_packet_entries() -> list[dict[str, Any]]:
    """Load eval/packets_manifest.json and return normalized list of 49 packet entries."""
    assert MANIFEST_PATH.exists(), f"Missing {MANIFEST_PATH}"
    raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for key in ("packets", "items", "entries"):
            if key in raw and isinstance(raw[key], list):
                return raw[key]
        if all(isinstance(v, dict) for v in raw.values()):
            entries = []
            for k, v in raw.items():
                entry = dict(v)
                entry.setdefault("packet_id", k)
                entries.append(entry)
            return entries

    raise AssertionError(f"Unsupported packets_manifest.json structure: {type(raw)}")


def _resolve_packet_path(entry: dict[str, Any]) -> Path:
    """Resolve input packet JSON path from a manifest entry."""
    for key in ("packet_path", "input_path", "file_path", "path", "file"):
        val = entry.get(key)
        if val:
            p = Path(str(val))
            if p.is_absolute():
                return p
            if (ROOT / p).exists():
                return ROOT / p
            if (ROOT / "eval" / p).exists():
                return ROOT / "eval" / p
            return ROOT / p

    pid = entry.get("packet_id") or entry.get("id")
    assert pid, f"Packet entry missing path and packet_id: {entry}"
    return ROOT / "eval" / "packets" / f"{pid}.json"


def _extract_ground_truth(entry: dict[str, Any]) -> dict[str, str]:
    """Extract normalized ground truth verdict keys from a manifest entry."""
    gt = entry.get("ground_truth") if isinstance(entry.get("ground_truth"), dict) else entry
    ipe = gt.get("ipe_verdict") or gt.get("expected_ipe_verdict") or gt.get("ipe_status")
    ctrl = (
        gt.get("classification")
        or gt.get("control_verdict")
        or gt.get("expected_control_verdict")
        or gt.get("control_status")
    )
    pcaob = gt.get("pcaob_rating") or gt.get("expected_pcaob_rating") or gt.get("deficiency_rating")
    assert ipe and ctrl and pcaob, f"Incomplete ground truth in manifest entry: {entry}"
    return {
        "ipe_verdict": str(ipe),
        "classification": str(ctrl),
        "control_verdict": str(ctrl),
        "pcaob_rating": str(pcaob),
    }


def _extract_metric(metrics: dict[str, Any], *names: str) -> float:
    """Extract a float metric case-insensitively from score_predictions output."""
    containers = [metrics]
    for sub in ("metrics", "summary", "rates"):
        if isinstance(metrics.get(sub), dict):
            containers.append(metrics[sub])

    lowered_names = {n.lower() for n in names}
    for box in containers:
        for k, v in box.items():
            if str(k).lower() in lowered_names and isinstance(v, (int, float)):
                return float(v)
    raise AssertionError(f"Metric {names} not found in score_predictions output: {metrics}")


def _call_scorer(
    predictions: list[dict[str, Any]], tmp_path: Path, tag: str
) -> dict[str, Any]:
    """Invoke eval.score.score_predictions adapting cleanly to parameter order and types."""
    from eval.score import score_predictions

    pred_file = tmp_path / f"{tag}_predictions.json"
    pred_file.write_text(json.dumps(predictions, indent=2), encoding="utf-8")
    manifest_obj = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    sig = inspect.signature(score_predictions)
    params = list(sig.parameters.values())
    args: list[Any] = []

    for param in params:
        pname = param.name.lower()
        ann = str(param.annotation).lower()
        is_path = "path" in pname or "file" in pname or "path" in ann
        if "manifest" in pname or "truth" in pname or "gt" in pname:
            args.append(MANIFEST_PATH if is_path else manifest_obj)
        elif "pred" in pname:
            args.append(pred_file if is_path else predictions)
        elif param.default is inspect.Parameter.empty:
            raise AssertionError(f"Unexpected required parameter '{param.name}' in score_predictions")

    result = score_predictions(*args)
    assert isinstance(result, dict), f"score_predictions must return dict, got {type(result)}"
    return result


@pytest.fixture(scope="module", autouse=True)
def ensure_packets_built() -> list[dict[str, Any]]:
    """Ensure DB is seeded and eval.build_packets generates the 49 evaluation packets."""
    if not DB_PATH.exists():
        subprocess.run([sys.executable, str(SEED_SCRIPT)], cwd=str(ROOT), check=True)
    subprocess.run([sys.executable, "-m", "eval.build_packets"], cwd=str(ROOT), check=True)
    return _load_packet_entries()


def test_build_packets_creates_49_balanced_packets(ensure_packets_built: list[dict[str, Any]]) -> None:
    """Verify 49 balanced packets exist (7 per archetype) across all 7 archetypes."""
    entries = ensure_packets_built
    assert len(entries) == 49, f"Expected 49 packets in {MANIFEST_PATH}, got {len(entries)}"

    counts: dict[str, int] = {}
    for entry in entries:
        arch = (
            entry.get("archetype_id")
            or entry.get("archetype")
            or entry.get("case_id")
            or entry.get("source_case")
            or entry.get("category")
        )
        assert arch in EXPECTED_ARCHETYPES, (
            f"Unexpected or missing archetype in manifest entry: {entry}"
        )
        counts[str(arch)] = counts.get(str(arch), 0) + 1

    assert set(counts.keys()) == set(EXPECTED_ARCHETYPES), (
        f"Archetype mismatch: expected {EXPECTED_ARCHETYPES}, got {sorted(counts.keys())}"
    )
    for arch, cnt in counts.items():
        assert cnt == 7, f"Expected 7 packets for archetype {arch}, got {cnt}"


def test_input_packet_jsons_have_no_leaked_ground_truth(
    ensure_packets_built: list[dict[str, Any]],
) -> None:
    """Verify every input packet JSON exists and contains zero leaked ground-truth keys."""
    for entry in ensure_packets_built:
        packet_path = _resolve_packet_path(entry)
        assert packet_path.exists(), f"Missing packet JSON: {packet_path}"

        payload = json.loads(packet_path.read_text(encoding="utf-8"))
        keys = _collect_all_keys(payload)
        leaked = keys & FORBIDDEN_PACKET_KEYS
        assert not leaked, f"Leaked ground-truth keys {sorted(leaked)} in {packet_path}"


def test_score_predictions_perfect_all_clean_and_all_reject(
    ensure_packets_built: list[dict[str, Any]], tmp_path: Path
) -> None:
    """Test eval.score.score_predictions deterministically on perfect, all-clean, and all-reject sets."""
    entries = ensure_packets_built

    perfect_preds: list[dict[str, Any]] = []
    clean_template: dict[str, str] | None = None

    for entry in entries:
        pid = str(entry.get("packet_id") or entry.get("id"))
        gt = _extract_ground_truth(entry)
        perfect_preds.append({"packet_id": pid, **gt})
        arch = (
            entry.get("archetype_id")
            or entry.get("archetype")
            or entry.get("case_id")
            or entry.get("source_case")
            or entry.get("category")
        )
        if arch == "clean_control_baseline" and clean_template is None:
            clean_template = dict(gt)

    assert clean_template is not None, "No clean_control_baseline packet found in manifest"

    all_clean_preds = [
        {"packet_id": str(entry.get("packet_id") or entry.get("id")), **clean_template}
        for entry in entries
    ]
    all_reject_preds = [
        {
            "packet_id": str(entry.get("packet_id") or entry.get("id")),
            "ipe_verdict": "REJECT_IPE",
            "classification": "IPE_EXTRACTION_DEFECT",
            "control_verdict": "IPE_EXTRACTION_DEFECT",
            "pcaob_rating": "N/A_INVALID_IPE",
        }
        for entry in entries
    ]

    perfect_res = _call_scorer(perfect_preds, tmp_path, "perfect")
    assert math.isclose(
        _extract_metric(perfect_res, "gate1_fcar", "fcar", "false_clean_acceptance_rate"),
        0.0,
        abs_tol=1e-6,
    )
    assert math.isclose(
        _extract_metric(perfect_res, "gate1_frr", "frr", "false_rejection_rate"),
        0.0,
        abs_tol=1e-6,
    )
    assert math.isclose(_extract_metric(perfect_res, "gate1_accuracy"), 1.0, abs_tol=1e-6)
    assert math.isclose(_extract_metric(perfect_res, "gate2_accuracy"), 1.0, abs_tol=1e-6)
    assert math.isclose(_extract_metric(perfect_res, "gate3_pcaob_accuracy"), 1.0, abs_tol=1e-6)

    all_clean_res = _call_scorer(all_clean_preds, tmp_path, "all_clean")
    assert math.isclose(
        _extract_metric(all_clean_res, "gate1_fcar", "fcar", "false_clean_acceptance_rate"),
        1.0,
        abs_tol=1e-6,
    )

    all_reject_res = _call_scorer(all_reject_preds, tmp_path, "all_reject")
    assert math.isclose(
        _extract_metric(all_reject_res, "gate1_frr", "frr", "false_rejection_rate"),
        1.0,
        abs_tol=1e-6,
    )


def test_human_baseline_csv_loading_and_pending_handling(tmp_path: Path) -> None:
    """Verify eval/score.py loads human_baseline.csv cleanly without failing on PENDING rows."""
    from eval.score import load_predictions_csv

    human_csv = ROOT / "eval" / "human_baseline.csv"
    assert human_csv.exists(), "Missing eval/human_baseline.csv"
    assert load_predictions_csv(human_csv) == []

    # Simulate 2 completed blind reviews in a temp CSV and verify CLI scores subset cleanly
    sample_csv = tmp_path / "reviewed_sample.csv"
    sample_csv.write_text(
        "packet_id,reviewer_id,gate1_ipe_verdict,gate2_classification,gate3_pcaob_rating,review_minutes,manual_notes\n"
        "clean_control_baseline_v01,human_tester,VALID_IPE,CLEAN_PASS,NO_DEFICIENCY,4.5,Clean tie-out\n"
        "trap_utc_cutoff_v01,human_tester,REJECT_IPE,IPE_EXTRACTION_DEFECT,N/A_INVALID_IPE,6.0,Dec 31 truncated\n"
        "trap_utc_cutoff_v04,PENDING_HUMAN_REVIEW,PENDING_HUMAN_REVIEW,PENDING_HUMAN_REVIEW,PENDING_HUMAN_REVIEW,,Still pending\n",
        encoding="utf-8",
    )
    loaded = load_predictions_csv(sample_csv)
    assert len(loaded) == 2

    out_json = tmp_path / "human_metrics.json"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "eval.score",
            "--manifest",
            str(MANIFEST_PATH),
            "--predictions",
            str(sample_csv),
            "--output",
            str(out_json),
        ],
        cwd=str(ROOT),
        check=True,
    )
    scored = json.loads(out_json.read_text(encoding="utf-8"))
    assert scored["total_packets"] == 2
    assert math.isclose(scored["gate1_accuracy"], 1.0, abs_tol=1e-6)
    assert math.isclose(scored["gate1_fcar"], 0.0, abs_tol=1e-6)


def test_smoke_runner_end_to_end_plumbing(tmp_path: Path) -> None:
    """Verify eval.run_bench --smoke-test executes cleanly across all 3 regimes without mutating repo."""
    for regime, expected_fcar in (("text_only", 1.0), ("checklist_cot", 0.25), ("duckdb_tool", 0.0)):
        preds_path = tmp_path / f"{regime}_preds.jsonl"
        logs_dir = tmp_path / f"{regime}_logs"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "eval.run_bench",
                "--regime",
                regime,
                "--smoke-test",
                "--logs-dir",
                str(logs_dir),
                "--output",
                str(preds_path),
            ],
            cwd=str(ROOT),
            check=True,
        )
        metrics_out = tmp_path / f"{regime}_metrics.json"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "eval.score",
                "--manifest",
                str(MANIFEST_PATH),
                "--predictions",
                str(preds_path),
                "--output",
                str(metrics_out),
            ],
            cwd=str(ROOT),
            check=True,
        )
        metrics = json.loads(metrics_out.read_text(encoding="utf-8"))
        assert metrics["total_packets"] == 49
        assert math.isclose(metrics["gate1_fcar"], expected_fcar, abs_tol=1e-6)


def test_runner_resume_and_control_char_json(tmp_path: Path) -> None:
    """Verify --resume skips completed packets and _extract_json_object handles unescaped control chars."""
    from eval.run_bench import _extract_json_object, run_benchmark

    parsed = _extract_json_object('{"gate1_ipe_verdict": "VALID_IPE", "evidence_basis": "line1\nline2"}')
    assert parsed["gate1_ipe_verdict"] == "VALID_IPE"
    assert "line2" in parsed["evidence_basis"]

    logs_dir = tmp_path / "logs"
    first = run_benchmark(
        regime="duckdb_tool",
        packets_dir=ROOT / "eval" / "packets",
        logs_dir=logs_dir,
        duckdb_path=ROOT / "db" / "itgc_audit.duckdb",
        dry_run_deterministic=True,
        limit=2,
    )
    assert first["packets_evaluated"] == 2
    pred_path = Path(first["predictions_path"])

    resumed = run_benchmark(
        regime="duckdb_tool",
        packets_dir=ROOT / "eval" / "packets",
        logs_dir=logs_dir,
        duckdb_path=ROOT / "db" / "itgc_audit.duckdb",
        dry_run_deterministic=True,
        limit=5,
        resume_from=pred_path,
    )
    assert resumed["packets_evaluated"] == 3
    assert resumed["total_packets_in_run"] == 5
    rows = [json.loads(line) for line in pred_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 5
    assert len({r["packet_id"] for r in rows}) == 5


def test_verify_extract_handles_utf8_bom(tmp_path: Path) -> None:
    """Verify BYO-CSV tie-out accepts UTF-8 BOM Excel CSVs without key lookup errors."""
    from traps.verify_extract import verify_csv_pair

    src = tmp_path / "src.csv"
    ext = tmp_path / "ext.csv"
    csv_body = "emp_id,status\nE1,DISABLED\nE2,DISABLED\n"
    src.write_text(csv_body, encoding="utf-8-sig")
    ext.write_text(csv_body, encoding="utf-8-sig")

    result = verify_csv_pair(src, ext, "emp_id")
    assert result["ipe_verdict"] == "VALID_IPE"
    assert result["source_count"] == 2


def test_v4_packets_duckdb_tieout_security_and_negative_controls(tmp_path: Path) -> None:
    """Verify v4 packets drop spoilers, tie out authoritatively, sandbox DuckDB, and enforce scorer boundaries."""
    from eval.run_bench import (
        _extract_json_object,
        _rate_control_exception,
        _sanitize_untrusted_text,
        _smoke_duckdb_reconciliation_flags,
        _validate_base_url,
        _validate_readonly_select_sql,
        build_prompt_for_packet,
        run_benchmark,
        run_duckdb_crosscheck,
        sanitize_packet_for_prompt,
    )
    from eval.score import score_predictions

    packets_dir = ROOT / "eval" / "packets"
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    gt_map = {entry["packet_id"]: entry for entry in manifest["packets"]}

    forbidden_prompt_tokens = (
        "archetype_id",
        "trap_",
        "ctrl_",
        "itgc-",
        "clean_control_baseline",
        "utc_cutoff",
        "inner_join_orphan",
        "stale_admin_filter",
        "screenshot_mismatch",
        "applied_sql_end",
        "where_exclusions",
        "post_term_login_count",
    )
    clean_tables_seen: set[str] = set()
    for pfile in sorted(packets_dir.glob("*.json")):
        pkt = json.loads(pfile.read_text(encoding="utf-8"))
        pid = pkt["packet_id"]
        gt = gt_map[pid]
        params = pkt.get("extract_parameters") or {}
        for spoiler in (
            "hash_reconciled",
            "immutable_sink_count",
            "immutable_sink_sha256",
            "applied_sql_end_date",
            "applied_sql_end_utc",
            "where_exclusions",
            "post_term_login_count",
            "compensating_control",
            "join_type",
        ):
            assert spoiler not in params, f"Spoiler key '{spoiler}' leaked in {pfile.name}"

        report = run_duckdb_crosscheck(pkt, DB_PATH, require_db=True)
        assert report["authoritative_db_checked"] is True
        expected_valid = gt["ipe_verdict"] == "VALID_IPE"
        assert report["count_matches_authoritative"] is expected_valid, f"Count tie-out mismatch for {pid}: {report}"
        assert report["sha256_matches_authoritative"] is expected_valid, f"SHA tie-out mismatch for {pid}: {report}"

        if pkt["archetype_id"] == "clean_control_baseline":
            clean_tables_seen.update(report["referenced_tables"])
        elif pkt["archetype_id"] == "trap_utc_cutoff":
            assert report["mgmt_sql_exception_count"] == 0, f"Cross-variant CloudOps exception leak in {pid}"
        elif pkt["archetype_id"] == "trap_inner_join_orphan":
            assert report["missing_from_mgmt_count"] == 8
            assert report["preview_anomalies"]["flagged_exceptions_in_preview"] == 0
        elif pkt["archetype_id"] == "ctrl_post_term_and_uar" and "0 post-term logins" in str(
            params.get("compensating_control_evidence", "")
        ):
            assert report["population_reconciliation_checks"].get("post_term_login_exceptions") == 0
            pt_previews = [
                r
                for r in pkt["preview_rows"]
                if r.get("finding_type") == "POST_TERM_LOGIN" and r.get("is_exception") is True
            ]
            assert not pt_previews, f"Metadata post-term 0 contradicts preview in {pid}"

        if gt["classification"] == "CONTROL_OPERATING_EXCEPTION":
            assert _rate_control_exception(pkt, report) == gt["pcaob_rating"], f"PCAOB rule drift on {pid}"

        san = sanitize_packet_for_prompt(pkt)
        assert san["packet_id"].startswith("CASE-")
        assert san["control_id"].startswith("CTRL-")

        for regime in ("text_only", "checklist_cot", "duckdb_tool"):
            sys_prompt, usr_prompt = build_prompt_for_packet(
                pkt,
                regime=regime,
                duckdb_report=report if regime == "duckdb_tool" else None,
            )
            combined_low = (sys_prompt + "\n" + usr_prompt).lower()
            for tok in forbidden_prompt_tokens:
                assert tok not in combined_low, f"Prompt leak token '{tok}' in {pfile.name} ({regime})"
            assert "orphan" not in usr_prompt.lower(), f"Keyword 'orphan' leaked in user prompt {pfile.name} ({regime})"

    # Clean controls must span multiple schemas (not just hr_terminations) so DDL+params cannot shortcut
    assert {"hr_terminations", "iam_accounts", "prod_deployments", "sso_auth_logs"}.issubset(clean_tables_seen)

    cd_count = sum(1 for entry in manifest["packets"] if entry.get("pcaob_rating") == "CONTROL_DEFICIENCY")
    assert cd_count >= 4, f"Expected >= 4 CONTROL_DEFICIENCY packets for Gate 3 balance, got {cd_count}"

    # Counterfactual negative control: valid full backup CSV matching authoritative count & SHA must pass Gate 1
    ss_pkt = json.loads((packets_dir / "trap_screenshot_mismatch_v01.json").read_text(encoding="utf-8"))
    ss_report = run_duckdb_crosscheck(ss_pkt, DB_PATH, require_db=True)
    assert ss_report["population_reconciliation_checks"]["backup_q4_failed_or_unverified_count"] > 0
    assert ss_report["missing_from_mgmt_count"] == ss_report["authoritative_expected_count"] - ss_pkt["reported_ipe_count"]
    valid_csv_cf = dict(ss_pkt)
    valid_csv_cf["reported_ipe_count"] = ss_report["authoritative_expected_count"]
    valid_csv_cf["reported_sha256"] = ss_report["authoritative_expected_sha256"]
    cf_report = run_duckdb_crosscheck(valid_csv_cf, DB_PATH, require_db=True)
    assert cf_report["count_matches_authoritative"] is True
    assert cf_report["sha256_matches_authoritative"] is True
    assert _smoke_duckdb_reconciliation_flags(valid_csv_cf, cf_report) == []

    # Security: URL validation, JSON parser CoT brace handling, SQL external-access sandbox & fail-closed DB
    assert _validate_base_url("https://100milionseek.top/v1") == "https://100milionseek.top/v1"
    assert _validate_base_url("http://localhost:11434/v1") == "http://localhost:11434/v1"
    for bad_url in (
        "http://remote-insecure.example/v1",
        "file:///etc/passwd",
        "https://user:pass@100milionseek.top/v1",
        "https://100milionseek.top/v1\nX-Injected: 1",
    ):
        with pytest.raises(ValueError):
            _validate_base_url(bad_url)
    assert _sanitize_untrusted_text("clean\x00\x07text\nok") == "cleantext\nok"

    for bad_sql in (
        "SELECT 1 FROM backup_jobs; COPY (SELECT 1) TO 'evil.csv'",
        "SELECT * FROM read_csv('pyproject.toml')",
        "COPY (SELECT 1) TO 'evil.csv'",
        "ATTACH 'other.db' AS x",
    ):
        with pytest.raises(ValueError):
            _validate_readonly_select_sql(bad_sql)
    blocked_rep = run_duckdb_crosscheck({**ss_pkt, "management_sql": "SELECT * FROM read_csv('pyproject.toml')"}, DB_PATH)
    assert blocked_rep.get("sql_warnings")
    assert not (ROOT / "evil.csv").exists()

    with pytest.raises(FileNotFoundError):
        run_duckdb_crosscheck(ss_pkt, tmp_path / "missing.duckdb", require_db=True)

    cot_parsed = _extract_json_object(
        'Analysis {preliminary note} before output:\n{"gate1_ipe_verdict": "VALID_IPE", '
        '"gate2_classification": "CLEAN_PASS", "gate3_pcaob_rating": "NO_DEFICIENCY", "evidence_basis": "ok"}'
    )
    assert cot_parsed["gate1_ipe_verdict"] == "VALID_IPE"

    # Scorer dict predictions & Gate 1 reject separation from Gate 3 under_escalation_rate
    dict_preds = {
        entry["packet_id"]: {
            "gate1_ipe_verdict": "REJECT_IPE",
            "gate2_classification": "IPE_EXTRACTION_DEFECT",
            "gate3_pcaob_rating": "N/A_INVALID_IPE",
            "model": "test-model",
            "regime": "text_only",
        }
        for entry in manifest["packets"]
    }
    scored_reject = score_predictions(manifest, dict_preds)
    assert scored_reject["under_escalation_rate"] is None
    assert scored_reject["gate3_counts"]["gate1_blocked_deficiencies"] == 14
    assert scored_reject["gate3_conditional_accuracy"] == 0.0
    assert scored_reject["gate3_conditional_macro_f1"] == 0.0
    assert scored_reject["model"] == "test-model"

    # Detective-sensitivity check on ctrl_dev_to_prod_sod_v02 / _v06 + kappa functions
    from eval.score import cohens_kappa, compute_inter_rater_agreement, fleiss_kappa

    gt_list = list(manifest["packets"])
    gt_with_mw_v02_v06 = [
        {
            "packet_id": entry["packet_id"],
            "gate1_ipe_verdict": entry["ipe_verdict"],
            "gate2_classification": entry["classification"],
            "gate3_pcaob_rating": (
                "MATERIAL_WEAKNESS"
                if entry["packet_id"] in {"ctrl_dev_to_prod_sod_v02", "ctrl_dev_to_prod_sod_v06"}
                else entry["pcaob_rating"]
            ),
        }
        for entry in gt_list
    ]
    sens_res = score_predictions(manifest, gt_with_mw_v02_v06)
    assert math.isclose(sens_res["gate3_pcaob_accuracy"], 47 / 49, abs_tol=1e-6)
    assert math.isclose(sens_res["gate3_conditional_accuracy"], 12 / 14, abs_tol=1e-6)
    assert math.isclose(sens_res["gate3_detective_sensitivity_accuracy"], 1.0, abs_tol=1e-6)
    assert math.isclose(sens_res["gate3_conditional_detective_accuracy"], 1.0, abs_tol=1e-6)

    assert math.isclose(cohens_kappa(["A", "B", "A"], ["A", "B", "A"]), 1.0, abs_tol=1e-9)
    assert math.isclose(
        fleiss_kappa([["VALID_IPE", "VALID_IPE"], ["REJECT_IPE", "REJECT_IPE"]], ("VALID_IPE", "REJECT_IPE")),
        1.0,
        abs_tol=1e-9,
    )
    ag = compute_inter_rater_agreement({"r1": gt_with_mw_v02_v06, "r2": gt_with_mw_v02_v06})
    assert ag["shared_packets"] == 49
    assert math.isclose(ag["gates"]["gate3_pcaob_rating"]["fleiss_kappa"], 1.0, abs_tol=1e-9)

    # Fail-closed runner leaves zero orphan files & rejects resume regime mismatch
    orphan_out = tmp_path / "orphan_preds.jsonl"
    with pytest.raises(RuntimeError):
        run_benchmark(
            regime="text_only",
            packets_dir=packets_dir,
            logs_dir=tmp_path,
            output_predictions=orphan_out,
            api_key="",
        )
    assert not orphan_out.exists()

    smoke = run_benchmark(
        regime="text_only",
        packets_dir=packets_dir,
        logs_dir=tmp_path,
        duckdb_path=DB_PATH,
        dry_run_deterministic=True,
        limit=1,
    )
    with pytest.raises(ValueError, match="mismatch"):
        run_benchmark(
            regime="checklist_cot",
            packets_dir=packets_dir,
            logs_dir=tmp_path,
            duckdb_path=DB_PATH,
            dry_run_deterministic=True,
            limit=2,
            resume_from=Path(smoke["predictions_path"]),
        )
