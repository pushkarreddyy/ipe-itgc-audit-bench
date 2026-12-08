# Evaluation Leaderboard (`ipe-itgc-audit-bench`)

Only verified blind human reviews (`eval/human_metrics.json`) and live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) appear below.

![IPE & ITGC Audit Benchmark Results](docs/leaderboard_chart.svg)

| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | Gate 3 PCAOB Acc | Under-Escalation Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemini-4-hydrogen-subagent | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| deepseek-v4.1-flash-free | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 0.980 | 0.918 | 0.000 |
| qwen/qwen3.8-27b | `text_only` | 49 | 0.571 | 0.750 | 0.000 | 0.571 | 0.469 | 0.357 |

## Reproduce & Update Leaderboard

```bash
python -m eval.human_review_cli
python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini
python -m eval.score --predictions eval/logs/<run_id>_predictions.jsonl --output eval/logs/<run_id>_metrics.json
python -m eval.leaderboard
```
