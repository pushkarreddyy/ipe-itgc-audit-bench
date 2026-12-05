---
name: Bug report
about: Report a SQL tie-out defect, artifact discrepancy, or test failure
title: "[BUG] "
labels: bug
---

## Summary

Describe the bug, unexpected tie-out result, or manifest mismatch clearly.

## Reproduction Commands

```bash
python db/seed.py
python -m traps.engine
pytest -v
python scripts/verify_repo.py
```

## Expected vs. Observed Output

- **Expected:**
- **Observed:**
