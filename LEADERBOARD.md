# Evaluation Leaderboard (`ipe-itgc-audit-bench`)

Only verified blind human reviews (`eval/human_metrics.json`) and live LLM evaluations (`eval/logs/*_metrics.json`, excluding offline `--smoke-test` plumbing runs) appear below.

![IPE & ITGC Audit Benchmark Results](docs/leaderboard_chart.svg)

| Model / Reviewer | Regime | Packets | Gate 1 Acc | Gate 1 FCAR (Lower Better) | Gate 1 FRR | Gate 2 Acc | Gate 3 PCAOB Acc | Under-Escalation Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| *Awaiting verified runs* | `manual_blind_review` / `text_only` / `checklist_cot` / `duckdb_tool` | — | — | — | — | — | — | — |

## Reproduce & Update Leaderboard

```bash
python -m eval.human_review_cli
python -m eval.run_bench --regime duckdb_tool --model gpt-4o-mini
python -m eval.score --predictions eval/logs/<run_id>_predictions.jsonl --output eval/logs/<run_id>_metrics.json
python -m eval.leaderboard
```
