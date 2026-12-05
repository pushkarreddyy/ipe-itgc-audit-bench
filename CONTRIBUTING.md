# Contributing & Verification Guide

## Development Standards

1. **Deterministic Ground Truth Only**: Every label in `traps/manifest.json` and `eval/packets_manifest.json` must derive deterministically from DuckDB `EXCEPT` set differences, row counts, sorted-row SHA-256 checksums, or codified PCAOB AS 2201 rules. Never use LLM-as-a-judge or model-generated labels.
2. **Terminology Clarity**: Always spell out **AICPA SOC 2** (System and Organization Controls vendor attestation) and never conflate it with Security Operations Center (SOC) alert monitoring or CVE vulnerability triage.
3. **Human Baseline Discipline**: Complete blind reviews in [eval/human_baseline.csv](eval/human_baseline.csv) before inspecting model prediction logs, then score via `python -m eval.score --predictions eval/human_baseline.csv`.

## Pre-Push Verification Commands

Run all three checks locally before committing or tagging changes:

```bash
pytest -v
python scripts/verify_repo.py
ruff check .
```
