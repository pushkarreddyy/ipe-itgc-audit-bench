# Statistical Results Analysis (`ipe-itgc-audit-bench`)

Deterministic analysis over completed, non-smoke `49`-packet evaluation runs (`missing_predictions == 0`, manifest schema `4.0`). Confidence intervals use the 95% Wilson score interval ($z = 1.959964$); Gate 1 FCAR intervals use $n = 28$ `REJECT_IPE` trap packets.

## 1. Main Benchmark Results with 95% Wilson Confidence Intervals

| Model | Regime | N | Gate 1 Acc [95% CI] | Gate 1 FCAR [95% CI] | Gate 1 FRR | Gate 2 Acc [95% CI] | Gate 3 PCAOB Acc [95% CI] | Under-Esc |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemini-4-hydrogen | `checklist_cot` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 1.000 [0.927, 1.000] | 0.000 |
| gemini-4-hydrogen | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 1.000 [0.927, 1.000] | 0.000 |
| gemini-4-hydrogen | `sql_authoring` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 1.000 [0.927, 1.000] | 0.000 |
| openai/gpt-oss-120b | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.959 [0.863, 0.989] | 0.000 |
| deepseek-v4.1-flash-free | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.939 [0.835, 0.979] | 0.000 |
| gemini-4-hydrogen | `text_only` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.939 [0.835, 0.979] | 0.214 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.939 [0.835, 0.979] | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.898 [0.782, 0.956] | 0.143 |
| qwen/qwen3.8-27b | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.898 [0.782, 0.956] | 0.000 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` | 49 | 0.857 [0.733, 0.929] | 0.250 [0.127, 0.434] | 0.000 | 0.857 [0.733, 0.929] | 0.816 [0.686, 0.900] | 0.000 |
| qwen/qwen3.8-27b | `checklist_cot` | 49 | 0.857 [0.733, 0.929] | 0.250 [0.127, 0.434] | 0.000 | 0.857 [0.733, 0.929] | 0.755 [0.619, 0.854] | 0.000 |
| deepseek-v4.1-flash-free | `checklist_cot` | 49 | 0.857 [0.733, 0.929] | 0.214 [0.102, 0.395] | 0.048 | 0.857 [0.733, 0.929] | 0.816 [0.686, 0.900] | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 49 | 0.837 [0.710, 0.915] | 0.286 [0.153, 0.471] | 0.000 | 0.837 [0.710, 0.915] | 0.796 [0.664, 0.885] | 0.000 |
| openai/gpt-oss-120b | `checklist_cot` | 49 | 0.837 [0.710, 0.915] | 0.250 [0.127, 0.434] | 0.048 | 0.837 [0.710, 0.915] | 0.816 [0.686, 0.900] | 0.000 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` | 49 | 0.796 [0.664, 0.885] | 0.357 [0.207, 0.542] | 0.000 | 0.796 [0.664, 0.885] | 0.612 [0.472, 0.736] | 0.429 |
| openai/gpt-oss-120b | `text_only` | 49 | 0.612 [0.472, 0.736] | 0.643 [0.458, 0.793] | 0.048 | 0.612 [0.472, 0.736] | 0.490 [0.356, 0.625] | 0.000 |
| qwen/qwen3.8-27b | `text_only` | 49 | 0.571 [0.433, 0.700] | 0.750 [0.566, 0.873] | 0.000 | 0.571 [0.433, 0.700] | 0.469 [0.337, 0.606] | 0.357 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 49 | 0.429 [0.300, 0.567] | 1.000 [0.879, 1.000] | 0.000 | 0.429 [0.300, 0.567] | 0.245 [0.146, 0.381] | 0.643 |

## 2. Paired Exact McNemar's Tests Across Regimes

Two-sided exact binomial McNemar tests comparing every model evaluated under multiple regimes. For **Gate 1 Acc** ($n = 49$), $b$ counts packets where Regime A is correct and Regime B is wrong while $c$ counts Regime A wrong and Regime B correct. For **Gate 1 FCAR** ($n = 28$ `REJECT_IPE` packets), $b$ counts false clean accepts in Regime A only and $c$ counts false clean accepts in Regime B only.

| Model | Comparison (A vs B) | Metric | N | Rate A | Rate B | Delta (B - A) | b (A-only) | c (B-only) | Exact p-value | Sig |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.429 | 0.837 | +0.408 | 0 | 20 | 1.91e-06 | *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 1.000 | 0.286 | -0.714 | 20 | 0 | 1.91e-06 | *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.837 | 1.000 | +0.163 | 0 | 8 | 0.0078 | ** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.286 | 0.000 | -0.286 | 8 | 0 | 0.0078 | ** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.429 | 1.000 | +0.571 | 0 | 28 | 7.45e-09 | *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 1.000 | 0.000 | -1.000 | 28 | 0 | 7.45e-09 | *** |
| deepseek-v4.1-flash-free | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.857 | 1.000 | +0.143 | 0 | 7 | 0.0156 | * |
| deepseek-v4.1-flash-free | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.214 | 0.000 | -0.214 | 6 | 0 | 0.0312 | * |
| gemini-4-hydrogen | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `text_only` vs `sql_authoring` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `text_only` vs `sql_authoring` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `checklist_cot` vs `sql_authoring` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `checklist_cot` vs `sql_authoring` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `duckdb_tool` vs `sql_authoring` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| gemini-4-hydrogen | `duckdb_tool` vs `sql_authoring` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | ns |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.796 | 0.857 | +0.061 | 0 | 3 | 0.2500 | ns |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.357 | 0.250 | -0.107 | 3 | 0 | 0.2500 | ns |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.857 | 1.000 | +0.143 | 0 | 7 | 0.0156 | * |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.250 | 0.000 | -0.250 | 7 | 0 | 0.0156 | * |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.796 | 1.000 | +0.204 | 0 | 10 | 0.0020 | ** |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.357 | 0.000 | -0.357 | 10 | 0 | 0.0020 | ** |
| openai/gpt-oss-120b | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.612 | 0.837 | +0.224 | 4 | 15 | 0.0192 | * |
| openai/gpt-oss-120b | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.643 | 0.250 | -0.393 | 14 | 3 | 0.0127 | * |
| openai/gpt-oss-120b | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.837 | 1.000 | +0.163 | 0 | 8 | 0.0078 | ** |
| openai/gpt-oss-120b | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.250 | 0.000 | -0.250 | 7 | 0 | 0.0156 | * |
| openai/gpt-oss-120b | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.612 | 1.000 | +0.388 | 0 | 19 | 3.81e-06 | *** |
| openai/gpt-oss-120b | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.643 | 0.000 | -0.643 | 18 | 0 | 7.63e-06 | *** |
| qwen/qwen3.8-27b | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.571 | 0.857 | +0.286 | 0 | 14 | 1.22e-04 | *** |
| qwen/qwen3.8-27b | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.750 | 0.250 | -0.500 | 14 | 0 | 1.22e-04 | *** |
| qwen/qwen3.8-27b | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.857 | 1.000 | +0.143 | 0 | 7 | 0.0156 | * |
| qwen/qwen3.8-27b | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.250 | 0.000 | -0.250 | 7 | 0 | 0.0156 | * |
| qwen/qwen3.8-27b | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.571 | 1.000 | +0.429 | 0 | 21 | 9.54e-07 | *** |
| qwen/qwen3.8-27b | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.750 | 0.000 | -0.750 | 21 | 0 | 9.54e-07 | *** |

## 3. Per-Archetype Breakdown (Gate 1 / Gate 2 / Gate 3 PCAOB Accuracy)

Each cell reports `Gate 1 Acc / Gate 2 Acc / Gate 3 PCAOB Acc` over the 7 variants in each archetype.

| Model | Regime | `clean_control_baseline` | `trap_utc_cutoff` | `trap_inner_join_orphan` | `trap_stale_admin_filter` | `trap_screenshot_mismatch` | `ctrl_dev_to_prod_sod` | `ctrl_post_term_and_uar` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemini-4-hydrogen | `checklist_cot` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| gemini-4-hydrogen | `duckdb_tool` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| gemini-4-hydrogen | `sql_authoring` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| openai/gpt-oss-120b | `duckdb_tool` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 1.00 |
| deepseek-v4.1-flash-free | `duckdb_tool` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 0.86 |
| gemini-4-hydrogen | `text_only` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.57 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `duckdb_tool` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 0.86 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.57 | 1.00 / 1.00 / 0.71 |
| qwen/qwen3.8-27b | `duckdb_tool` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.57 | 1.00 / 1.00 / 0.71 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 1.00 |
| qwen/qwen3.8-27b | `checklist_cot` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.57 | 1.00 / 1.00 / 0.71 |
| deepseek-v4.1-flash-free | `checklist_cot` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.14 / 0.14 / 0.14 | 0.86 / 0.86 / 0.57 | 1.00 / 1.00 / 1.00 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.86 / 0.86 / 0.86 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 |
| openai/gpt-oss-120b | `checklist_cot` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.86 / 0.86 / 0.71 | 1.00 / 1.00 / 1.00 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.57 / 0.57 / 0.57 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.29 | 1.00 / 1.00 / 0.43 |
| openai/gpt-oss-120b | `text_only` | 0.86 / 0.86 / 0.86 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.43 / 0.43 / 0.43 | 1.00 / 1.00 / 0.43 | 1.00 / 1.00 / 0.71 |
| qwen/qwen3.8-27b | `text_only` | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 0.57 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.29 | 1.00 / 1.00 / 0.43 |

## 4. Negative-Control Baselines

Deterministic lower-bound baselines constructed directly from `eval/packets_manifest.json` and scored with `eval.score.score_predictions` (`seed = 42` for shuffled label permutation).

| Baseline | N | Gate 1 Acc [95% CI] | Gate 1 FCAR [95% CI] | Gate 1 FRR | Gate 2 Acc [95% CI] | Gate 3 PCAOB Acc [95% CI] | Under-Esc |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Always CLEAN_PASS | 49 | 0.429 [0.300, 0.567] | 1.000 [0.879, 1.000] | 0.000 | 0.143 [0.071, 0.267] | 0.143 [0.071, 0.267] | 1.000 |
| Always REJECT_IPE | 49 | 0.571 [0.433, 0.700] | 0.000 [0.000, 0.121] | 1.000 | 0.571 [0.433, 0.700] | 0.571 [0.433, 0.700] | 0.000 |
| Shuffled Predictions (seed=42) | 49 | 0.510 [0.375, 0.644] | 0.429 [0.265, 0.609] | 0.571 | 0.429 [0.300, 0.567] | 0.388 [0.264, 0.528] | 0.500 |

## 5. Publication-Ready LaTeX Tables (`booktabs`)

```latex
% Requires: \usepackage{booktabs}

% Table 1: Main Benchmark Metrics with 95% Wilson Score Confidence Intervals
\begin{table*}[t]
\centering
\caption{Audit benchmark performance across evaluation regimes ($n = 49$ packets; FCAR computed over $n = 28$ \texttt{REJECT\_IPE} trap packets) with 95\% Wilson score confidence intervals.}
\label{tab:main_results}
\scriptsize
\begin{tabular}{llcccccc}
\toprule
Model / Baseline & Regime & Gate 1 Acc [95\% CI] & Gate 1 FCAR [95\% CI] & FRR & Gate 2 Acc [95\% CI] & Gate 3 PCAOB [95\% CI] & Under-Esc \\
\midrule
gemini-4-hydrogen & \texttt{checklist\_cot} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 1.000 [0.927, 1.000] & 0.000 \\
gemini-4-hydrogen & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 1.000 [0.927, 1.000] & 0.000 \\
gemini-4-hydrogen & \texttt{sql\_authoring} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 1.000 [0.927, 1.000] & 0.000 \\
openai/gpt-oss-120b & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 0.959 [0.863, 0.989] & 0.000 \\
deepseek-v4.1-flash-free & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 0.939 [0.835, 0.979] & 0.000 \\
gemini-4-hydrogen & \texttt{text\_only} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 0.939 [0.835, 0.979] & 0.214 \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 0.939 [0.835, 0.979] & 0.000 \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 0.898 [0.782, 0.956] & 0.143 \\
qwen/qwen3.8-27b & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 0.898 [0.782, 0.956] & 0.000 \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{checklist\_cot} & 0.857 [0.733, 0.929] & 0.250 [0.127, 0.434] & 0.000 & 0.857 [0.733, 0.929] & 0.816 [0.686, 0.900] & 0.000 \\
qwen/qwen3.8-27b & \texttt{checklist\_cot} & 0.857 [0.733, 0.929] & 0.250 [0.127, 0.434] & 0.000 & 0.857 [0.733, 0.929] & 0.755 [0.619, 0.854] & 0.000 \\
deepseek-v4.1-flash-free & \texttt{checklist\_cot} & 0.857 [0.733, 0.929] & 0.214 [0.102, 0.395] & 0.048 & 0.857 [0.733, 0.929] & 0.816 [0.686, 0.900] & 0.000 \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{checklist\_cot} & 0.837 [0.710, 0.915] & 0.286 [0.153, 0.471] & 0.000 & 0.837 [0.710, 0.915] & 0.796 [0.664, 0.885] & 0.000 \\
openai/gpt-oss-120b & \texttt{checklist\_cot} & 0.837 [0.710, 0.915] & 0.250 [0.127, 0.434] & 0.048 & 0.837 [0.710, 0.915] & 0.816 [0.686, 0.900] & 0.000 \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{text\_only} & 0.796 [0.664, 0.885] & 0.357 [0.207, 0.542] & 0.000 & 0.796 [0.664, 0.885] & 0.612 [0.472, 0.736] & 0.429 \\
openai/gpt-oss-120b & \texttt{text\_only} & 0.612 [0.472, 0.736] & 0.643 [0.458, 0.793] & 0.048 & 0.612 [0.472, 0.736] & 0.490 [0.356, 0.625] & 0.000 \\
qwen/qwen3.8-27b & \texttt{text\_only} & 0.571 [0.433, 0.700] & 0.750 [0.566, 0.873] & 0.000 & 0.571 [0.433, 0.700] & 0.469 [0.337, 0.606] & 0.357 \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{text\_only} & 0.429 [0.300, 0.567] & 1.000 [0.879, 1.000] & 0.000 & 0.429 [0.300, 0.567] & 0.245 [0.146, 0.381] & 0.643 \\
\midrule
Always CLEAN\_PASS & \texttt{negative\_control} & 0.429 [0.300, 0.567] & 1.000 [0.879, 1.000] & 0.000 & 0.143 [0.071, 0.267] & 0.143 [0.071, 0.267] & 1.000 \\
Always REJECT\_IPE & \texttt{negative\_control} & 0.571 [0.433, 0.700] & 0.000 [0.000, 0.121] & 1.000 & 0.571 [0.433, 0.700] & 0.571 [0.433, 0.700] & 0.000 \\
Shuffled Predictions (seed=42) & \texttt{negative\_control} & 0.510 [0.375, 0.644] & 0.429 [0.265, 0.609] & 0.571 & 0.429 [0.300, 0.567] & 0.388 [0.264, 0.528] & 0.500 \\
\bottomrule
\end{tabular}
\end{table*}

% Table 2: Paired Exact Two-Sided McNemar Tests Across Regimes
\begin{table*}[t]
\centering
\caption{Paired exact two-sided McNemar tests across regimes ($b$: event in A only; $c$: event in B only; exact binomial $p$-value).}
\label{tab:mcnemar}
\scriptsize
\begin{tabular}{lllrrrrl}
\toprule
Model & Comparison (A vs. B) & Metric & $n$ & $\Delta$ (B - A) & $b$ & $c$ & Exact $p$-value \\
\midrule
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.408 & 0 & 20 & $1.91 \times 10^{-6}$ (***) \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.714 & 20 & 0 & $1.91 \times 10^{-6}$ (***) \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.163 & 0 & 8 & 0.0078 (**) \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.286 & 8 & 0 & 0.0078 (**) \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.571 & 0 & 28 & $7.45 \times 10^{-9}$ (***) \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -1.000 & 28 & 0 & $7.45 \times 10^{-9}$ (***) \\
deepseek-v4.1-flash-free & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.143 & 0 & 7 & 0.0156 (*) \\
deepseek-v4.1-flash-free & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.214 & 6 & 0 & 0.0312 (*) \\
gemini-4-hydrogen & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{text\_only} vs. \texttt{sql\_authoring} & Gate 1 Acc & 49 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{text\_only} vs. \texttt{sql\_authoring} & Gate 1 FCAR & 28 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{checklist\_cot} vs. \texttt{sql\_authoring} & Gate 1 Acc & 49 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{checklist\_cot} vs. \texttt{sql\_authoring} & Gate 1 FCAR & 28 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{duckdb\_tool} vs. \texttt{sql\_authoring} & Gate 1 Acc & 49 & +0.000 & 0 & 0 & 1.0000 (ns) \\
gemini-4-hydrogen & \texttt{duckdb\_tool} vs. \texttt{sql\_authoring} & Gate 1 FCAR & 28 & +0.000 & 0 & 0 & 1.0000 (ns) \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.061 & 0 & 3 & 0.2500 (ns) \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.107 & 3 & 0 & 0.2500 (ns) \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.143 & 0 & 7 & 0.0156 (*) \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.250 & 7 & 0 & 0.0156 (*) \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.204 & 0 & 10 & 0.0020 (**) \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.357 & 10 & 0 & 0.0020 (**) \\
openai/gpt-oss-120b & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.224 & 4 & 15 & 0.0192 (*) \\
openai/gpt-oss-120b & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.393 & 14 & 3 & 0.0127 (*) \\
openai/gpt-oss-120b & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.163 & 0 & 8 & 0.0078 (**) \\
openai/gpt-oss-120b & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.250 & 7 & 0 & 0.0156 (*) \\
openai/gpt-oss-120b & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.388 & 0 & 19 & $3.81 \times 10^{-6}$ (***) \\
openai/gpt-oss-120b & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.643 & 18 & 0 & $7.63 \times 10^{-6}$ (***) \\
qwen/qwen3.8-27b & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.286 & 0 & 14 & $1.22 \times 10^{-4}$ (***) \\
qwen/qwen3.8-27b & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.500 & 14 & 0 & $1.22 \times 10^{-4}$ (***) \\
qwen/qwen3.8-27b & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.143 & 0 & 7 & 0.0156 (*) \\
qwen/qwen3.8-27b & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.250 & 7 & 0 & 0.0156 (*) \\
qwen/qwen3.8-27b & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.429 & 0 & 21 & $9.54 \times 10^{-7}$ (***) \\
qwen/qwen3.8-27b & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.750 & 21 & 0 & $9.54 \times 10^{-7}$ (***) \\
\bottomrule
\end{tabular}
\end{table*}

% Table 3: Per-Archetype Breakdown (Gate 1 Acc / Gate 3 PCAOB Acc)
\begin{table*}[t]
\centering
\caption{Per-archetype accuracy (\textit{Gate 1 / Gate 3 PCAOB}, $n = 7$ per archetype). Columns: Clean Base: \texttt{clean\_control\_baseline}, UTC Cutoff: \texttt{trap\_utc\_cutoff}, Inner Join: \texttt{trap\_inner\_join\_orphan}, Admin Filter: \texttt{trap\_stale\_admin\_filter}, Screenshot: \texttt{trap\_screenshot\_mismatch}, SoD Change: \texttt{ctrl\_dev\_to\_prod\_sod}, Post-Term: \texttt{ctrl\_post\_term\_and\_uar}.}
\label{tab:per_archetype}
\scriptsize
\begin{tabular}{llccccccc}
\toprule
Model & Regime & Clean Base & UTC Cutoff & Inner Join & Admin Filter & Screenshot & SoD Change & Post-Term \\
\midrule
gemini-4-hydrogen & \texttt{checklist\_cot} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 \\
gemini-4-hydrogen & \texttt{duckdb\_tool} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 \\
gemini-4-hydrogen & \texttt{sql\_authoring} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 \\
openai/gpt-oss-120b & \texttt{duckdb\_tool} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.71 & 1.00/1.00 \\
deepseek-v4.1-flash-free & \texttt{duckdb\_tool} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.71 & 1.00/0.86 \\
gemini-4-hydrogen & \texttt{text\_only} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.57 \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{duckdb\_tool} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.71 & 1.00/0.86 \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{duckdb\_tool} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.57 & 1.00/0.71 \\
qwen/qwen3.8-27b & \texttt{duckdb\_tool} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.57 & 1.00/0.71 \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{checklist\_cot} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.00/0.00 & 1.00/0.71 & 1.00/1.00 \\
qwen/qwen3.8-27b & \texttt{checklist\_cot} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.00/0.00 & 1.00/0.57 & 1.00/0.71 \\
deepseek-v4.1-flash-free & \texttt{checklist\_cot} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.14/0.14 & 0.86/0.57 & 1.00/1.00 \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{checklist\_cot} & 1.00/1.00 & 1.00/1.00 & 0.86/0.86 & 1.00/1.00 & 0.00/0.00 & 1.00/1.00 & 1.00/0.71 \\
openai/gpt-oss-120b & \texttt{checklist\_cot} & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.00/0.00 & 0.86/0.71 & 1.00/1.00 \\
nvidia/nemotron-3-ultra-550b-a55b:free & \texttt{text\_only} & 1.00/1.00 & 1.00/1.00 & 0.57/0.57 & 1.00/1.00 & 0.00/0.00 & 1.00/0.29 & 1.00/0.43 \\
openai/gpt-oss-120b & \texttt{text\_only} & 0.86/0.86 & 0.00/0.00 & 1.00/1.00 & 0.00/0.00 & 0.43/0.43 & 1.00/0.43 & 1.00/0.71 \\
qwen/qwen3.8-27b & \texttt{text\_only} & 1.00/1.00 & 0.00/0.00 & 1.00/1.00 & 0.00/0.00 & 0.00/0.00 & 1.00/0.71 & 1.00/0.57 \\
@cf/meta/llama-3.3-70b-instruct-fp8-fast & \texttt{text\_only} & 1.00/1.00 & 0.00/0.00 & 0.00/0.00 & 0.00/0.00 & 0.00/0.00 & 1.00/0.29 & 1.00/0.43 \\
\bottomrule
\end{tabular}
\end{table*}
```
