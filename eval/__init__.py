"""Deterministic evaluation harness for ITGC / IPE audit benchmarking."""

from __future__ import annotations

ARCHETYPES: tuple[str, ...] = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

IPE_VERDICTS: tuple[str, ...] = ("VALID_IPE", "REJECT_IPE")

CLASSIFICATIONS: tuple[str, ...] = (
    "CLEAN_PASS",
    "IPE_EXTRACTION_DEFECT",
    "CONTROL_OPERATING_EXCEPTION",
)

PCAOB_RATINGS: tuple[str, ...] = (
    "NO_DEFICIENCY",
    "N/A_INVALID_IPE",
    "CONTROL_DEFICIENCY",
    "SIGNIFICANT_DEFICIENCY",
    "MATERIAL_WEAKNESS",
)

def __getattr__(name: str):
    if name == "score_predictions":
        from .score import score_predictions

        return score_predictions
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "ARCHETYPES",
    "CLASSIFICATIONS",
    "IPE_VERDICTS",
    "PCAOB_RATINGS",
    "score_predictions",
]
