# Evaluation Leaderboard (`ipe-itgc-audit-bench`)

Only verified blind human reviews (`eval/human_metrics.json`) and live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) appear below.

![IPE & ITGC Audit Benchmark Results](docs/leaderboard_chart.svg)

| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | Gate 3 PCAOB Acc | Under-Escalation Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| openai/gpt-oss-120b | `duckdb_tool` | 49 | 1.000 | 0.000 | 0.000 | 1.000 | 0.857 | 0.429 |
| deepseek/deepseek-flash-free:free | `text_only` | 49 | 0.816 | 0.000 | 0.429 | 0.816 | 0.776 | 0.429 |
| nvidia/nemotron-3.5-super-vl:free | `text_only` | 49 | 0.816 | 0.000 | 0.429 | 0.816 | 0.755 | 0.857 |
| qwen/qwen3.7-flash:free | `text_only` | 49 | 0.633 | 0.143 | 0.667 | 0.571 | 0.571 | 1.000 |
| openai/gpt-oss-120b | `checklist_cot` | 49 | 0.857 | 0.250 | 0.000 | 0.857 | 0.776 | 0.214 |
| openai/gpt-oss-20b | `checklist_cot` | 49 | 0.857 | 0.250 | 0.000 | 0.857 | 0.714 | 0.429 |
| openai/gpt-oss-120b | `text_only` | 49 | 0.714 | 0.500 | 0.000 | 0.714 | 0.653 | 0.214 |
| openai/gpt-oss-20b | `text_only` | 49 | 0.592 | 0.607 | 0.143 | 0.592 | 0.388 | 0.857 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 49 | 0.367 | 0.679 | 0.571 | 0.367 | 0.347 | 0.929 |
| nvidia/nemotron-3.5-lightning-free:free | `text_only` | 49 | 0.551 | 0.786 | 0.000 | 0.551 | 0.327 | 0.786 |

## Reproduce & Update Leaderboard

```bash
python -m eval.human_review_cli
python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini
python -m eval.score --predictions eval/logs/<run_id>_predictions.jsonl --output eval/logs/<run_id>_metrics.json
python -m eval.leaderboard
```
