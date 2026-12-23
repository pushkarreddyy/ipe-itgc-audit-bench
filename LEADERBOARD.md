# Evaluation Leaderboard (`ipe-itgc-audit-bench`)

Live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) and optional blind human reviews (`eval/human_metrics.json`, once populated) appear below. Full CIs, McNemar tests, negative controls, and per-archetype tables live in `docs/RESULTS_ANALYSIS.md` (`python -m eval.analyze`).

![IPE & ITGC Audit Benchmark Results](docs/leaderboard_chart.svg)

| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | G3 All | G3 Cond (n=14) | G3 mF1 (n=14) | G3 Det | Under-Esc |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemini-4-hydrogen | `checklist_cot` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| gemini-4-hydrogen | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| gemini-4-hydrogen | `sql_authoring` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| openai/gpt-oss-120b | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.959 | 0.857 | 0.792 | 1.000 | 0.000 |
| deepseek-v4.1-flash-free | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.939 | 0.786 | 0.711 | 0.980 | 0.000 |
| gemini-4-hydrogen | `text_only` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.939 | 0.786 | 0.798 | 0.939 | 0.214 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.939 | 0.786 | 0.711 | 0.980 | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.898 | 0.643 | 0.593 | 0.898 | 0.143 |
| qwen/qwen3.8-27b | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.898 | 0.643 | 0.459 | 0.918 | 0.000 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` | 49 | 0.857 | 0.250 | 0.000 | 0.857 | 0.816 | 0.857 | 0.792 | 0.857 | 0.000 |
| qwen/qwen3.8-27b | `checklist_cot` | 49 | 0.857 | 0.250 | 0.000 | 0.857 | 0.755 | 0.643 | 0.459 | 0.776 | 0.000 |
| deepseek-v4.1-flash-free | `checklist_cot` | 49 | 0.857 | 0.214 | 0.048 | 0.857 | 0.816 | 0.786 | 0.767 | 0.857 | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 49 | 0.837 | 0.286 | 0.000 | 0.837 | 0.796 | 0.857 | 0.806 | 0.796 | 0.000 |
| openai/gpt-oss-120b | `checklist_cot` | 49 | 0.837 | 0.250 | 0.048 | 0.837 | 0.816 | 0.857 | 0.811 | 0.837 | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `sql_authoring` | 49 | 0.796 | 0.357 | 0.000 | 0.796 | 0.653 | 0.500 | 0.389 | 0.653 | 0.214 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` | 49 | 0.796 | 0.357 | 0.000 | 0.796 | 0.612 | 0.357 | 0.362 | 0.612 | 0.429 |
| openai/gpt-oss-120b | `text_only` | 49 | 0.612 | 0.643 | 0.048 | 0.612 | 0.490 | 0.571 | 0.370 | 0.531 | 0.000 |
| qwen/qwen3.8-27b | `text_only` | 49 | 0.571 | 0.750 | 0.000 | 0.571 | 0.469 | 0.643 | 0.483 | 0.469 | 0.357 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 49 | 0.429 | 1.000 | 0.000 | 0.429 | 0.245 | 0.357 | 0.289 | 0.245 | 0.643 |

### Provenance Notes

- `gemini-4-hydrogen`: evaluated via zero-context blind session (`blind_case_id` / `SANITIZED` prompt) rather than automated `eval.run_bench` API HTTP transport (no `_raw.jsonl` transcript).

## Reproduce & Update Leaderboard

```bash
python -m eval.human_review_cli
python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini
python -m eval.score --predictions eval/logs/<run_id>.jsonl --output eval/logs/<run_id>_metrics.json
python -m eval.leaderboard
python -m eval.analyze
```
