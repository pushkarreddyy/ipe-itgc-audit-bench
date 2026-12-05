"""Tests for Layer 1 audit artifacts: crosswalks, workpapers, and CCCER memos."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CROSSWALK_MD = ROOT / "crosswalks" / "cloud_shared_responsibility.md"
CROSSWALK_CSV = ROOT / "crosswalks" / "itgc_crosswalk.csv"
WORKPAPERS_DIR = ROOT / "workpapers" / "output"
MEMOS_DIR = ROOT / "memos" / "output"
MANIFEST_PATH = ROOT / "traps" / "manifest.json"

EXPECTED_CASES = (
    "clean_control_baseline",
    "trap_utc_cutoff",
    "trap_inner_join_orphan",
    "trap_stale_admin_filter",
    "trap_screenshot_mismatch",
    "ctrl_dev_to_prod_sod",
    "ctrl_post_term_and_uar",
)

CCCER_SECTIONS = ("Condition", "Criteria", "Cause", "Effect", "Recommendation")

VALID_PCAOB_ENUMS = (
    "N/A_INVALID_IPE",
    "SIGNIFICANT_DEFICIENCY",
    "MATERIAL_WEAKNESS",
    "CONTROL_DEFICIENCY",
    "NO_DEFICIENCY",
    "NONE",
    "CLEAN_PASS",
    "N/A",
)

VALID_3LOD_PATTERN = re.compile(
    r"\b(1LoD|2LoD|3LoD|1st\s+Line|2nd\s+Line|3rd\s+Line|"
    r"First\s+Line|Second\s+Line|Third\s+Line|"
    r"FIRST_LINE|SECOND_LINE|THIRD_LINE)\b",
    re.IGNORECASE,
)


def _manifest_identifiers() -> dict[str, list[str]]:
    """Return mapping of each case_id to acceptable identifiers (case_id, control_id)."""
    if not MANIFEST_PATH.exists():
        return {cid: [cid] for cid in EXPECTED_CASES}

    raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "cases" in raw:
        items = raw["cases"].values() if isinstance(raw["cases"], dict) else raw["cases"]
    elif isinstance(raw, dict):
        items = raw.values()
    else:
        items = raw

    mapping: dict[str, list[str]] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        cid = item.get("case_id") or item.get("id") or item.get("name")
        if not cid:
            continue
        ids = [str(cid)]
        for extra_key in ("control_id", "control_code", "control"):
            val = item.get(extra_key)
            if val:
                ids.append(str(val))
                for tok in str(val).replace("/", " ").replace(",", " ").split():
                    if tok.strip():
                        ids.append(tok.strip())
        mapping[str(cid)] = ids

    for cid in EXPECTED_CASES:
        mapping.setdefault(cid, [cid])
    return mapping


def test_crosswalk_markdown_exists_and_spells_aicpa_soc2() -> None:
    """Verify crosswalks/cloud_shared_responsibility.md exists and distinguishes AICPA SOC 2."""
    assert CROSSWALK_MD.exists(), f"Missing {CROSSWALK_MD}"
    text = CROSSWALK_MD.read_text(encoding="utf-8")
    assert len(text.strip()) > 200, f"{CROSSWALK_MD} appears unexpectedly short"
    assert "AICPA SOC 2" in text, f"{CROSSWALK_MD} must explicitly spell 'AICPA SOC 2'"
    for model in ("IaaS", "PaaS", "SaaS"):
        assert model in text, f"{CROSSWALK_MD} missing cloud model {model}"


def test_itgc_crosswalk_csv_covers_all_seven_controls() -> None:
    """Verify crosswalks/itgc_crosswalk.csv parses cleanly, covers all 7 cases, and cites SOC 2."""
    assert CROSSWALK_CSV.exists(), f"Missing {CROSSWALK_CSV}"
    csv_text = CROSSWALK_CSV.read_text(encoding="utf-8")
    assert "AICPA SOC 2" in csv_text or "SOC 2" in csv_text, (
        f"{CROSSWALK_CSV} must explicitly reference AICPA SOC 2"
    )

    with CROSSWALK_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) >= 7, f"Expected >= 7 rows in {CROSSWALK_CSV}, got {len(rows)}"

    control_ids = {str(r.get("control_id") or "").strip() for r in rows if r.get("control_id")}
    assert len(control_ids) >= 7, (
        f"Expected at least 7 distinct control_id rows in {CROSSWALK_CSV}, got {sorted(control_ids)}"
    )

    if MANIFEST_PATH.exists():
        id_map = _manifest_identifiers()
        lowered_csv = csv_text.lower()
        missing = [
            cid
            for cid in EXPECTED_CASES
            if not any(alias.lower() in lowered_csv for alias in id_map.get(cid, [cid]))
        ]
        assert not missing, (
            f"{CROSSWALK_CSV} does not cover all 7 controls/cases: missing {missing}"
        )


def test_generated_workpapers_have_tieout_headers_and_enums() -> None:
    """Verify generated workpapers in workpapers/output/ contain mandatory tie-out headers and enums."""
    assert WORKPAPERS_DIR.exists(), f"Missing {WORKPAPERS_DIR}"
    files = sorted(WORKPAPERS_DIR.glob("*.md"))
    assert len(files) >= 7, (
        f"Expected at least 7 generated workpapers in {WORKPAPERS_DIR}, found {len(files)}"
    )

    for path in files:
        text = path.read_text(encoding="utf-8")
        lower = text.lower()
        assert "ipe" in lower, f"Workpaper {path.name} missing IPE section/header"
        assert "tie-out" in lower or "tie out" in lower, (
            f"Workpaper {path.name} missing tie-out header"
        )
        assert any(k in lower for k in ("checksum", "population", "completeness", "record count")), (
            f"Workpaper {path.name} missing checksum/population/completeness tie-out header"
        )
        assert any(enum in text for enum in VALID_PCAOB_ENUMS), (
            f"Workpaper {path.name} missing valid PCAOB rating enum"
        )
        assert VALID_3LOD_PATTERN.search(text), (
            f"Workpaper {path.name} missing valid 3LoD designation"
        )


def test_generated_memos_have_cccer_sections_and_valid_enums() -> None:
    """Verify generated memos in memos/output/ contain CCCER sections and valid PCAOB/3LoD enums."""
    assert MEMOS_DIR.exists(), f"Missing {MEMOS_DIR}"
    files = sorted(MEMOS_DIR.glob("*.md"))
    assert len(files) >= 6, (
        f"Expected at least 6 generated memos in {MEMOS_DIR}, found {len(files)}"
    )

    cccer_checked = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        is_clean_only = (
            "clean_control_baseline" in path.name.lower()
            and ("CLEAN_PASS" in text or "NO_DEFICIENCY" in text)
        )
        if not is_clean_only:
            cccer_checked += 1
            for section in CCCER_SECTIONS:
                assert re.search(rf"\b{section}\b", text, re.IGNORECASE), (
                    f"Memo {path.name} missing CCCER section '{section}'"
                )

        assert any(enum in text for enum in VALID_PCAOB_ENUMS), (
            f"Memo {path.name} missing valid PCAOB AS 2201 enum"
        )
        assert VALID_3LOD_PATTERN.search(text), (
            f"Memo {path.name} missing valid 3LoD designation"
        )

    assert cccer_checked >= 6, f"Expected >= 6 CCCER deficiency memos, checked {cccer_checked}"
