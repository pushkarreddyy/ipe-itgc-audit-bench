## Summary

Describe what changed and why.

## Verification Checklist

- [ ] `ruff check .` passed with 0 errors
- [ ] `pytest -v` passed (all tests, no skipped assertions)
- [ ] `python scripts/verify_repo.py` passed (0 link/hygiene errors, 0 artifact drift)
- [ ] Ground truth remains 100% deterministic (no LLM-as-judge or fabricated baseline values)
