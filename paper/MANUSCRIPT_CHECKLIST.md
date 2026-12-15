# Manuscript Verification Checklist (`ipe-itgc-audit-bench`)

Structured pre-submission checklist for [main.tex](main.tex) and [references.bib](references.bib).

## 1. Authoring, Metadata & Repository Hygiene
- [x] **Author & Date Parity**: `\author{Katkuri Pushkar Reddy\\ Independent Researcher\\ \url{https://github.com/pushkarreddyy/ipe-itgc-audit-bench}}` matches [CITATION.cff](../CITATION.cff) (`version: "1.1.0"`, `date-released: "2026-12-14"`, `preferred-citation` block) and [README.md](../README.md) (`## Citation`), without exposing a personal email. Page 1 `\date{}` is omitted per standard ICLR/NeurIPS/arXiv practice, while December 2026 evaluation context is documented in Sections 4.2 and 6.3.
- [x] **Zero Leaked Local Paths & Secret Hygiene**: No local filesystem paths appear in `main.tex`, `references.bib`, or `MANUSCRIPT_CHECKLIST.md`; [.gitignore](../.gitignore) ignores `.env` and `.env.*` while preserving `.env.example`.
- [x] **Zero Emojis or Marketing Fluff**: No emojis and none of the disallowed terms enforced by [verify_repo.py](../scripts/verify_repo.py).
- [x] **Terminology Hygiene**: Every attestation reference is written as `AICPA SOC 2` (or `Security Operations Center` for incident response); zero bare `SOC` tokens.
- [x] **Line Endings & Encoding**: All `paper/` files (`main.tex`, `references.bib`, `main.bbl`, `MANUSCRIPT_CHECKLIST.md`) use `\n` (LF) line endings and standard ASCII plus LaTeX accents (`\'e`, `\`e`, `\"u`, `$\tau$`).

## 2. Required Manuscript Sections & Structural Order (Standard Benchmark Paper Layout)
- [x] **Title & Abstract**: Quantifies database scale (8 tables, 5,660 rows), 49 blinded packets (`7 x 7`), 3-gate separation, 4 evaluation regimes, headline FCAR reductions, McNemar $p$-values, and residual failure modes across 16 completed runs.
- [x] **Section 1 (Introduction)**: Frames IPE completeness under SOX Section 404 and PCAOB AS 2201 / AS 1105, distinguishes silent SQL/CSV traps from control failures, and lists 4 concrete contributions.
- [x] **Section 2 (Related Work & Positioning)**: Contrasts against `Finch`, `AuditFraudBench`, `FinAuditing`, `Finance Agent`, `IFRS Compliance`, `AuditBench`, $\tau$-bench, `GAIA`, `SWE-bench Verified`, and `AgentDojo` (`tab:related_work`).
- [x] **Section 3 (Benchmark Design, Data Model & Layer 1 Artifacts)**:
  - [x] 3.1 Synthetic Relational Database (`db/seed.py`, `db/schema.sql`, DuckDB, `RNG_SEED=42`, `2026-Q4`, 5,660 rows across 8 tables).
  - [x] 3.2 Three-Gate Flow Diagram (`fig:pipeline`, native TikZ) and 7 base archetypes (`tab:archetypes`).
  - [x] 3.3 49-Packet Parameterized Suite (`schema_version="4.0"`, 7 ERP/IAM/cloud variants with `AICPA SOC 2` Type II CUECs and `LIMIT 25` `MANUAL_SCREENSHOT_CSV` slice).
  - [x] 3.4 Layer 1 Practitioner Artifacts and Verification CLI (7 dual-format audit workpapers and 7 GAO Yellow Book CCCER memos in `.md`/`.json`, 28 files; IIA Three Lines Model 3LoD routing; `AICPA SOC 2` / ISO/IEC 27001 / NIST SP 800-53 crosswalk; NIST OSCAL 1.1.2 `assessment-results`; and `ipe-verify` CLI).
- [x] **Section 4 (Evaluation Harness, Security Controls & Statistical Protocol)**:
  - [x] 4.1 Threat and Operational Model.
  - [x] 4.2 Four Evaluation Regimes (`text_only`, `checklist_cot`, `sql_authoring`, `duckdb_tool`) and `Rule 1`--`Rule 3` separation.
  - [x] 4.3 Blinding, Security Hardening, and Reproducibility (0/196 leaks, 45 forbidden SQL tokens, read-only DuckDB + external-access lock, SSRF/redirect guards, 43 passing tests, byte-for-byte determinism).
  - [x] 4.4 Exact Metrics and Statistical Protocol (Gate 1 Acc, FCAR, FRR, Gate 2 Acc, Gate 3 PCAOB Acc, Under-Escalation, Youden's $J$, 95% Wilson CIs, exact two-sided McNemar tests).
- [x] **Section 5 (Experimental Results)**: Cites all 6 evaluated model families and matches `tab:main_results`, `fig:regime_fcar`, `tab:mcnemar` (32 tests), and `tab:per_archetype` 100% against [RESULTS_ANALYSIS.md](../docs/RESULTS_ANALYSIS.md).
- [x] **Section 6 (Error Analysis, SQL Dialect Failures & Provenance)**: `6.1` residual failures (`trap_screenshot_mismatch`, `v02`/`v06` detective SoD triage, `v03` fixture mismatch, `qwen3.8-27b` & `llama-3.3-70b` error taxonomy), `6.2` autonomous `sql_authoring` trace (`39/49`, `73` queries: `49 ok`, `24` SQL errors), and `6.3` provenance disclosures (`gemini-4-hydrogen` blind sessions, `0/49` drift on all 13 HTTP `_raw.jsonl` files, excluded `47/49` `nemotron` trace).
- [x] **Section 7 & 8 (Limitations, Threats to Validity, Ethics & Conclusion)**: `7.1` Internal/Construct/External Validity, `7.2` Ethics/Provenance/Safe Scope, and `8` Conclusion with GitHub release link (`https://github.com/pushkarreddyy/ipe-itgc-audit-bench`) and `CITATION.cff` disclosure matching `FinAuditing`/`AgentDojo`/`SWE-bench` conventions (no self-citation in bibliography and no subsection under Conclusion).

## 3. Verified Citation Inventory (28 Keys: 100% Cited & Verified)
- [x] Benchmarks & Agents (11): `dong-etal-2026-finch`, `liu2026auditfraudbench`, `wang2026finauditing`, `bigeard2025financeagent`, `anand2026auditbench`, `akasukpe2026ifrs`, `yao2025taubench`, `mialon2024gaia`, `debenedetti2024agentdojo`, `jimenez2024swebench`, `chowdhury2024swebenchverified`.
- [x] Regulatory, GRC & Data Engine (10): `sox2002sec404`, `pcaob2016as2201`, `pcaob2010as1105`, `aicpa2017tsc`, `iso27001_2022`, `iia2020threelines`, `gao2024yellowbook`, `jtf2020nist80053r5`, `nist_oscal`, `raasveldt2019duckdb`.
- [x] Evaluated Model Cards & Technical Reports (7): `deepmind2026gemini4hydrogen`, `openai2025gptoss`, `deepseekai2026v41flash`, `nvidia2026nemotron3ultra`, `grattafiori2024llama3`, `qwen2026qwen38`, `yang2025qwen3`.
- [x] BibTeX Integrity: Zero uncited `.bib` entries, zero self-citations, 100% of `\cite{...}` keys resolve cleanly to `references.bib` and `main.bbl`.

## 4. Local `pdfLaTeX` + `BibTeX` Compilation & Visual Inspection
- [x] Compiled locally with `MiKTeX 25.12` (`pdflatex` -> `bibtex` -> `pdflatex` x2) into a tight 10-page [main.pdf](main.pdf) and [main.bbl](main.bbl) with `0` errors, `0` undefined citations/references, `0` `Overfull \hbox` warnings, and `0` BibTeX warnings.
