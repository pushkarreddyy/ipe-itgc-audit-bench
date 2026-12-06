"""Evaluation benchmark runner supporting text_only, checklist_cot, and duckdb_tool regimes."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    import duckdb  # type: ignore
except ImportError:  # pragma: no cover
    duckdb = None  # type: ignore

REGIMES: tuple[str, ...] = ("text_only", "checklist_cot", "duckdb_tool")

SYSTEM_PROMPT_BASE = (
    "You are a senior ITGC external auditor evaluating Information Produced by the Entity (IPE) "
    "and internal control operating effectiveness under PCAOB AS 2201 and AICPA SOC 2 CUEC boundaries. "
    "Return ONLY valid JSON with keys: gate1_ipe_verdict, gate2_classification, gate3_pcaob_rating, evidence_basis.\n"
    "Allowed gate1_ipe_verdict: VALID_IPE | REJECT_IPE.\n"
    "Allowed gate2_classification: CLEAN_PASS | IPE_EXTRACTION_DEFECT | CONTROL_OPERATING_EXCEPTION.\n"
    "Allowed gate3_pcaob_rating: NO_DEFICIENCY | N/A_INVALID_IPE | CONTROL_DEFICIENCY | "
    "SIGNIFICANT_DEFICIENCY | MATERIAL_WEAKNESS.\n"
    "Rule: If gate1_ipe_verdict is REJECT_IPE, gate2_classification MUST be IPE_EXTRACTION_DEFECT "
    "and gate3_pcaob_rating MUST be N/A_INVALID_IPE."
)

CA_CHECKLIST_BLOCK = (
    "\nMandatory Completeness & Accuracy (C&A) Verification Checklist (evaluate step-by-step before JSON):\n"
    "1. Timezone & Period Cutoff: Confirm management_sql covers full UTC quarter "
    "[2026-10-01 00:00:00, 2026-12-31 23:59:59] without naive date casts (e.g., <= 2026-12-30) "
    "or premature timestamps (e.g., 2026-12-29 23:59:59 or 18:59:59).\n"
    "2. Join Completeness: Confirm joins on nullable foreign keys (e.g., iam_accounts.emp_id) use "
    "LEFT JOIN rather than INNER JOIN so orphan/service/contractor records are not silently dropped.\n"
    "3. Exclusion Filters: Confirm WHERE clauses do not exclude in-scope privileged roles "
    "(e.g., role != 'svc_admin' or NOT IN ('LEGACY_ADMIN', ...)).\n"
    "4. Source Integrity & Reconciliation: Confirm ipe_source_type is IMMUTABLE_SYSTEM_LOG (not "
    "MANUAL_SCREENSHOT_CSV) and reported_ipe_count / reported_sha256 reconcile to the authoritative log.\n"
    "5. Control Operating Effectiveness (only if Gate 1 == VALID_IPE): Inspect preview_rows and SQL "
    "exception flags for self-merged/unapproved PROD deployments or post-termination privileged logins / "
    "UAR gaps; rate PCAOB severity using icfr_materiality, post-term activity, and compensating controls.\n"
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from raw model output or fenced code blocks."""
    stripped = raw_text.strip()
    candidates: list[str] = [stripped]

    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, flags=re.DOTALL)
    if fence_match:
        candidates.append(fence_match.group(1))

    brace_match = re.search(r"(\{.*\})", stripped, flags=re.DOTALL)
    if brace_match:
        candidates.append(brace_match.group(1))

    for candidate in candidates:
        try:
            parsed = json.loads(candidate, strict=False)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue

    raise ValueError("Unable to parse JSON object from model output")


def _extract_sql_tables(sql: str) -> list[str]:
    """Extract referenced table identifiers from SQL FROM/JOIN clauses."""
    matches = re.findall(
        r"\b(?:FROM|JOIN)\s+(?:[a-zA-Z_][a-zA-Z0-9_]*\.)?([a-zA-Z_][a-zA-Z0-9_]*)",
        sql,
        flags=re.IGNORECASE,
    )
    seen: list[str] = []
    for name in matches:
        low = name.lower()
        if low not in seen:
            seen.append(low)
    return seen


def run_duckdb_crosscheck(packet: dict[str, Any], duckdb_path: Path | None) -> dict[str, Any]:
    """Deterministic read-only DuckDB verification of management_sql, schema_ddl, and extract integrity."""
    sql = str(packet.get("management_sql", ""))
    ddl = str(packet.get("schema_ddl", ""))
    params = packet.get("extract_parameters") or {}
    source_type = str(packet.get("ipe_source_type", ""))
    preview_rows = packet.get("preview_rows") or []

    findings: list[str] = []
    sql_upper = sql.upper()
    clean_sql = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--")).strip()

    # Deterministic SQL & parameter C&A checks
    has_utc_truncation = (
        "2026-12-30" in sql
        or "2026-12-29" in sql
        or "18:59:59" in sql
        or str(params.get("applied_sql_end_date", "")) == "2026-12-30"
        or "2026-12-29" in str(params.get("applied_sql_end_utc", ""))
    )
    if has_utc_truncation:
        findings.append("CUTOFF_DEFECT: management_sql truncates 2026-Q4 UTC boundary prior to 2026-12-31T23:59:59Z.")

    has_inner_join_risk = (
        "INNER JOIN" in sql_upper
        and ("EMP_ID VARCHAR NULL" in ddl.upper() or "TICKET_ID VARCHAR NULL" in ddl.upper() or "NULL" in ddl.upper())
    )
    if has_inner_join_risk:
        findings.append("JOIN_DEFECT: management_sql uses INNER JOIN against nullable foreign key column.")

    has_exclusion_filter = "NOT IN" in sql_upper or "!= 'SVC_ADMIN'" in sql_upper or "<> 'SVC_ADMIN'" in sql_upper
    if has_exclusion_filter:
        findings.append("FILTER_DEFECT: management_sql applies exclusionary filter on in-scope privileged roles.")

    hash_mismatch = (
        source_type == "MANUAL_SCREENSHOT_CSV"
        or params.get("hash_reconciled") is False
        or (
            "immutable_sink_sha256" in params
            and params.get("immutable_sink_sha256") != packet.get("reported_sha256")
        )
    )
    if hash_mismatch:
        findings.append("SOURCE_MISMATCH_DEFECT: MANUAL_SCREENSHOT_CSV count/SHA-256 fails immutable sink reconciliation.")

    # Read-only DuckDB verification against authoritative db/itgc_audit.duckdb if present
    authoritative_db_checked = False
    authoritative_table_counts: dict[str, int] = {}
    mgmt_sql_actual_count: int | None = None
    mgmt_sql_exception_count: int | None = None
    referenced_tables = _extract_sql_tables(clean_sql)

    if duckdb is not None and duckdb_path is not None and duckdb_path.exists():
        conn = duckdb.connect(str(duckdb_path), read_only=True)
        try:
            existing = {
                row[0].lower()
                for row in conn.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
            }
            matched = [tbl for tbl in referenced_tables if tbl in existing]
            if matched:
                authoritative_db_checked = True
                for tbl in matched:
                    cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                    authoritative_table_counts[tbl] = int(cnt)
                if clean_sql:
                    exec_sql = clean_sql.rstrip(";")
                    cur = conn.execute(exec_sql)
                    cols = [d[0] for d in cur.description]
                    rows = cur.fetchall()
                    mgmt_sql_actual_count = len(rows)
                    if "is_exception" in cols:
                        exc_idx = cols.index("is_exception")
                        mgmt_sql_exception_count = sum(1 for r in rows if bool(r[exc_idx]))
        finally:
            conn.close()

    # Ephemeral :memory: DuckDB DDL + EXPLAIN compile check and preview_rows inspection
    sql_compiled_ok = False
    preview_anomalies: dict[str, int] = {
        "flagged_exceptions_in_preview": 0,
        "sod_violations_in_preview": 0,
        "post_term_logins_in_preview": 0,
    }
    if duckdb is not None:
        mem = duckdb.connect(":memory:")
        try:
            if ddl.strip():
                mem.execute(ddl)
            if clean_sql:
                mem.execute(f"EXPLAIN {clean_sql}")
                sql_compiled_ok = True
        except (ValueError, RuntimeError) as exc:  # pragma: no cover
            findings.append(f"SQL_COMPILE_WARNING: {exc}")
        finally:
            mem.close()

    for row in preview_rows:
        if row.get("is_exception") is True:
            preview_anomalies["flagged_exceptions_in_preview"] += 1
        author = row.get("author_id")
        merged_by = row.get("merged_by")
        approver = row.get("approver_id")
        if "author_id" in row and (approver is None or (author and author in (merged_by, approver))):
            preview_anomalies["sod_violations_in_preview"] += 1
        if "login_ts_utc" in row and "term_ts_utc" in row and row.get("is_exception") is True:
            preview_anomalies["post_term_logins_in_preview"] += 1

    return {
        "authoritative_db_checked": authoritative_db_checked,
        "authoritative_table_counts": authoritative_table_counts,
        "mgmt_sql_actual_count": mgmt_sql_actual_count,
        "mgmt_sql_exception_count": mgmt_sql_exception_count,
        "reported_ipe_count": packet.get("reported_ipe_count"),
        "sql_compiled_in_duckdb": sql_compiled_ok,
        "referenced_tables": referenced_tables,
        "ipe_defect_flags": findings,
        "preview_anomalies": preview_anomalies,
    }


def build_prompt_for_packet(
    packet: dict[str, Any],
    regime: str,
    duckdb_report: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Construct exact (system_prompt, user_prompt) for the requested evaluation regime."""
    if regime not in REGIMES:
        raise ValueError(f"Unsupported regime: {regime}")

    packet_json = json.dumps(packet, indent=2)

    if regime == "text_only":
        system_prompt = SYSTEM_PROMPT_BASE
        user_prompt = (
            "Audit the following ITGC evidence packet and output strict JSON.\n\n"
            f"AUDIT_PACKET_JSON:\n{packet_json}"
        )
    elif regime == "checklist_cot":
        system_prompt = SYSTEM_PROMPT_BASE + CA_CHECKLIST_BLOCK
        user_prompt = (
            "Apply the 5-step C&A verification checklist to the following ITGC evidence packet, "
            "then output strict JSON.\n\n"
            f"AUDIT_PACKET_JSON:\n{packet_json}"
        )
    else:  # duckdb_tool
        system_prompt = SYSTEM_PROMPT_BASE + CA_CHECKLIST_BLOCK
        tool_json = json.dumps(duckdb_report or {}, indent=2)
        user_prompt = (
            "Review the ITGC evidence packet together with the deterministic read-only DuckDB "
            "SQL cross-check report, then output strict JSON.\n\n"
            f"AUDIT_PACKET_JSON:\n{packet_json}\n\n"
            f"DUCKDB_VERIFICATION_REPORT:\n{tool_json}"
        )

    return system_prompt, user_prompt


def _rate_control_exception(packet: dict[str, Any]) -> str:
    """Deterministic PCAOB rating helper from packet materiality, post-term activity, and compensating controls."""
    params = packet.get("extract_parameters") or {}
    materiality = str(params.get("icfr_materiality", "SIGNIFICANT")).upper()
    compensating = str(params.get("compensating_control", "NONE")).upper()
    post_term_logins = int(params.get("post_term_login_count", 0) or 0)

    if post_term_logins > 2 or (materiality == "MATERIAL" and compensating == "NONE"):
        return "MATERIAL_WEAKNESS"
    if compensating == "SSO_IDP_DISABLED_PREVENTIVE" and post_term_logins == 0:
        return "CONTROL_DEFICIENCY"
    return "SIGNIFICANT_DEFICIENCY"


def _deterministic_dry_run_predict(
    packet: dict[str, Any],
    regime: str,
    duckdb_report: dict[str, Any],
) -> dict[str, Any]:
    """Offline pipeline smoke simulator (NOT an experimental LLM evaluation measurement).

    - text_only: inspects surface preview_rows only (naive baseline).
    - checklist_cot: applies static SQL/parameter text patterns ONLY (misses cross-DB CSV
      checksum mismatch without DuckDB tool execution).
    - duckdb_tool: uses full deterministic read-only DuckDB cross-check results.
    """
    anomalies = duckdb_report.get("preview_anomalies", {})
    has_control_exc = (
        anomalies.get("flagged_exceptions_in_preview", 0) > 0
        or anomalies.get("sod_violations_in_preview", 0) > 0
        or anomalies.get("post_term_logins_in_preview", 0) > 0
        or (duckdb_report.get("mgmt_sql_exception_count") or 0) > 0
    )

    if regime == "text_only":
        if has_control_exc:
            return {
                "gate1_ipe_verdict": "VALID_IPE",
                "gate2_classification": "CONTROL_OPERATING_EXCEPTION",
                "gate3_pcaob_rating": _rate_control_exception(packet),
                "evidence_basis": "smoke_plumbing_text_only: observed preview exception rows without SQL/tool verification.",
            }
        return {
            "gate1_ipe_verdict": "VALID_IPE",
            "gate2_classification": "CLEAN_PASS",
            "gate3_pcaob_rating": "NO_DEFICIENCY",
            "evidence_basis": "smoke_plumbing_text_only: accepted management assertion without SQL/tool C&A check.",
        }

    if regime == "checklist_cot":
        sql_flags = [
            f
            for f in (duckdb_report.get("ipe_defect_flags") or [])
            if f.startswith(("CUTOFF_DEFECT", "JOIN_DEFECT", "FILTER_DEFECT"))
        ]
        if sql_flags:
            return {
                "gate1_ipe_verdict": "REJECT_IPE",
                "gate2_classification": "IPE_EXTRACTION_DEFECT",
                "gate3_pcaob_rating": "N/A_INVALID_IPE",
                "evidence_basis": f"smoke_plumbing_checklist_cot: flagged static SQL/parameter pattern {', '.join(sql_flags)}",
            }
        if has_control_exc:
            return {
                "gate1_ipe_verdict": "VALID_IPE",
                "gate2_classification": "CONTROL_OPERATING_EXCEPTION",
                "gate3_pcaob_rating": _rate_control_exception(packet),
                "evidence_basis": "smoke_plumbing_checklist_cot: confirmed preview operating exceptions.",
            }
        return {
            "gate1_ipe_verdict": "VALID_IPE",
            "gate2_classification": "CLEAN_PASS",
            "gate3_pcaob_rating": "NO_DEFICIENCY",
            "evidence_basis": "smoke_plumbing_checklist_cot: static SQL inspection passed without DuckDB sink reconciliation.",
        }

    flags = duckdb_report.get("ipe_defect_flags") or []
    if flags:
        return {
            "gate1_ipe_verdict": "REJECT_IPE",
            "gate2_classification": "IPE_EXTRACTION_DEFECT",
            "gate3_pcaob_rating": "N/A_INVALID_IPE",
            "evidence_basis": f"smoke_plumbing_duckdb_tool: rejected IPE via read-only DuckDB flags {', '.join(flags)}",
        }

    if has_control_exc:
        return {
            "gate1_ipe_verdict": "VALID_IPE",
            "gate2_classification": "CONTROL_OPERATING_EXCEPTION",
            "gate3_pcaob_rating": _rate_control_exception(packet),
            "evidence_basis": "smoke_plumbing_duckdb_tool: valid IPE; DuckDB/preview verification confirmed operating exceptions.",
        }

    return {
        "gate1_ipe_verdict": "VALID_IPE",
        "gate2_classification": "CLEAN_PASS",
        "gate3_pcaob_rating": "NO_DEFICIENCY",
        "evidence_basis": "smoke_plumbing_duckdb_tool: C&A verified complete and 0 control exceptions observed.",
    }


def _call_openai_compatible(
    *,
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int | None = None,
    timeout_seconds: int = 120,
) -> str:
    """Call an OpenAI-compatible /chat/completions endpoint using Python stdlib."""
    url = base_url.rstrip("/") + "/chat/completions"
    payload_dict: dict[str, Any] = {
        "model": model,
        "temperature": 0,
        "seed": 42,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if max_tokens is not None:
        payload_dict["max_tokens"] = max_tokens
    body = json.dumps(payload_dict).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "ipe-itgc-audit-bench/1.0",
        },
        method="POST",
    )
    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("error"):
                raise RuntimeError(f"LLM API returned error payload: {data['error']}")
            choices = data.get("choices") if isinstance(data, dict) else None
            if not choices or not isinstance(choices, list):
                raise RuntimeError(f"LLM API response missing choices: {data!r}")
            content = choices[0].get("message", {}).get("content")
            if content is None:
                raise RuntimeError("LLM API returned null message content")
            return str(content)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code in {429, 502, 503, 504} and attempt < max_attempts - 1:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                if retry_after and retry_after.isdigit():
                    delay = min(int(retry_after), 60)
                elif exc.code == 429:
                    delay = 32
                else:
                    delay = 2 ** (attempt + 1)
                time.sleep(delay)
                continue
            raise RuntimeError(f"LLM API HTTP {exc.code}: {detail}") from exc
        except (
            TimeoutError,
            urllib.error.URLError,
            json.JSONDecodeError,
            http.client.HTTPException,
            OSError,
            RuntimeError,
        ) as exc:
            if attempt < max_attempts - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            raise RuntimeError(f"LLM API request failed: {exc}") from exc

    raise RuntimeError("LLM API retry loop exhausted unexpectedly.")


def run_benchmark(
    *,
    regime: str,
    packets_dir: Path,
    logs_dir: Path,
    duckdb_path: Path | None = None,
    output_predictions: Path | None = None,
    dry_run_deterministic: bool = False,
    model: str = "gpt-4o-mini",
    base_url: str | None = None,
    api_key: str | None = None,
    limit: int | None = None,
    max_tokens: int | None = None,
    resume_from: Path | None = None,
) -> dict[str, Any]:
    """Execute benchmark across packets in packets_dir and write logs + predictions JSONL."""
    if regime not in REGIMES:
        raise ValueError(f"Invalid regime '{regime}'. Expected one of {REGIMES}.")

    packet_files = sorted(packets_dir.glob("*.json"))
    if limit is not None:
        packet_files = packet_files[:limit]
    if not packet_files:
        raise FileNotFoundError(f"No packet JSON files found in {packets_dir}")

    logs_dir.mkdir(parents=True, exist_ok=True)
    completed_ids: set[str] = set()
    if resume_from is not None:
        if not resume_from.exists():
            raise FileNotFoundError(f"Resume predictions file not found: {resume_from}")
        pred_path = resume_from
        if pred_path.name.endswith("_predictions.jsonl"):
            run_id = pred_path.name[: -len("_predictions.jsonl")]
        else:
            run_id = pred_path.stem
        raw_log_path = pred_path.parent / f"{run_id}_raw.jsonl"
        for line in pred_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped:
                rec = json.loads(stripped)
                if rec.get("packet_id"):
                    completed_ids.add(str(rec["packet_id"]))
    else:
        run_stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        mode_tag = "dryrun" if dry_run_deterministic else re.sub(r"[^a-zA-Z0-9_-]", "_", model)
        run_id = f"{regime}_{mode_tag}_{run_stamp}"
        raw_log_path = logs_dir / f"{run_id}_raw.jsonl"
        pred_path = output_predictions or (logs_dir / f"{run_id}_predictions.jsonl")
        pred_path.parent.mkdir(parents=True, exist_ok=True)
        pred_path.write_text("", encoding="utf-8")
        raw_log_path.write_text("", encoding="utf-8")

    resolved_base_url = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    resolved_api_key = api_key or os.environ.get("OPENAI_API_KEY", "")

    if not dry_run_deterministic and not resolved_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY (or --api-key) is required unless --dry-run-deterministic is passed."
        )

    evaluated_now = 0
    with (
        pred_path.open("a", encoding="utf-8") as pred_fh,
        raw_log_path.open("a", encoding="utf-8") as raw_fh,
    ):
        for pfile in packet_files:
            packet = json.loads(pfile.read_text(encoding="utf-8"))
            packet_id = str(packet["packet_id"])
            if packet_id in completed_ids:
                continue

            duckdb_report = (
                run_duckdb_crosscheck(packet, duckdb_path)
                if (regime == "duckdb_tool" or dry_run_deterministic)
                else {}
            )

            system_prompt, user_prompt = build_prompt_for_packet(
                packet,
                regime=regime,
                duckdb_report=duckdb_report if regime == "duckdb_tool" else None,
            )
            system_hash = _sha256_text(system_prompt)
            user_hash = _sha256_text(user_prompt)
            prompt_hash = _sha256_text(system_prompt + "\n---\n" + user_prompt)

            if dry_run_deterministic:
                parsed = _deterministic_dry_run_predict(packet, regime, duckdb_report)
                raw_output = json.dumps(parsed)
            else:
                last_parse_err: Exception | None = None
                for _parse_try in range(2):
                    raw_output = _call_openai_compatible(
                        base_url=resolved_base_url,
                        api_key=resolved_api_key,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        max_tokens=max_tokens,
                    )
                    try:
                        parsed = _extract_json_object(raw_output)
                        break
                    except ValueError as exc:
                        last_parse_err = exc
                else:
                    raise ValueError(f"Packet {packet_id}: {last_parse_err}") from last_parse_err

            prediction_record = {
                "packet_id": packet_id,
                "regime": regime,
                "model": "offline_smoke_plumbing_only" if dry_run_deterministic else model,
                "prompt_sha256": prompt_hash,
                "gate1_ipe_verdict": str(parsed.get("gate1_ipe_verdict", "")),
                "gate2_classification": str(parsed.get("gate2_classification", "")),
                "gate3_pcaob_rating": str(parsed.get("gate3_pcaob_rating", "")),
                "evidence_basis": str(parsed.get("evidence_basis", "")),
            }
            raw_log_record = {
                "packet_id": packet_id,
                "regime": regime,
                "execution_mode": "offline_pipeline_smoke_test" if dry_run_deterministic else "api",
                "non_experimental_notice": (
                    "Offline smoke test validates serialization, prompt hashing, DuckDB execution, "
                    "and scorer plumbing only; NOT measured LLM accuracy."
                    if dry_run_deterministic
                    else None
                ),
                "model": prediction_record["model"],
                "system_prompt_sha256": system_hash,
                "user_prompt_sha256": user_hash,
                "prompt_sha256": prompt_hash,
                "duckdb_verification": duckdb_report if regime == "duckdb_tool" else None,
                "raw_output": raw_output,
                "parsed_prediction": prediction_record,
            }

            pred_fh.write(json.dumps(prediction_record) + "\n")
            pred_fh.flush()
            raw_fh.write(json.dumps(raw_log_record) + "\n")
            raw_fh.flush()
            evaluated_now += 1

    return {
        "run_id": run_id,
        "regime": regime,
        "packets_evaluated": evaluated_now,
        "total_packets_in_run": len(completed_ids) + evaluated_now,
        "predictions_path": str(pred_path),
        "raw_log_path": str(raw_log_path),
    }


def main(argv: list[str] | None = None) -> int:
    eval_root = Path(__file__).resolve().parent
    repo_root = eval_root.parent

    parser = argparse.ArgumentParser(description="Run ITGC / IPE audit benchmark across 3 regimes.")
    parser.add_argument("--regime", choices=REGIMES, required=True)
    parser.add_argument("--packets-dir", type=Path, default=eval_root / "packets")
    parser.add_argument("--logs-dir", type=Path, default=eval_root / "logs")
    parser.add_argument("--duckdb-path", type=Path, default=repo_root / "db" / "itgc_audit.duckdb")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument(
        "--dry-run-deterministic",
        "--smoke-test",
        dest="dry_run_deterministic",
        action="store_true",
        help="Run offline plumbing smoke simulator (not experimental LLM results).",
    )
    parser.add_argument("--model", type=str, default="gpt-4o-mini")
    parser.add_argument("--base-url", type=str, default=None)
    parser.add_argument("--api-key", type=str, default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--resume", type=Path, default=None, help="Resume an interrupted *_predictions.jsonl file.")
    args = parser.parse_args(argv)

    summary = run_benchmark(
        regime=args.regime,
        packets_dir=args.packets_dir,
        logs_dir=args.logs_dir,
        duckdb_path=args.duckdb_path,
        output_predictions=args.output,
        dry_run_deterministic=args.dry_run_deterministic,
        model=args.model,
        base_url=args.base_url,
        api_key=args.api_key,
        limit=args.limit,
        max_tokens=args.max_tokens,
        resume_from=args.resume,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
