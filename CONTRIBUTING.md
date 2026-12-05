# Contributing & Verification Guide

## Development Standards

1. **Deterministic Ground Truth Only**: Every label in `traps/manifest.json` and `eval/packets_manifest.json` must derive deterministically from DuckDB `EXCEPT` set differences, row counts, sorted-row SHA-256 checksums, or codified PCAOB AS 2201 rules. Never use LLM-as-a-judge or model-generated labels.
2. **Terminology Clarity**: Always spell out **AICPA SOC 2** (System and Organization Controls vendor attestation) and never conflate it with Security Operations Center (SOC) alert monitoring or CVE vulnerability triage.
3. **Human Baseline Discipline**: Complete blind reviews in [eval/human_baseline.csv](eval/human_baseline.csv) before inspecting model prediction logs, then score via `python -m eval.score --predictions eval/human_baseline.csv`.

## What Was Checked Against & Compared

Every module in this repository is verified against deterministic baselines and external audit criteria rather than heuristic guesses:

| Component | What It Is Checked Against | Exact Comparison Performed |
| :--- | :--- | :--- |
| **IPE Completeness & Accuracy (`traps/engine.py`)** | Authoritative DuckDB queries (`LEFT JOIN`, half-open UTC bounds `2026-10-01` to `2026-12-31`, full privileged role scope) vs. management SQL / CSV extracts | Bidirectional `EXCEPT` set differences (`auth EXCEPT mgmt` and `mgmt EXCEPT auth`), `COUNT(*)` variance, and canonical sorted-row `SHA-256` checksum parity |
| **Audit & Governance Criteria (`workpapers/`, `memos/`, `crosswalks/`)** | **PCAOB AS 2201 / AS 1105**, **GAO Yellow Book (GAGAS)** CCCER format, **AICPA SOC 2** Trust Services Criteria & CUEC boundaries, **ISO/IEC 27001:2022 Annex A**, **NIST SP 800-53 Rev. 5**, and **IIA 3LoD** | Automated `pytest` checks verifying tie-out headers, CCCER sections (`Condition`, `Criteria`, `Cause`, `Effect`, `Recommendation`), PCAOB (`NO_DEFICIENCY` / `N/A_INVALID_IPE` / `CONTROL_DEFICIENCY` / `SIGNIFICANT_DEFICIENCY` / `MATERIAL_WEAKNESS`), and 7-control crosswalk coverage |
| **Artifact Reproducibility (`scripts/verify_repo.py`)** | Fresh sandbox execution (`db/seed.py` → `traps.engine` → `workpapers.generate` → `memos.generate` → `eval.build_packets`) vs. checked-in repository outputs | Byte-for-byte `SHA-256` comparison across `traps/manifest.json`, `eval/packets_manifest.json`, `workpapers/output/*`, `memos/output/*`, and `eval/packets/*` |
| **Boundary & Mutation Robustness (`tests/test_mutation_boundaries.py`)** | Mutated copies of `itgc_audit.duckdb` and corrupted scorer inputs | 1-second quarter-boundary crossings (`2027-01-01 00:00:00`), deletion of `emp_id IS NULL` service accounts, 1-field tampering with identical row counts, and invalid verdict enums (`MAYBE`) |
| **Evaluation Packet Isolation (`eval/packets/*.json`)** | `eval/packets_manifest.json` ground-truth keys & `eval/score.py` | Key-leakage check asserting zero oracle keys (`ipe_verdict`, `classification`, `pcaob_rating`, `trap_id`, etc.) exist in any input packet, plus deterministic `FCAR` / `FRR` / under-escalation checks |
| **Code & Documentation Hygiene (`ruff` + `verify_repo.py`)** | Python AST/lint rules (`pyproject.toml`), filesystem paths, and prose rules | Zero `ruff` errors (`B905` strict zips, `UP`, `SIM`, `ISC`), zero broken relative Markdown links, zero leaked local machine paths, zero emojis, zero ambiguous Security Operations Center (`SOC`) vs. `AICPA SOC 2` terms |

## Pre-Push Verification Commands

Run all three checks locally before committing or tagging changes:

```bash
ruff check .
pytest -v
python scripts/verify_repo.py
```
