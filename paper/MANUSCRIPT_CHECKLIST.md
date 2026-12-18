# Manuscript Verification Checklist (`ipe-itgc-audit-bench`)

Structured pre-submission checklist for [main.tex](main.tex) and [references.bib](references.bib).

## 1. Authoring, Metadata & Repository Hygiene
- [x] **Author & Date Parity**: `\author{Katkuri Pushkar Reddy\\ Independent Researcher\\ \url{https://github.com/pushkarreddyy/ipe-itgc-audit-bench}\\ DOI: \href{https://doi.org/10.5281/zenodo.25224527}{10.5281/zenodo.25224527}}` matches [CITATION.cff](../CITATION.cff) (`doi: "10.5281/zenodo.25224527"`, `preferred-citation` block) and [README.md](../README.md) (`## Citation`), without exposing a personal email. Page 1 `\date{}` is omitted per standard ICLR/NeurIPS/arXiv practice, while December 2026 evaluation context is documented in Section 4.2.
- [x] **Zero Leaked Local Paths & Secret Hygiene**: No local filesystem paths appear in `main.tex`, `references.bib`, or `MANUSCRIPT_CHECKLIST.md`; [.gitignore](../.gitignore) ignores `.env` and `.env.*` while preserving `.env.example`.
- [x] **Zero Emojis or Marketing Fluff**: No emojis and none of the disallowed terms enforced by [verify_repo.py](../scripts/verify_repo.py).
- [x] **Terminology Hygiene**: Every attestation reference is written as `AICPA SOC 2` (or `Security Operations Center` for incident response); zero bare `SOC` tokens.
- [x] **Line Endings & Encoding**: All `paper/` files (`main.tex`, `references.bib`, `main.bbl`, `MANUSCRIPT_CHECKLIST.md`) use `\n` (LF) line endings and standard ASCII plus LaTeX accents (`\'e`, `\`e`, `\"u`, `$\tau$`).

## 2. Required Manuscript Sections & Structural Order (Standard Benchmark Paper Layout)
- [x] **Title & Abstract**: Quantifies database scale (8 tables, 5,660 rows), 49 blinded packets (`7 x 7`), 3-gate separation, 4 evaluation regimes, headline FCAR reductions (`q_BH` / `p_holm` qualified across 18 completed runs), conditional Gate 3 ($n = 14$), deterministic upper bound framing, and released two-stage CLI.
- [x] **Section 1 (Introduction)**: Frames IPE completeness under SOX Section 404 and PCAOB AS 2201 / AS 1105, distinguishes silent SQL/CSV traps from control failures, and lists 4 concrete contributions.
- [x] **Section 2 (Related Work & Positioning)**: Contrasts against `Finch`, `AuditFraudBench`, `FinAuditing`, `Finance Agent`, `IFRS Compliance`, `AuditBench`, $\tau$-bench, `GAIA`, `SWE-bench Verified`, and `AgentDojo` (`tab:related_work`).
- [x] **Section 3 (Benchmark Design, Data Model & Layer 1 Artifacts)**:
  - [x] 3.1 Synthetic Relational Database (`db/seed.py`, `db/schema.sql`, DuckDB, `RNG_SEED=42`, `2026-Q4`, 5,660 rows across 8 tables).
  - [x] 3.2 Three-Gate Flow Diagram (`fig:pipeline`, native TikZ with non-colliding right-margin routing) and 7 base archetypes (`tab:archetypes`, clarifying `Missing` vs `Exc.`).
  - [x] 3.3 49-Packet Parameterized Suite (`schema_version="4.0"`, 7 ERP/IAM/cloud variants with `AICPA SOC 2` Type II CUECs and `LIMIT 25` `MANUAL_SCREENSHOT_CSV` slice).
  - [x] 3.4 Layer 1 Practitioner Artifacts and Verification CLI (workpapers, GAO Yellow Book CCCER memos, IIA 3LoD routing, `AICPA SOC 2` / ISO/IEC 27001 / NIST SP 800-53 crosswalk, NIST OSCAL 1.1.2 `assessment-results`, and `ipe-verify` CLI; file paths in Appendix A).
- [x] **Section 4 (Evaluation Harness, Security Controls & Statistical Protocol)**:
  - [x] 4.1 Operational Model and Harness Hardening Scope (frames SQL/transport validation cleanly as defensive harness engineering; empirical red-teaming deferred to `v5`).
  - [x] 4.2 Four Evaluation Regimes (`text_only`, `checklist_cot`, `sql_authoring`, `duckdb_tool` upper bound) and `Rule 1`--`Rule 3` separation.
  - [x] 4.3 Blinding and Reproducibility (0/196 leaks, sandbox details in Appendix A, 44 passing tests, byte-for-byte determinism).
  - [x] 4.4 Exact Metrics and Statistical Protocol (Gate 1 Acc, FCAR, FRR, Gate 2 Acc, Gate 3 PCAOB Acc, Conditional Gate 3 $n=14$ + Macro-F1, `G3 Det` sensitivity, `N/A (0/0)` Under-Esc display, Youden's $J$, 95% Wilson CIs, 38 exact McNemar tests with Holm-Bonferroni `p_holm` & Benjamini-Hochberg `q_bh`, and $7 \times 7$ within-archetype clustering disclosure).
- [x] **Section 5 (Experimental Results)**: 3-band partitioned `tab:main_results` and `tab:per_archetype`, 6-model `2 x 2` `fig:regime_fcar` (including Nemotron, explicit DeepSeek `N/A` slot, and Panel (d) Conditional Gate 3), collapsed 26-row + summary footer `tab:mcnemar` matching [RESULTS_ANALYSIS.md](../docs/RESULTS_ANALYSIS.md).
- [x] **Section 6 (Error Analysis, SQL Authoring & PCAOB Framing)**: `6.1` `MANUAL_SCREENSHOT_CSV` skepticism and PCAOB AS 2201 detective-control judgment (`v02`/`v06` rubric vs Step-5 sensitivity + directional audit risk), `6.2` autonomous `sql_authoring` trace (`39/49`, `73` queries: `49 ok`, `24` SQL errors) & response-volume range, and `6.3` cross-protocol provenance disclosures.
- [x] **Section 7, 8 & Appendices (Limitations, Ethics, Conclusion, Appendices A--C)**: Internal/Construct/External Validity (`MANUAL_SCREENSHOT_CSV` single-sided cue, `checkout-svc` fixture caveat, `0/20` human baseline pending, $7 \times 7$ clustering), Conclusion with GitHub + Zenodo DOI (`10.5281/zenodo.25224527`), Appendix A (Harness Engineering & Repo Map), Appendix B (`tab:model_registry` Endpoint IDs & Transcript Telemetry), and Appendix C (Worked Trace `CASE-7A1F80437D`).

## 3. Verified Citation Inventory (28 Keys: 100% Cited & Verified)
- [x] Benchmarks & Agents (11): `dong-etal-2026-finch`, `liu2026auditfraudbench`, `wang2026finauditing`, `bigeard2025financeagent`, `anand2026auditbench`, `akasukpe2026ifrs`, `yao2025taubench`, `mialon2024gaia`, `debenedetti2024agentdojo`, `jimenez2024swebench`, `chowdhury2024swebenchverified`.
- [x] Regulatory, GRC & Data Engine (10): `sox2002sec404`, `pcaob2016as2201`, `pcaob2010as1105`, `aicpa2017tsc`, `iso27001_2022`, `iia2020threelines`, `gao2024yellowbook`, `jtf2020nist80053r5`, `nist_oscal`, `raasveldt2019duckdb`.
- [x] Evaluated Model Cards & Technical Reports (7): `deepmind2026gemini4hydrogen`, `openai2025gptoss`, `deepseekai2026v41flash`, `nvidia2026nemotron3ultra`, `grattafiori2024llama3`, `qwen2026qwen38`, `yang2025qwen3`.
- [x] BibTeX Integrity: Zero uncited `.bib` entries, zero self-citations, 100% of `\cite{...}` keys resolve cleanly to `references.bib` and `main.bbl`.

## 4. Local `pdfLaTeX` + `BibTeX` Compilation & Visual Inspection
- [x] Compiled locally with `MiKTeX 25.12` (`pdflatex` -> `bibtex` -> `pdflatex` x2) into a clean 11-page [main.pdf](main.pdf) (10-page main paper + References, 1-page Appendices A--C) and [main.bbl](main.bbl) with `0` errors, `0` undefined citations/references, `0` `Overfull \hbox` warnings, and `0` BibTeX warnings.
