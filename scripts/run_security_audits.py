"""Run `npm audit` and `pip-audit`, saving complete machine-readable results.

Exit codes:
    0 — both audits produced a complete, parseable, schema-conformant JSON
        result (regardless of how many advisories were found).
    2 — either audit could not produce such a result: missing tool, crash,
        empty stdout, unparseable JSON, or missing required fields.
        (By default a missing `npm` on PATH is a FAIL. CI without node can
        pass `--allow-missing-npm` to downgrade that to a non-fatal SKIP.)

Vulnerability triage is NOT this script's job and does NOT change the exit
code — a successful audit that reports 100 findings still exits 0. See
HANDOFF.md for triage.

Artifacts written under --out-dir (default `.runs/security-audit/`):
    npm-audit.stdout.json  — raw npm audit JSON (no leading text)
    npm-audit.stderr.txt   — raw npm stderr
    npm-audit.exit         — single integer line, real exit code
    pip-audit.stdout.json  — raw pip-audit JSON written via `-o` (no mix with the stderr "Found N" summary)
    pip-audit.stderr.txt   — raw pip-audit stderr
    pip-audit.exit         — single integer line, real exit code
    summary.json           — structured summary of both tools' outcomes
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _run(cmd: list[str], timeout: int) -> tuple[int, str, str, str | None]:
    """Return (returncode, stdout, stderr, error_or_None). `error_or_None`
    is set if the subprocess could not be launched or timed out."""
    try:
        proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        return (127, "", "", f"not found: {exc}")
    except subprocess.TimeoutExpired:
        return (124, "", "", f"timeout after {timeout}s")
    return (proc.returncode, proc.stdout or "", proc.stderr or "", None)


def audit_npm(out_dir: Path) -> dict:
    """Run `npm audit --omit=dev --json`. Returns a result dict with keys
    ok (bool), summary (str), exit (int|None), reason (str|None)."""
    npm = shutil.which("npm")
    if npm is None:
        return {"ok": False, "summary": "npm not on PATH", "exit": None,
                "reason": "missing_tool"}

    rc, stdout, stderr, launch_err = _run([npm, "audit", "--omit=dev", "--json"], timeout=180)
    _write(out_dir / "npm-audit.stdout.json", stdout)
    _write(out_dir / "npm-audit.stderr.txt", stderr)
    _write(out_dir / "npm-audit.exit", f"{rc}\n")

    if launch_err is not None:
        return {"ok": False, "summary": launch_err, "exit": rc, "reason": "launch_error"}
    # npm audit exits 0 for no vulns, 1 when it found vulns. 2+ means a real crash.
    if rc not in (0, 1):
        return {"ok": False,
                "summary": f"npm audit crashed (exit {rc}); stderr: {stderr.strip()[:400]}",
                "exit": rc, "reason": "crash"}
    if not stdout.strip():
        return {"ok": False, "summary": "npm audit stdout empty", "exit": rc,
                "reason": "empty_stdout"}
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as exc:
        return {"ok": False, "summary": f"npm audit JSON unparseable: {exc}",
                "exit": rc, "reason": "unparseable_json"}
    meta = (data.get("metadata") or {}).get("vulnerabilities")
    if not isinstance(meta, dict):
        return {"ok": False,
                "summary": "npm audit JSON missing metadata.vulnerabilities object",
                "exit": rc, "reason": "schema_missing_field"}
    parts = ", ".join(f"{k}:{v}" for k, v in sorted(meta.items()))
    return {"ok": True,
            "summary": f"npm metadata.vulnerabilities = {{{parts}}}",
            "exit": rc, "reason": None,
            "metadata_vulnerabilities": meta}


def audit_pip(out_dir: Path, requirements: Path) -> dict:
    """Run `pip-audit -r <requirements> --format json -o <scratch>`.

    PER-INVOCATION ISOLATION. Each call writes to a UUID-tagged scratch
    file and promotes it to the canonical `pip-audit.stdout.json` ONLY
    after the scratch file validates. If the current invocation crashes,
    writes nothing, writes an empty file, writes unparseable JSON, or
    writes JSON missing the required schema fields, the canonical path
    is NEVER touched and this function returns non-zero WITHOUT reading
    any prior content from the canonical path.

    This specifically defeats the stale-report hole: a failed current
    run can no longer be papered over by a prior successful run's JSON.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch_dir = out_dir / "_scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    import uuid as _uuid
    scratch = scratch_dir / f"pip-audit.{_uuid.uuid4().hex}.json"
    canonical = out_dir / "pip-audit.stdout.json"

    # Pre-check the scratch path is truly empty of a conflicting stale file.
    if scratch.exists():
        scratch.unlink()

    cmd = [sys.executable, "-m", "pip_audit",
           "--format", "json",
           "-o", str(scratch),
           "-r", str(requirements)]
    rc, _console_stdout, stderr, launch_err = _run(cmd, timeout=600)
    _write(out_dir / "pip-audit.stderr.txt", stderr)
    _write(out_dir / "pip-audit.exit", f"{rc}\n")
    _write(out_dir / "pip-audit.scratch-path", str(scratch) + "\n")

    def _bail(summary: str, reason: str) -> dict:
        # Remove the scratch file if it leaked out; the canonical path is left
        # exactly as it was before this invocation (not read, not written).
        try:
            if scratch.exists():
                scratch.unlink()
        except OSError:
            pass
        return {"ok": False, "summary": summary, "exit": rc, "reason": reason}

    if launch_err is not None:
        return _bail(launch_err, "launch_error")
    # pip-audit exits 1 when advisories were found; 2+ means a real crash.
    if rc not in (0, 1):
        return _bail(f"pip-audit crashed (exit {rc}); stderr: {stderr.strip()[:400]}", "crash")
    if not scratch.exists():
        return _bail("pip-audit did not write JSON output for this invocation",
                     "missing_json")
    try:
        text = scratch.read_text(encoding="utf-8")
    except OSError as exc:
        return _bail(f"pip-audit scratch unreadable: {exc}", "scratch_unreadable")
    if not text.strip():
        return _bail("pip-audit JSON empty", "empty_json")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return _bail(f"pip-audit JSON unparseable: {exc}", "unparseable_json")
    deps = data.get("dependencies")
    if not isinstance(deps, list):
        return _bail("pip-audit JSON missing dependencies list",
                     "schema_missing_field")

    # Promote scratch -> canonical only after full validation.
    # os.replace is atomic within one filesystem.
    import os as _os
    _os.replace(scratch, canonical)

    affected = [d for d in deps if d.get("vulns")]
    advisories = []
    for d in affected:
        name = d.get("name")
        version = d.get("version")
        for v in d.get("vulns", []) or []:
            advisories.append({
                "package": name,
                "installed": version,
                "id": v.get("id"),
                "aliases": v.get("aliases") or [],
                "fix_versions": v.get("fix_versions") or [],
            })
    summary = (f"pip-audit scanned {len(deps)} deps; "
               f"{len(affected)} package(s) with findings, "
               f"{len(advisories)} advisory record(s)")
    return {"ok": True, "summary": summary, "exit": rc, "reason": None,
            "deps_scanned": len(deps),
            "packages_with_findings": sorted({a["package"] for a in advisories}),
            "advisories": advisories,
            "canonical_path": str(canonical)}


def main() -> int:
    parser = argparse.ArgumentParser(description="run security audits")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO / ".runs" / "security-audit",
        help="Directory for machine-readable artifacts (created if missing).",
    )
    parser.add_argument(
        "--requirements",
        type=Path,
        default=REPO / "requirements.txt",
        help="Path to the requirements file to audit.",
    )
    parser.add_argument(
        "--allow-missing-npm",
        action="store_true",
        help="Treat missing `npm` as a non-fatal SKIP instead of FAIL.",
    )
    args = parser.parse_args()

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"audit output dir: {out_dir}")

    print("\n===== npm audit --omit=dev --json =====")
    npm = audit_npm(out_dir)
    if (not npm["ok"]) and args.allow_missing_npm and npm.get("reason") == "missing_tool":
        print("npm: SKIP (allow-missing-npm)")
        npm = {"ok": True, "summary": "SKIP: npm not on PATH",
               "exit": None, "reason": "skipped"}
    print(f"npm result: ok={npm['ok']} summary={npm['summary']}")

    print("\n===== pip-audit --format json =====")
    pip = audit_pip(out_dir, args.requirements.resolve())
    print(f"pip result: ok={pip['ok']} summary={pip['summary']}")

    summary = {
        "npm": {k: v for k, v in npm.items() if k != "advisories"},
        "pip": {k: v for k, v in pip.items() if k != "advisories"},
        "pip_advisories": pip.get("advisories", []),
    }
    _write(out_dir / "summary.json",
           json.dumps(summary, indent=2, sort_keys=True) + "\n")

    print("\n===== SUMMARY =====")
    print(f"npm : {'OK ' if npm['ok'] else 'FAIL'} — {npm['summary']}")
    print(f"pip : {'OK ' if pip['ok'] else 'FAIL'} — {pip['summary']}")
    print(f"summary.json: {out_dir / 'summary.json'}")

    return 0 if (npm["ok"] and pip["ok"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
