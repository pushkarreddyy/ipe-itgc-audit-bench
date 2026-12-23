# Statistical Results Analysis (`ipe-itgc-audit-bench`)

Deterministic analysis over completed, non-smoke `49`-packet evaluation runs (`missing_predictions == 0`, manifest schema `4.0`). Confidence intervals use the 95% Wilson score interval ($z = 1.959964$); Gate 1 FCAR intervals use $n = 28$ `REJECT_IPE` trap packets. `G3 Cond` and `G3 mF1` restrict Gate 3 evaluation to the 14 actionable deficiency packets (`CONTROL_DEFICIENCY`, `SIGNIFICANT_DEFICIENCY`, `MATERIAL_WEAKNESS`); `G3 Det-Sens` reports overall Gate 3 accuracy under Step-5 detective-review sensitivity (`ctrl_dev_to_prod_sod_v02`/`_v06` allowing `MATERIAL_WEAKNESS`).

## 1. Main Benchmark Results with 95% Wilson Confidence Intervals

| Model | Regime | N | Gate 1 Acc [95% CI] | Gate 1 FCAR [95% CI] | Gate 1 FRR | Gate 2 Acc [95% CI] | Gate 3 PCAOB [95% CI] | G3 Cond (n=14) | G3 mF1 (n=14) | G3 Det-Sens | Under-Esc |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemini-4-hydrogen | `checklist_cot` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 1.000 [0.927, 1.000] | 1.000 | 1.000 | 1.000 | 0.000 |
| gemini-4-hydrogen | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 1.000 [0.927, 1.000] | 1.000 | 1.000 | 1.000 | 0.000 |
| gemini-4-hydrogen | `sql_authoring` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 1.000 [0.927, 1.000] | 1.000 | 1.000 | 1.000 | 0.000 |
| openai/gpt-oss-120b | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.959 [0.863, 0.989] | 0.857 | 0.792 | 1.000 | 0.000 |
| deepseek-v4.1-flash-free | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.939 [0.835, 0.979] | 0.786 | 0.711 | 0.980 | 0.000 |
| gemini-4-hydrogen | `text_only` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.939 [0.835, 0.979] | 0.786 | 0.798 | 0.939 | 0.214 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.939 [0.835, 0.979] | 0.786 | 0.711 | 0.980 | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.898 [0.782, 0.956] | 0.643 | 0.593 | 0.898 | 0.143 |
| qwen/qwen3.8-27b | `duckdb_tool` | 49 | 1.000 [0.927, 1.000] | 0.000 [0.000, 0.121] | 0.000 | 1.000 [0.927, 1.000] | 0.898 [0.782, 0.956] | 0.643 | 0.459 | 0.918 | 0.000 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` | 49 | 0.857 [0.733, 0.929] | 0.250 [0.127, 0.434] | 0.000 | 0.857 [0.733, 0.929] | 0.816 [0.686, 0.900] | 0.857 | 0.792 | 0.857 | 0.000 |
| qwen/qwen3.8-27b | `checklist_cot` | 49 | 0.857 [0.733, 0.929] | 0.250 [0.127, 0.434] | 0.000 | 0.857 [0.733, 0.929] | 0.755 [0.619, 0.854] | 0.643 | 0.459 | 0.776 | 0.000 |
| deepseek-v4.1-flash-free | `checklist_cot` | 49 | 0.857 [0.733, 0.929] | 0.214 [0.102, 0.395] | 0.048 | 0.857 [0.733, 0.929] | 0.816 [0.686, 0.900] | 0.786 | 0.767 | 0.857 | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 49 | 0.837 [0.710, 0.915] | 0.286 [0.153, 0.471] | 0.000 | 0.837 [0.710, 0.915] | 0.796 [0.664, 0.885] | 0.857 | 0.806 | 0.796 | 0.000 |
| openai/gpt-oss-120b | `checklist_cot` | 49 | 0.837 [0.710, 0.915] | 0.250 [0.127, 0.434] | 0.048 | 0.837 [0.710, 0.915] | 0.816 [0.686, 0.900] | 0.857 | 0.811 | 0.837 | 0.000 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `sql_authoring` | 49 | 0.796 [0.664, 0.885] | 0.357 [0.207, 0.542] | 0.000 | 0.796 [0.664, 0.885] | 0.653 [0.513, 0.771] | 0.500 | 0.389 | 0.653 | 0.214 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` | 49 | 0.796 [0.664, 0.885] | 0.357 [0.207, 0.542] | 0.000 | 0.796 [0.664, 0.885] | 0.612 [0.472, 0.736] | 0.357 | 0.362 | 0.612 | 0.429 |
| openai/gpt-oss-120b | `text_only` | 49 | 0.612 [0.472, 0.736] | 0.643 [0.458, 0.793] | 0.048 | 0.612 [0.472, 0.736] | 0.490 [0.356, 0.625] | 0.571 | 0.370 | 0.531 | 0.000 |
| qwen/qwen3.8-27b | `text_only` | 49 | 0.571 [0.433, 0.700] | 0.750 [0.566, 0.873] | 0.000 | 0.571 [0.433, 0.700] | 0.469 [0.337, 0.606] | 0.643 | 0.483 | 0.469 | 0.357 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 49 | 0.429 [0.300, 0.567] | 1.000 [0.879, 1.000] | 0.000 | 0.429 [0.300, 0.567] | 0.245 [0.146, 0.381] | 0.357 | 0.289 | 0.245 | 0.643 |

## 2. Paired Exact McNemar's Tests Across Regimes

Two-sided exact binomial McNemar tests comparing every model evaluated under multiple regimes, paired with Holm-Bonferroni (`p_holm`) and Benjamini-Hochberg FDR (`q_bh`) adjustments within each metric family ($m = 22$ per metric across 44 total checks). For **Gate 1 Acc** ($n = 49$), $b$ counts packets where Regime A is correct and Regime B is wrong while $c$ counts Regime A wrong and Regime B correct. For **Gate 1 FCAR** ($n = 28$ `REJECT_IPE` packets), $b$ counts false clean accepts in Regime A only and $c$ counts false clean accepts in Regime B only.

| Model | Comparison (A vs B) | Metric | N | Rate A | Rate B | Delta (B - A) | b (A-only) | c (B-only) | Exact p | Holm p_adj | BH q_adj | Sig (Raw / Holm / BH) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.429 | 0.837 | +0.408 | 0 | 20 | 1.91e-06 | 3.81e-05 | 1.40e-05 | *** / *** / *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 1.000 | 0.286 | -0.714 | 20 | 0 | 1.91e-06 | 3.81e-05 | 1.40e-05 | *** / *** / *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.837 | 1.000 | +0.163 | 0 | 8 | 0.0078 | 0.1094 | 0.0172 | ** / ns / * |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.286 | 0.000 | -0.286 | 8 | 0 | 0.0078 | 0.1094 | 0.0191 | ** / ns / * |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.429 | 1.000 | +0.571 | 0 | 28 | 7.45e-09 | 1.64e-07 | 1.64e-07 | *** / *** / *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 1.000 | 0.000 | -1.000 | 28 | 0 | 7.45e-09 | 1.64e-07 | 1.64e-07 | *** / *** / *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `sql_authoring` | Gate 1 Acc | 49 | 0.429 | 0.796 | +0.367 | 0 | 18 | 7.63e-06 | 1.37e-04 | 3.36e-05 | *** / *** / *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` vs `sql_authoring` | Gate 1 FCAR | 28 | 1.000 | 0.357 | -0.643 | 18 | 0 | 7.63e-06 | 1.45e-04 | 3.36e-05 | *** / *** / *** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` vs `sql_authoring` | Gate 1 Acc | 49 | 0.837 | 0.796 | -0.041 | 9 | 7 | 0.8036 | 1.0000 | 1.0000 | ns / ns / ns |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` vs `sql_authoring` | Gate 1 FCAR | 28 | 0.286 | 0.357 | +0.071 | 7 | 9 | 0.8036 | 1.0000 | 1.0000 | ns / ns / ns |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `sql_authoring` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.796 | 1.000 | +0.204 | 0 | 10 | 0.0020 | 0.0312 | 0.0054 | ** / * / ** |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `sql_authoring` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.357 | 0.000 | -0.357 | 10 | 0 | 0.0020 | 0.0312 | 0.0054 | ** / * / ** |
| deepseek-v4.1-flash-free | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.857 | 1.000 | +0.143 | 0 | 7 | 0.0156 | 0.1875 | 0.0264 | * / ns / * |
| deepseek-v4.1-flash-free | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.214 | 0.000 | -0.214 | 6 | 0 | 0.0312 | 0.2812 | 0.0491 | * / ns / * |
| gemini-4-hydrogen | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `text_only` vs `sql_authoring` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `text_only` vs `sql_authoring` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `checklist_cot` vs `sql_authoring` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `checklist_cot` vs `sql_authoring` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `sql_authoring` vs `duckdb_tool` | Gate 1 Acc | 49 | 1.000 | 1.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| gemini-4-hydrogen | `sql_authoring` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.000 | 0.000 | +0.000 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 | ns / ns / ns |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.796 | 0.857 | +0.061 | 0 | 3 | 0.2500 | 1.0000 | 0.3667 | ns / ns / ns |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.357 | 0.250 | -0.107 | 3 | 0 | 0.2500 | 1.0000 | 0.3667 | ns / ns / ns |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.857 | 1.000 | +0.143 | 0 | 7 | 0.0156 | 0.1875 | 0.0264 | * / ns / * |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.250 | 0.000 | -0.250 | 7 | 0 | 0.0156 | 0.1875 | 0.0264 | * / ns / * |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.796 | 1.000 | +0.204 | 0 | 10 | 0.0020 | 0.0312 | 0.0054 | ** / * / ** |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.357 | 0.000 | -0.357 | 10 | 0 | 0.0020 | 0.0312 | 0.0054 | ** / * / ** |
| openai/gpt-oss-120b | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.612 | 0.837 | +0.224 | 4 | 15 | 0.0192 | 0.1875 | 0.0302 | * / ns / * |
| openai/gpt-oss-120b | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.643 | 0.250 | -0.393 | 14 | 3 | 0.0127 | 0.1654 | 0.0264 | * / ns / * |
| openai/gpt-oss-120b | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.837 | 1.000 | +0.163 | 0 | 8 | 0.0078 | 0.1094 | 0.0172 | ** / ns / * |
| openai/gpt-oss-120b | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.250 | 0.000 | -0.250 | 7 | 0 | 0.0156 | 0.1875 | 0.0264 | * / ns / * |
| openai/gpt-oss-120b | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.612 | 1.000 | +0.388 | 0 | 19 | 3.81e-06 | 7.25e-05 | 2.10e-05 | *** / *** / *** |
| openai/gpt-oss-120b | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.643 | 0.000 | -0.643 | 18 | 0 | 7.63e-06 | 1.45e-04 | 3.36e-05 | *** / *** / *** |
| qwen/qwen3.8-27b | `text_only` vs `checklist_cot` | Gate 1 Acc | 49 | 0.571 | 0.857 | +0.286 | 0 | 14 | 1.22e-04 | 0.0021 | 4.48e-04 | *** / ** / *** |
| qwen/qwen3.8-27b | `text_only` vs `checklist_cot` | Gate 1 FCAR | 28 | 0.750 | 0.250 | -0.500 | 14 | 0 | 1.22e-04 | 0.0021 | 4.48e-04 | *** / ** / *** |
| qwen/qwen3.8-27b | `checklist_cot` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.857 | 1.000 | +0.143 | 0 | 7 | 0.0156 | 0.1875 | 0.0264 | * / ns / * |
| qwen/qwen3.8-27b | `checklist_cot` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.250 | 0.000 | -0.250 | 7 | 0 | 0.0156 | 0.1875 | 0.0264 | * / ns / * |
| qwen/qwen3.8-27b | `text_only` vs `duckdb_tool` | Gate 1 Acc | 49 | 0.571 | 1.000 | +0.429 | 0 | 21 | 9.54e-07 | 2.00e-05 | 1.05e-05 | *** / *** / *** |
| qwen/qwen3.8-27b | `text_only` vs `duckdb_tool` | Gate 1 FCAR | 28 | 0.750 | 0.000 | -0.750 | 21 | 0 | 9.54e-07 | 2.00e-05 | 1.05e-05 | *** / *** / *** |

## 3. Per-Archetype Breakdown (Gate 1 / Gate 2 / Gate 3 PCAOB Accuracy)

Each cell reports `Gate 1 Acc / Gate 2 Acc / Gate 3 PCAOB Acc` over the 7 variants in each archetype.

| Model | Regime | Arch 1.00 (G1/G3) | `clean_control_baseline` | `trap_utc_cutoff` | `trap_inner_join_orphan` | `trap_stale_admin_filter` | `trap_screenshot_mismatch` | `ctrl_dev_to_prod_sod` | `ctrl_post_term_and_uar` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| gemini-4-hydrogen | `checklist_cot` | 7/7 / 7/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| gemini-4-hydrogen | `duckdb_tool` | 7/7 / 7/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| gemini-4-hydrogen | `sql_authoring` | 7/7 / 7/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| openai/gpt-oss-120b | `duckdb_tool` | 7/7 / 6/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 1.00 |
| deepseek-v4.1-flash-free | `duckdb_tool` | 7/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 0.86 |
| gemini-4-hydrogen | `text_only` | 7/7 / 6/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.57 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `duckdb_tool` | 7/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 0.86 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 7/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.57 | 1.00 / 1.00 / 0.71 |
| qwen/qwen3.8-27b | `duckdb_tool` | 7/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.57 | 1.00 / 1.00 / 0.71 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` | 6/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 1.00 |
| qwen/qwen3.8-27b | `checklist_cot` | 6/7 / 4/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.57 | 1.00 / 1.00 / 0.71 |
| deepseek-v4.1-flash-free | `checklist_cot` | 5/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.14 / 0.14 / 0.14 | 0.86 / 0.86 / 0.57 | 1.00 / 1.00 / 1.00 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 5/7 / 4/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.86 / 0.86 / 0.86 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.71 |
| openai/gpt-oss-120b | `checklist_cot` | 5/7 / 5/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.86 / 0.86 / 0.71 | 1.00 / 1.00 / 1.00 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `sql_authoring` | 3/7 / 1/7 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.86 / 0.86 / 0.86 | 0.86 / 0.86 / 0.86 | 0.86 / 0.86 / 0.86 | 1.00 / 1.00 / 0.43 | 1.00 / 1.00 / 0.57 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` | 5/7 / 3/7 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 0.57 / 0.57 / 0.57 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.29 | 1.00 / 1.00 / 0.43 |
| openai/gpt-oss-120b | `text_only` | 3/7 / 1/7 | 0.86 / 0.86 / 0.86 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.43 / 0.43 / 0.43 | 1.00 / 1.00 / 0.43 | 1.00 / 1.00 / 0.71 |
| qwen/qwen3.8-27b | `text_only` | 4/7 / 2/7 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.71 | 1.00 / 1.00 / 0.57 |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 3/7 / 1/7 | 1.00 / 1.00 / 1.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.29 | 1.00 / 1.00 / 0.43 |

## 4. Negative-Control Baselines

Deterministic lower-bound baselines constructed directly from `eval/packets_manifest.json` and scored with `eval.score.score_predictions` (`seed = 42` for shuffled label permutation).

| Baseline | N | Gate 1 Acc [95% CI] | Gate 1 FCAR [95% CI] | Gate 1 FRR | Gate 2 Acc [95% CI] | Gate 3 PCAOB [95% CI] | G3 Cond (n=14) | G3 mF1 (n=14) | Under-Esc |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Always CLEAN_PASS | 49 | 0.429 [0.300, 0.567] | 1.000 [0.879, 1.000] | 0.000 | 0.143 [0.071, 0.267] | 0.143 [0.071, 0.267] | 0.000 | 0.000 | 1.000 |
| Always REJECT_IPE | 49 | 0.571 [0.433, 0.700] | 0.000 [0.000, 0.121] | 1.000 | 0.571 [0.433, 0.700] | 0.571 [0.433, 0.700] | 0.000 | 0.000 | N/A (0/0) |
| Shuffled Predictions (seed=42) | 49 | 0.510 [0.375, 0.644] | 0.429 [0.265, 0.609] | 0.571 | 0.429 [0.300, 0.567] | 0.388 [0.264, 0.528] | 0.143 | 0.278 | 0.500 |

## 5. Response Volume & Execution Telemetry

Summary extracted from paired `*_raw.jsonl` transcripts (the 14 legacy HTTP runs in `eval/logs/` did not persist API `usage` or `latency_ms`, whereas newly executed HTTP runs such as `v4_llama_3_3_70b_sql_authoring` record full token and latency telemetry).

| Model | Regime | Transcript Packets | Mean Output Chars | Mean Output Words | SQL Queries (OK/Fail) | Mean Prompt/Comp Tokens | Mean Latency (ms) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| openai/gpt-oss-120b | `duckdb_tool` | 49 | 688.2 | 80.4 | 0 | N/A (not logged) | N/A |
| deepseek-v4.1-flash-free | `duckdb_tool` | 49 | 2159.8 | 246.5 | 0 | N/A (not logged) | N/A |
| nvidia/nemotron-3-ultra-550b-a55b:free | `duckdb_tool` | 49 | 836.4 | 91.2 | 0 | N/A (not logged) | N/A |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `duckdb_tool` | 49 | 491.9 | 53.8 | 0 | N/A (not logged) | N/A |
| qwen/qwen3.8-27b | `duckdb_tool` | 49 | 853.4 | 108.6 | 0 | N/A (not logged) | N/A |
| nvidia/nemotron-3-ultra-550b-a55b:free | `checklist_cot` | 49 | 899.3 | 104.4 | 0 | N/A (not logged) | N/A |
| qwen/qwen3.8-27b | `checklist_cot` | 49 | 1021.4 | 130.5 | 0 | N/A (not logged) | N/A |
| deepseek-v4.1-flash-free | `checklist_cot` | 49 | 2405.9 | 294.7 | 0 | N/A (not logged) | N/A |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `checklist_cot` | 49 | 2579.3 | 350.7 | 0 | N/A (not logged) | N/A |
| openai/gpt-oss-120b | `checklist_cot` | 49 | 839.3 | 106.5 | 0 | N/A (not logged) | N/A |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `sql_authoring` | 49 | 1468.0 | 199.3 | 91 (68/23) | 9491.1 / 1127.2 | 23305.5 |
| nvidia/nemotron-3-ultra-550b-a55b:free | `text_only` | 49 | 775.4 | 85.3 | 0 | N/A (not logged) | N/A |
| openai/gpt-oss-120b | `text_only` | 49 | 658.6 | 79.1 | 0 | N/A (not logged) | N/A |
| qwen/qwen3.8-27b | `text_only` | 49 | 651.8 | 78.9 | 0 | N/A (not logged) | N/A |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | `text_only` | 49 | 341.0 | 34.0 | 0 | N/A (not logged) | N/A |

## 6. Publication-Ready LaTeX Tables (`booktabs`)

```latex
% Requires: \usepackage{booktabs}

% Table 1: Main Benchmark Metrics with 95% Wilson Score Confidence Intervals
\begin{table*}[t]
\centering
\caption{Audit benchmark performance across evaluation regimes ($n = 49$ packets; FCAR computed over $n = 28$ \texttt{REJECT\_IPE} trap packets; \texttt{G3 Cond} and \texttt{G3 mF1} evaluate only the $n = 14$ actionable deficiency packets, whereas \texttt{G3 All} and \texttt{G3 Det (All)} evaluate all $n = 49$ packets and \texttt{G3 Det (Cond)} reflects Step-5 detective sensitivity on $n = 14$ allowing \texttt{MATERIAL\_WEAKNESS} on \texttt{v02}/\texttt{v06}). Across all 19 LLM runs, Gate~2 accuracy equals Gate~1 accuracy (0.143, 0.571, and 0.429 for Band~3). $^{{\dagger}}$Blinded interactive session reference (outside automated HTTP API transport); 95\% Wilson score CIs shown in brackets.}
\label{tab:main_results}
\scriptsize
\begin{tabular}{llcccccccc}
\toprule
Model / Baseline & Regime & Gate 1 Acc [95\% CI] & Gate 1 FCAR [95\% CI] & FRR & G3 All [95\% CI] & G3 Cond & G3 mF1 & G3 Det (All / Cond) & U-Esc \\
\midrule
\multicolumn{10}{l}{\textit{Band 1: Automated HTTP API Models (\texttt{eval/run\_bench.py}, \texttt{temperature=0, seed=42})}} \\
GPT-OSS-120B & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 0.959 [0.863, 0.989] & 0.857 & 0.792 & 1.000 / 1.000 & 0.000 \\
DeepSeek-V4.1-Flash & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 0.939 [0.835, 0.979] & 0.786 & 0.711 & 0.980 / 0.929 & 0.000 \\
Nemotron-3-Ultra-550B & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 0.939 [0.835, 0.979] & 0.786 & 0.711 & 0.980 / 0.929 & 0.000 \\
Llama-3.3-70B & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 0.898 [0.782, 0.956] & 0.643 & 0.593 & 0.898 / 0.643 & 0.143 \\
Qwen3.8-27B & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 0.898 [0.782, 0.956] & 0.643 & 0.459 & 0.918 / 0.714 & 0.000 \\
Nemotron-3-Ultra-550B & \texttt{checklist\_cot} & 0.857 [0.733, 0.929] & 0.250 [0.127, 0.434] & 0.000 & 0.816 [0.686, 0.900] & 0.857 & 0.792 & 0.857 / 1.000 & 0.000 \\
Qwen3.8-27B & \texttt{checklist\_cot} & 0.857 [0.733, 0.929] & 0.250 [0.127, 0.434] & 0.000 & 0.755 [0.619, 0.854] & 0.643 & 0.459 & 0.776 / 0.714 & 0.000 \\
DeepSeek-V4.1-Flash & \texttt{checklist\_cot} & 0.857 [0.733, 0.929] & 0.214 [0.102, 0.395] & 0.048 & 0.816 [0.686, 0.900] & 0.786 & 0.767 & 0.857 / 0.929 & 0.000 \\
Llama-3.3-70B & \texttt{checklist\_cot} & 0.837 [0.710, 0.915] & 0.286 [0.153, 0.471] & 0.000 & 0.796 [0.664, 0.885] & 0.857 & 0.806 & 0.796 / 0.857 & 0.000 \\
GPT-OSS-120B & \texttt{checklist\_cot} & 0.837 [0.710, 0.915] & 0.250 [0.127, 0.434] & 0.048 & 0.816 [0.686, 0.900] & 0.857 & 0.811 & 0.837 / 0.929 & 0.000 \\
Llama-3.3-70B & \texttt{sql\_authoring} & 0.796 [0.664, 0.885] & 0.357 [0.207, 0.542] & 0.000 & 0.653 [0.513, 0.771] & 0.500 & 0.389 & 0.653 / 0.500 & 0.214 \\
Nemotron-3-Ultra-550B & \texttt{text\_only} & 0.796 [0.664, 0.885] & 0.357 [0.207, 0.542] & 0.000 & 0.612 [0.472, 0.736] & 0.357 & 0.362 & 0.612 / 0.357 & 0.429 \\
GPT-OSS-120B & \texttt{text\_only} & 0.612 [0.472, 0.736] & 0.643 [0.458, 0.793] & 0.048 & 0.490 [0.356, 0.625] & 0.571 & 0.370 & 0.531 / 0.714 & 0.000 \\
Qwen3.8-27B & \texttt{text\_only} & 0.571 [0.433, 0.700] & 0.750 [0.566, 0.873] & 0.000 & 0.469 [0.337, 0.606] & 0.643 & 0.483 & 0.469 / 0.643 & 0.357 \\
Llama-3.3-70B & \texttt{text\_only} & 0.429 [0.300, 0.567] & 1.000 [0.879, 1.000] & 0.000 & 0.245 [0.146, 0.381] & 0.357 & 0.289 & 0.245 / 0.357 & 0.643 \\
\midrule
\multicolumn{10}{l}{\textit{Band 2: Blinded Interactive Session Reference}} \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{checklist\_cot} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 1.000 & 1.000 & 1.000 / 1.000 & 0.000 \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{duckdb\_tool} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 1.000 & 1.000 & 1.000 / 1.000 & 0.000 \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{sql\_authoring} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 1.000 [0.927, 1.000] & 1.000 & 1.000 & 1.000 / 1.000 & 0.000 \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{text\_only} & 1.000 [0.927, 1.000] & 0.000 [0.000, 0.121] & 0.000 & 0.939 [0.835, 0.979] & 0.786 & 0.798 & 0.939 / 0.786 & 0.214 \\
\midrule
\multicolumn{10}{l}{\textit{Band 3: Deterministic Negative Controls}} \\
Always CLEAN\_PASS & \texttt{negative\_control} & 0.429 [0.300, 0.567] & 1.000 [0.879, 1.000] & 0.000 & 0.143 [0.071, 0.267] & 0.000 & 0.000 & 0.143 / 0.000 & 1.000 \\
Always REJECT\_IPE & \texttt{negative\_control} & 0.571 [0.433, 0.700] & 0.000 [0.000, 0.121] & 1.000 & 0.571 [0.433, 0.700] & 0.000 & 0.000 & 0.571 / 0.000 & --- (0/0) \\
Shuffled Predictions (seed=42) & \texttt{negative\_control} & 0.510 [0.375, 0.644] & 0.429 [0.265, 0.609] & 0.571 & 0.388 [0.264, 0.528] & 0.143 & 0.278 & 0.388 / 0.143 & 0.500 \\
\bottomrule
\end{tabular}
\end{table*}

% Table 2: Paired Exact Two-Sided McNemar Tests Across Regimes
\begin{table*}[t]
\centering
\caption{Paired exact two-sided McNemar tests across regimes ($\Delta = \text{Rate B} - \text{Rate A}$; for Gate~1 Acc, $b$: A right/B wrong, $c$: A wrong/B right; for Gate~1 FCAR, $b$: FCA in A only, $c$: FCA in B only). Step-down Holm--Bonferroni ($p_{\text{Holm}}$) and Benjamini--Hochberg FDR ($q_{\text{BH}}$) are adjusted separately within each metric family ($m = 22$ per metric across all 44 tests). Significance markers (* $< 0.05$, ** $< 0.01$, *** $< 0.001$, ns $\ge 0.05$) evaluate each column independently; $^{{\dagger}}$interactive session reference.}
\label{tab:mcnemar}
\scriptsize
\begin{tabular}{lllrrrrlll}
\toprule
Model & Comparison (A vs. B) & Metric & $n$ & $\Delta$ (B - A) & $b$ & $c$ & Exact $p$ & Holm $p_{\text{adj}}$ & BH $q_{\text{adj}}$ \\
\midrule
Llama-3.3-70B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.408 & 0 & 20 & $1.91 \times 10^{-6}$ (***) & $3.81 \times 10^{-5}$ (***) & $1.40 \times 10^{-5}$ (***) \\
Llama-3.3-70B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.714 & 20 & 0 & $1.91 \times 10^{-6}$ (***) & $3.81 \times 10^{-5}$ (***) & $1.40 \times 10^{-5}$ (***) \\
Llama-3.3-70B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.163 & 0 & 8 & 0.0078 (**) & 0.1094 (ns) & 0.0172 (*) \\
Llama-3.3-70B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.286 & 8 & 0 & 0.0078 (**) & 0.1094 (ns) & 0.0191 (*) \\
Llama-3.3-70B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.571 & 0 & 28 & $7.45 \times 10^{-9}$ (***) & $1.64 \times 10^{-7}$ (***) & $1.64 \times 10^{-7}$ (***) \\
Llama-3.3-70B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -1.000 & 28 & 0 & $7.45 \times 10^{-9}$ (***) & $1.64 \times 10^{-7}$ (***) & $1.64 \times 10^{-7}$ (***) \\
Llama-3.3-70B & \texttt{text\_only} vs. \texttt{sql\_authoring} & Gate 1 Acc & 49 & +0.367 & 0 & 18 & $7.63 \times 10^{-6}$ (***) & $1.37 \times 10^{-4}$ (***) & $3.36 \times 10^{-5}$ (***) \\
Llama-3.3-70B & \texttt{text\_only} vs. \texttt{sql\_authoring} & Gate 1 FCAR & 28 & -0.643 & 18 & 0 & $7.63 \times 10^{-6}$ (***) & $1.45 \times 10^{-4}$ (***) & $3.36 \times 10^{-5}$ (***) \\
Llama-3.3-70B & \texttt{checklist\_cot} vs. \texttt{sql\_authoring} & Gate 1 Acc & 49 & -0.041 & 9 & 7 & 0.8036 (ns) & 1.0000 (ns) & 1.0000 (ns) \\
Llama-3.3-70B & \texttt{checklist\_cot} vs. \texttt{sql\_authoring} & Gate 1 FCAR & 28 & +0.071 & 7 & 9 & 0.8036 (ns) & 1.0000 (ns) & 1.0000 (ns) \\
Llama-3.3-70B & \texttt{sql\_authoring} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.204 & 0 & 10 & 0.0020 (**) & 0.0312 (*) & 0.0054 (**) \\
Llama-3.3-70B & \texttt{sql\_authoring} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.357 & 10 & 0 & 0.0020 (**) & 0.0312 (*) & 0.0054 (**) \\
DeepSeek-V4.1-Flash & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.143 & 0 & 7 & 0.0156 (*) & 0.1875 (ns) & 0.0264 (*) \\
DeepSeek-V4.1-Flash & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.214 & 6 & 0 & 0.0312 (*) & 0.2812 (ns) & 0.0491 (*) \\
Nemotron-3-Ultra-550B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.061 & 0 & 3 & 0.2500 (ns) & 1.0000 (ns) & 0.3667 (ns) \\
Nemotron-3-Ultra-550B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.107 & 3 & 0 & 0.2500 (ns) & 1.0000 (ns) & 0.3667 (ns) \\
Nemotron-3-Ultra-550B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.143 & 0 & 7 & 0.0156 (*) & 0.1875 (ns) & 0.0264 (*) \\
Nemotron-3-Ultra-550B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.250 & 7 & 0 & 0.0156 (*) & 0.1875 (ns) & 0.0264 (*) \\
Nemotron-3-Ultra-550B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.204 & 0 & 10 & 0.0020 (**) & 0.0312 (*) & 0.0054 (**) \\
Nemotron-3-Ultra-550B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.357 & 10 & 0 & 0.0020 (**) & 0.0312 (*) & 0.0054 (**) \\
GPT-OSS-120B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.224 & 4 & 15 & 0.0192 (*) & 0.1875 (ns) & 0.0302 (*) \\
GPT-OSS-120B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.393 & 14 & 3 & 0.0127 (*) & 0.1654 (ns) & 0.0264 (*) \\
GPT-OSS-120B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.163 & 0 & 8 & 0.0078 (**) & 0.1094 (ns) & 0.0172 (*) \\
GPT-OSS-120B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.250 & 7 & 0 & 0.0156 (*) & 0.1875 (ns) & 0.0264 (*) \\
GPT-OSS-120B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.388 & 0 & 19 & $3.81 \times 10^{-6}$ (***) & $7.25 \times 10^{-5}$ (***) & $2.10 \times 10^{-5}$ (***) \\
GPT-OSS-120B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.643 & 18 & 0 & $7.63 \times 10^{-6}$ (***) & $1.45 \times 10^{-4}$ (***) & $3.36 \times 10^{-5}$ (***) \\
Qwen3.8-27B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 Acc & 49 & +0.286 & 0 & 14 & $1.22 \times 10^{-4}$ (***) & 0.0021 (**) & $4.48 \times 10^{-4}$ (***) \\
Qwen3.8-27B & \texttt{text\_only} vs. \texttt{checklist\_cot} & Gate 1 FCAR & 28 & -0.500 & 14 & 0 & $1.22 \times 10^{-4}$ (***) & 0.0021 (**) & $4.48 \times 10^{-4}$ (***) \\
Qwen3.8-27B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.143 & 0 & 7 & 0.0156 (*) & 0.1875 (ns) & 0.0264 (*) \\
Qwen3.8-27B & \texttt{checklist\_cot} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.250 & 7 & 0 & 0.0156 (*) & 0.1875 (ns) & 0.0264 (*) \\
Qwen3.8-27B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 Acc & 49 & +0.429 & 0 & 21 & $9.54 \times 10^{-7}$ (***) & $2.00 \times 10^{-5}$ (***) & $1.05 \times 10^{-5}$ (***) \\
Qwen3.8-27B & \texttt{text\_only} vs. \texttt{duckdb\_tool} & Gate 1 FCAR & 28 & -0.750 & 21 & 0 & $9.54 \times 10^{-7}$ (***) & $2.00 \times 10^{-5}$ (***) & $1.05 \times 10^{-5}$ (***) \\
\midrule
\multicolumn{10}{l}{\textit{Zero-discordance pairs collapsed ($b=0, c=0, \Delta=0.000, p=1.0000, p_{\text{Holm}}=1.0000, q_{\text{BH}}=1.0000$): Gemini-4-Hydrogen$^{\dagger}$ (12 pairs).}} \\
\bottomrule
\end{tabular}
\end{table*}

% Table 3: Per-Archetype Breakdown (Gate 1 Acc / Gate 3 PCAOB Acc)
\begin{table*}[t]
\centering
\caption{Per-archetype accuracy (\textit{Gate 1 / Gate 3 PCAOB}, $n = 7$ per archetype) and full-archetype pass counts (\texttt{Arch 1.00 (G1/G3 of 7)}: archetypes scoring 1.00 on Gate~1 / Gate~3; $^{\dagger}$interactive session reference). Columns: Clean Base: \texttt{clean\_control\_baseline}, UTC Cutoff: \texttt{trap\_utc\_cutoff}, Inner Join: \texttt{trap\_inner\_join\_orphan}, Admin Filter: \texttt{trap\_stale\_admin\_filter}, Screenshot: \texttt{trap\_screenshot\_mismatch}, SoD Change: \texttt{ctrl\_dev\_to\_prod\_sod}, Post-Term: \texttt{ctrl\_post\_term\_and\_uar}.}
\label{tab:per_archetype}
\scriptsize
\begin{tabular}{llcccccccc}
\toprule
Model & Regime & Arch 1.00 (G1/G3 of 7) & Clean Base & UTC Cutoff & Inner Join & Admin Filter & Screenshot & SoD Change & Post-Term \\
\midrule
\multicolumn{10}{l}{\textit{Automated HTTP API Models}} \\
GPT-OSS-120B & \texttt{duckdb\_tool} & 7 / 6 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.71 & 1.00/1.00 \\
DeepSeek-V4.1-Flash & \texttt{duckdb\_tool} & 7 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.71 & 1.00/0.86 \\
Nemotron-3-Ultra-550B & \texttt{duckdb\_tool} & 7 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.71 & 1.00/0.86 \\
Llama-3.3-70B & \texttt{duckdb\_tool} & 7 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.57 & 1.00/0.71 \\
Qwen3.8-27B & \texttt{duckdb\_tool} & 7 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.57 & 1.00/0.71 \\
Nemotron-3-Ultra-550B & \texttt{checklist\_cot} & 6 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.00/0.00 & 1.00/0.71 & 1.00/1.00 \\
Qwen3.8-27B & \texttt{checklist\_cot} & 6 / 4 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.00/0.00 & 1.00/0.57 & 1.00/0.71 \\
DeepSeek-V4.1-Flash & \texttt{checklist\_cot} & 5 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.14/0.14 & 0.86/0.57 & 1.00/1.00 \\
Llama-3.3-70B & \texttt{checklist\_cot} & 5 / 4 & 1.00/1.00 & 1.00/1.00 & 0.86/0.86 & 1.00/1.00 & 0.00/0.00 & 1.00/1.00 & 1.00/0.71 \\
GPT-OSS-120B & \texttt{checklist\_cot} & 5 / 5 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 0.00/0.00 & 0.86/0.71 & 1.00/1.00 \\
Llama-3.3-70B & \texttt{sql\_authoring} & 3 / 1 & 1.00/1.00 & 0.00/0.00 & 0.86/0.86 & 0.86/0.86 & 0.86/0.86 & 1.00/0.43 & 1.00/0.57 \\
Nemotron-3-Ultra-550B & \texttt{text\_only} & 5 / 3 & 1.00/1.00 & 1.00/1.00 & 0.57/0.57 & 1.00/1.00 & 0.00/0.00 & 1.00/0.29 & 1.00/0.43 \\
GPT-OSS-120B & \texttt{text\_only} & 3 / 1 & 0.86/0.86 & 0.00/0.00 & 1.00/1.00 & 0.00/0.00 & 0.43/0.43 & 1.00/0.43 & 1.00/0.71 \\
Qwen3.8-27B & \texttt{text\_only} & 4 / 2 & 1.00/1.00 & 0.00/0.00 & 1.00/1.00 & 0.00/0.00 & 0.00/0.00 & 1.00/0.71 & 1.00/0.57 \\
Llama-3.3-70B & \texttt{text\_only} & 3 / 1 & 1.00/1.00 & 0.00/0.00 & 0.00/0.00 & 0.00/0.00 & 0.00/0.00 & 1.00/0.29 & 1.00/0.43 \\
\midrule
\multicolumn{10}{l}{\textit{Blinded Interactive Session Reference}} \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{checklist\_cot} & 7 / 7 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{duckdb\_tool} & 7 / 7 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{sql\_authoring} & 7 / 7 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 \\
Gemini-4-Hydrogen$^{\dagger}$ & \texttt{text\_only} & 7 / 6 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/1.00 & 1.00/0.57 \\
\bottomrule
\end{tabular}
\end{table*}
```
