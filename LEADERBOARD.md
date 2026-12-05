# Evaluation Leaderboard (`ipe-itgc-audit-bench`)

Only verified blind human reviews (`eval/human_metrics.json`) and live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) appear below.

![IPE & ITGC Audit Benchmark Results](docs/leaderboard_chart.svg)

| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | Gate 3 PCAOB Acc | Under-Escalation Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| openai/gpt-oss-120b | `duckdb_tool` | 49 | 0.980 | 0.000 | 0.048 | 0.980 | 0.837 | 0.357 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 49 | 0.980 | 0.000 | 0.048 | 0.980 | 0.816 | 0.571 |
| qwen/qwen3.8-27b | `duckdb_tool` | 49 | 0.980 | 0.000 | 0.048 | 0.980 | 0.816 | 0.429 |
| openai/gpt-oss-120b | `checklist_cot` | 49 | 0.857 | 0.000 | 0.333 | 0.837 | 0.776 | 0.714 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 49 | 0.918 | 0.000 | 0.190 | 0.918 | 0.755 | 0.786 |
| qwen/qwen3.7-flash:free | `text_only` | 49 | 0.673 | 0.143 | 0.571 | 0.612 | 0.592 | 0.929 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 49 | 0.510 | 0.429 | 0.571 | 0.510 | 0.490 | 0.929 |

## Reproduce & Update Leaderboard

```bash
python -m eval.human_review_cli
python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini
python -m eval.score --predictions eval/logs/<run_id>_predictions.jsonl --output eval/logs/<run_id>_metrics.json
python -m eval.leaderboard
```
