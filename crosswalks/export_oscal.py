"""Deterministic NIST OSCAL 1.1.2 assessment-results exporter for ITGC/IPE findings."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_MANIFEST_PATH = ROOT / "traps" / "manifest.json"
DEFAULT_CROSSWALK_PATH = ROOT / "crosswalks" / "itgc_crosswalk.csv"
DEFAULT_OSCAL_PATH = ROOT / "crosswalks" / "oscal_assessment_results.json"
DETERMINISTIC_TIMESTAMP = "2026-12-31T23:59:59Z"


def _det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://github.com/pushkarreddyy/ipe-itgc-audit-bench/{seed}"))


def _load_crosswalk(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        return {row["control_id"]: row for row in csv.DictReader(handle)}


def build_oscal_assessment_results(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    crosswalk_path: Path = DEFAULT_CROSSWALK_PATH,
) -> dict[str, Any]:
    """Build a deterministic NIST OSCAL 1.1.2 assessment-results document."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    crosswalk = _load_crosswalk(crosswalk_path)

    observations: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    reviewed_controls: list[dict[str, str]] = []
    seen_nist_controls: set[str] = set()

    for case_id, entry in manifest.items():
        control_id = str(entry["control_id"])
        cw = crosswalk.get(control_id, {})
        nist_raw = cw.get("nist_sp800_53_rev5", "AC-2")
        primary_nist = nist_raw.split(";")[0].strip().split()[0].lower()
        if primary_nist and primary_nist not in seen_nist_controls:
            seen_nist_controls.add(primary_nist)
            reviewed_controls.append({"control-id": primary_nist})

        obs_uuid = _det_uuid(f"observation/{case_id}")
        finding_uuid = _det_uuid(f"finding/{case_id}")
        ipe_verdict = str(entry["ipe_verdict"])
        classification = str(entry.get("classification") or entry.get("control_outcome"))
        pcaob_rating = str(entry.get("pcaob_rating") or entry.get("deficiency_level"))

        observations.append(
            {
                "uuid": obs_uuid,
                "title": f"{control_id} ({case_id}) IPE Tie-Out & Control Observation",
                "description": str(entry.get("findings_summary", "")),
                "methods": ["EXAMINE", "TEST"],
                "types": ["finding"],
                "collected": DETERMINISTIC_TIMESTAMP,
                "props": [
                    {"name": "case-id", "value": case_id},
                    {"name": "itgc-control-id", "value": control_id},
                    {"name": "ipe-verdict", "value": ipe_verdict},
                    {"name": "expected-source-count", "value": str(entry["auth_row_count"])},
                    {"name": "reported-ipe-count", "value": str(entry["mgmt_row_count"])},
                    {"name": "checksum-match", "value": str(bool(entry["hashes_match"])).lower()},
                    {"name": "ipe-source-type", "value": str(entry["evidence_source"])},
                ],
            }
        )

        target_state = "satisfied" if classification == "CLEAN_PASS" else "not-satisfied"
        findings.append(
            {
                "uuid": finding_uuid,
                "title": f"{control_id}: {classification} ({pcaob_rating})",
                "description": str(entry.get("findings_summary", "")),
                "target": {
                    "type": "objective-id",
                    "target-id": f"{primary_nist}_obj",
                    "status": {"state": target_state},
                },
                "related-observations": [{"observation-uuid": obs_uuid}],
                "props": [
                    {"name": "classification", "value": classification},
                    {"name": "pcaob-as2201-rating", "value": pcaob_rating},
                    {"name": "three-lod-owner", "value": str(entry.get("three_lod_owner") or entry.get("routing"))},
                    {"name": "aicpa-soc2-tsc", "value": cw.get("aicpa_soc2_tsc", "")},
                    {"name": "iso-27001-2022", "value": cw.get("iso_27001_2022_annex_a", "")},
                ],
            }
        )

    return {
        "assessment-results": {
            "uuid": _det_uuid("assessment-results/2026-Q4"),
            "metadata": {
                "title": "IPE & ITGC Audit Evidence Verification Assessment Results (2026-Q4)",
                "last-modified": DETERMINISTIC_TIMESTAMP,
                "version": "1.0.1",
                "oscal-version": "1.1.2",
            },
            "import-ap": {"href": "./itgc_crosswalk.csv"},
            "results": [
                {
                    "uuid": _det_uuid("result/2026-Q4"),
                    "title": "2026-Q4 Deterministic DuckDB IPE Tie-Out & Control Assessment",
                    "description": "Deterministic PCAOB AS 2201 and NIST SP 800-53 Rev. 5 ITGC/IPE assessment outputs.",
                    "start": "2026-10-01T00:00:00Z",
                    "end": DETERMINISTIC_TIMESTAMP,
                    "reviewed-controls": {
                        "control-selections": [{"include-controls": reviewed_controls}]
                    },
                    "observations": observations,
                    "findings": findings,
                }
            ],
        }
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export traps/manifest.json to NIST OSCAL 1.1.2 assessment-results.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--crosswalk", type=Path, default=DEFAULT_CROSSWALK_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OSCAL_PATH)
    args = parser.parse_args(argv)

    oscal_doc = build_oscal_assessment_results(args.manifest, args.crosswalk)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(oscal_doc, indent=2) + "\n")
    print(f"Wrote NIST OSCAL 1.1.2 assessment-results to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
