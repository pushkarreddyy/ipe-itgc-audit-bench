"""Repository integrity, determinism, link-resolution, and anti-slop verifier."""

from __future__ import annotations

import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

BANNED_TERMS = (
    "revolutionary",
    "enterprise-grade",
    "next-generation",
    "seamless orchestration",
    "comprehensive ai-powered",
    "delve into",
    "crucial tapestry",
    "paramount importance",
    "multifaceted paradigm",
    "osfi",
    "pipeda",
    "quebec law 25",
)
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF]")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def _sha256_bytes(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_hygiene_and_links() -> list[str]:
    """Verify markdown links resolve, no leaked local paths, no emojis, and no bare SOC terms."""
    errors: list[str] = []
    scan_exts = {".md", ".py", ".csv", ".json", ".toml", ".yml", ".yaml", ".sql", ".tex", ".bib"}

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(
            part in {".git", ".pytest_cache", "__pycache__", ".ruff_cache", "node_modules", "dist", ".astro"}
            for part in path.parts
        ):
            continue
        if path.suffix not in scan_exts:
            continue
        if path.resolve() == pathlib.Path(__file__).resolve():
            continue

        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)

        if "c:\\users\\" in text.lower() or "c:/users/" in text.lower():
            errors.append(f"Leaked local machine path in {rel}")

        if EMOJI_RE.search(text):
            errors.append(f"Emoji detected in {rel}")

        for term in BANNED_TERMS:
            if term in text.lower():
                errors.append(f"Disallowed term '{term}' found in {rel}")

        if path.suffix in {".md", ".py", ".csv"}:
            for idx, line in enumerate(text.splitlines(), 1):
                if re.search(r"\bSOC\b", line) and (
                    "AICPA SOC" not in line
                    and "Security Operations Center" not in line
                    and "SOC 2" not in line
                    and "SOC 1" not in line
                    and "SOC2" not in line
                    and "SOC_" not in line
                ):
                    errors.append(f"Ambiguous bare 'SOC' in {rel}:{idx}")

        if path.suffix == ".md":
            for match in LINK_RE.finditer(text):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_clean = target.split("#", 1)[0]
                if not target_clean:
                    continue
                resolved = (path.parent / target_clean).resolve()
                if not resolved.exists():
                    errors.append(f"Broken relative markdown link '{target}' in {rel}")

    return errors


def check_version_parity() -> list[str]:
    """Ensure release version stays synchronized across package, citation, OSCAL, and runner metadata."""
    errors: list[str] = []
    pyproj = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    oscal = (ROOT / "crosswalks" / "oscal_assessment_results.json").read_text(encoding="utf-8")
    m_py = re.search(r'^version\s*=\s*"([^"]+)"', pyproj, re.MULTILINE)
    m_cf = re.search(r'^version:\s*"([^"]+)"', cff, re.MULTILINE)
    m_os = re.search(r'"version":\s*"([^"]+)"', oscal)
    versions = {
        "pyproject.toml": m_py.group(1) if m_py else "MISSING",
        "CITATION.cff": m_cf.group(1) if m_cf else "MISSING",
        "crosswalks/oscal_assessment_results.json": m_os.group(1) if m_os else "MISSING",
    }
    if len(set(versions.values())) != 1:
        errors.append(f"Version mismatch across release files: {versions}")
    return errors


def check_reproducibility_drift() -> list[str]:
    """Regenerate DB, traps, workpapers, memos, and packets in a sandbox and verify zero drift."""
    errors: list[str] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        sandbox = pathlib.Path(tmpdir) / "repo"
        sandbox.mkdir()
        for folder in ("db", "traps", "workpapers", "memos", "crosswalks", "eval"):
            shutil.copytree(
                ROOT / folder,
                sandbox / folder,
                ignore=shutil.ignore_patterns("__pycache__", "*.duckdb", "*.duckdb.wal"),
            )

        commands = [
            [sys.executable, "db/seed.py"],
            [sys.executable, "-m", "traps.engine"],
            [sys.executable, "-m", "workpapers.generate"],
            [sys.executable, "-m", "memos.generate"],
            [sys.executable, "-m", "crosswalks.export_oscal"],
            [sys.executable, "-m", "eval.build_packets"],
            [sys.executable, "-m", "eval.leaderboard"],
            [sys.executable, "-m", "eval.analyze"],
        ]
        for cmd in commands:
            res = subprocess.run(cmd, cwd=sandbox, capture_output=True, text=True, check=False)
            if res.returncode != 0:
                errors.append(f"Sandbox regeneration failed for {' '.join(cmd)}: {res.stderr}")
                return errors

        check_paths = [
            "traps/manifest.json",
            "crosswalks/oscal_assessment_results.json",
            "eval/packets_manifest.json",
            "LEADERBOARD.md",
            "docs/RESULTS_ANALYSIS.md",
        ]
        for folder in ("workpapers/output", "memos/output", "eval/packets"):
            for f in sorted((ROOT / folder).glob("*")):
                if f.is_file():
                    check_paths.append(f.relative_to(ROOT).as_posix())

        for rel_str in check_paths:
            orig = ROOT / rel_str
            regen = sandbox / rel_str
            if not regen.exists():
                errors.append(f"Missing regenerated artifact in sandbox: {rel_str}")
            elif _sha256_bytes(orig) != _sha256_bytes(regen):
                errors.append(f"Artifact drift detected (checked-in != regenerated): {rel_str}")

    return errors


def check_cli_and_fail_closed() -> list[str]:
    """Verify CLI --help entrypoints and fail-closed API key validation."""
    errors: list[str] = []
    for mod in (
        "workpapers.generate",
        "memos.generate",
        "crosswalks.export_oscal",
        "traps.verify_extract",
        "eval.analyze",
        "eval.build_packets",
        "eval.human_review_cli",
        "eval.leaderboard",
        "eval.run_bench",
        "eval.score",
    ):
        res = subprocess.run(
            [sys.executable, "-m", mod, "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            errors.append(f"CLI --help failed for {mod}: {res.stderr}")

    env = dict(os.environ)
    env.pop("OPENAI_API_KEY", None)
    fail_closed = subprocess.run(
        [sys.executable, "-m", "eval.run_bench", "--regime", "text_only", "--limit", "1"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if fail_closed.returncode == 0:
        errors.append("eval.run_bench unexpectedly exited 0 without OPENAI_API_KEY or --smoke-test")

    return errors


def main() -> int:
    hygiene_errors = check_hygiene_and_links()
    version_errors = check_version_parity()
    drift_errors = check_reproducibility_drift()
    cli_errors = check_cli_and_fail_closed()

    all_errors = hygiene_errors + version_errors + drift_errors + cli_errors
    if all_errors:
        for err in all_errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print("OK: hygiene/links passed (0 errors), artifact determinism matched byte-for-byte, CLI & fail-closed guards passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
