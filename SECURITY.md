# Security Policy

## Scope & Synthetic Data Notice

All datasets, employee names, account IDs, commit SHAs, deployment logs, and audit packets in `ipe-itgc-audit-bench` are **100% synthetic**. This repository does not connect to live HRIS, IdP, ERP, or cloud provider APIs and contains no real customer, employee, or financial data.

## Reporting Bugs or Vulnerabilities

If you discover a verification bypass, SQL tie-out bug, ground-truth manifest discrepancy, or security issue in the evaluation scripts:

1. Do **not** open a public issue containing sensitive API keys (such as `OPENAI_API_KEY`).
2. Open a standard GitHub Issue using the Bug Report template with reproducible steps (`pytest -v` or `python scripts/verify_repo.py` output), or contact the repository maintainer directly via GitHub.
