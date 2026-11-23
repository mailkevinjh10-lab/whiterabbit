"""Prove that `run_security_audits.py` exits non-zero for each failure mode.

Cases covered:

  1. npm missing on PATH (default behaviour; `--allow-missing-npm` NOT passed)
  2. pip-audit subprocess crashes (returncode 2) with empty stdout
  3. pip-audit returns exit 1 and writes MALFORMED JSON into its scratch
     output file for THIS invocation
  4. STALE-REPORT (new in cycle-3): the canonical `pip-audit.stdout.json`
     already contains a valid prior report; the current pip-audit subprocess
     returns exit 1 and writes NOTHING. The verifier MUST return non-zero
     AND the canonical file MUST be unchanged byte-for-byte.

Each case patches the imported `run_security_audits` module and invokes
`main()`. The script exits 0 only if all cases returned a non-zero exit
code (and, for case 4, the canonical file is byte-identical before/after);
otherwise it exits 1 and names the case(s) that leaked through.

Positive-findings coverage lives in `scripts/run_security_audits.py`
executed against the real `requirements.txt` (see cycle-3 `S3-real-run.txt`).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "run_security_audits", SCRIPTS / "run_security_audits.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _invoke_main(mod, out_dir: Path) -> int:
    argv = ["run_security_audits.py", "--out-dir", str(out_dir)]
    with patch.object(sys, "argv", argv):
        return mod.main()


def _fingerprint(path: Path) -> dict:
    data = path.read_bytes()
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "mtime_ns": path.stat().st_mtime_ns,
    }


def _parse_pip_output_arg(cmd: list[str]) -> str | None:
    """Pull the `-o <path>` argument out of the pip-audit cmdline."""
    for i, token in enumerate(cmd):
        if token == "-o" and i + 1 < len(cmd):
            return cmd[i + 1]
    return None


def case_missing_npm(mod, out_dir: Path) -> int:
    """npm missing on PATH, pip-audit stubbed to succeed. Expected: non-zero."""
    def fake_pip(out_dir, requirements):  # noqa: ARG001
        return {"ok": True, "summary": "stub pip ok", "exit": 0, "reason": None,
                "advisories": []}
    with patch.object(mod.shutil, "which", return_value=None), \
         patch.object(mod, "audit_pip", side_effect=fake_pip):
        return _invoke_main(mod, out_dir)


def case_pip_crash(mod, out_dir: Path) -> int:
    """pip-audit subprocess returns exit 2 (not findings — a crash)."""
    def fake_run(cmd, timeout):  # noqa: ARG001
        return (2, "", "pip-audit: internal error", None)
    def fake_npm(out_dir):  # noqa: ARG001
        return {"ok": True, "summary": "stub npm ok", "exit": 0, "reason": None,
                "metadata_vulnerabilities": {"total": 0}}
    with patch.object(mod, "_run", side_effect=fake_run), \
         patch.object(mod, "audit_npm", side_effect=fake_npm):
        return _invoke_main(mod, out_dir)


def case_pip_bad_json(mod, out_dir: Path) -> int:
    """pip-audit exits 1 (vulns-found) and writes GARBAGE to its scratch
    output file for THIS invocation. Expected: schema check rejects it.
    """
    def fake_run(cmd, timeout):  # noqa: ARG001
        # Simulate pip-audit writing garbage to the scratch path it was given.
        scratch = _parse_pip_output_arg(cmd)
        if scratch:
            Path(scratch).parent.mkdir(parents=True, exist_ok=True)
            Path(scratch).write_text(
                "Found 99 known vulnerabilities\n{not valid json",
                encoding="utf-8",
            )
        return (1, "", "Found 99 known vulnerabilities in 7 packages", None)
    def fake_npm(out_dir):  # noqa: ARG001
        return {"ok": True, "summary": "stub npm ok", "exit": 0, "reason": None,
                "metadata_vulnerabilities": {"total": 0}}
    with patch.object(mod, "_run", side_effect=fake_run), \
         patch.object(mod, "audit_npm", side_effect=fake_npm):
        return _invoke_main(mod, out_dir)


def case_stale_report_fails_current_run(mod, out_dir: Path) -> tuple[int, dict]:
    """VERDICT (cycle-2) scenario, verbatim:

      - A valid previous pip-audit.stdout.json already exists at the canonical
        path (produced by a prior successful audit).
      - The current pip-audit subprocess returns exit 1 and writes NOTHING
        (dependency resolution failed, no output produced).
      - Verifier MUST return non-zero.
      - Canonical file MUST be byte-identical before/after.

    Returns (main_rc, fingerprint_report).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    canonical = out_dir / "pip-audit.stdout.json"
    prior = {
        "dependencies": [
            {"name": "flask", "version": "3.1.3", "vulns": []},
            {"name": "requests", "version": "2.32.4", "vulns": [
                {"id": "PYSEC-STALE-OLD", "fix_versions": ["2.33.0"],
                 "aliases": ["CVE-STALE-OLD"], "description": "old"}
            ]},
        ]
    }
    canonical.write_text(json.dumps(prior, indent=2), encoding="utf-8")
    before = _fingerprint(canonical)

    def fake_run(cmd, timeout):  # noqa: ARG001
        # Current pip-audit writes nothing — scratch path is NOT touched.
        return (1, "", "ERROR dependency resolution failed; no output written", None)

    def fake_npm(out_dir):  # noqa: ARG001
        return {"ok": True, "summary": "stub npm valid", "exit": 0, "reason": None,
                "metadata_vulnerabilities": {"total": 0}}

    with patch.object(mod, "_run", side_effect=fake_run), \
         patch.object(mod, "audit_npm", side_effect=fake_npm):
        rc = _invoke_main(mod, out_dir)

    after = _fingerprint(canonical)
    report = {
        "canonical_before": before,
        "canonical_after": after,
        "canonical_bytes_identical": before["sha256"] == after["sha256"],
        "canonical_mtime_unchanged": before["mtime_ns"] == after["mtime_ns"],
    }
    return (rc, report)


def main() -> int:
    mod = _load_module()
    leaked: list[str] = []
    stale_report_detail: dict = {}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)

        for name, func in [
            ("missing_npm", case_missing_npm),
            ("pip_crash", case_pip_crash),
            ("pip_bad_json", case_pip_bad_json),
        ]:
            case_dir = tmp_root / name
            case_dir.mkdir(parents=True, exist_ok=True)
            rc = func(mod, case_dir)
            print(f"[case:{name}] main() returned {rc} "
                  f"({'OK (non-zero as expected)' if rc != 0 else 'LEAKED THROUGH'})")
            if rc == 0:
                leaked.append(name)

        # Stale-report case (returns both rc and fingerprint report).
        stale_dir = tmp_root / "stale_report_fails_current_run"
        stale_dir.mkdir(parents=True, exist_ok=True)
        rc, stale_report_detail = case_stale_report_fails_current_run(mod, stale_dir)
        name = "stale_report_fails_current_run"
        bytes_ok = stale_report_detail["canonical_bytes_identical"]
        print(f"[case:{name}] main() returned {rc}; canonical_bytes_identical={bytes_ok}")
        if rc == 0:
            leaked.append(name + "(rc=0)")
        if not bytes_ok:
            leaked.append(name + "(canonical_modified)")

    print()
    print(json.dumps({
        "cases_run": 4,
        "cases_leaked_through_as_zero": leaked,
        "all_rejected": not leaked,
        "stale_report_detail": stale_report_detail,
    }, indent=2, default=str))
    return 0 if not leaked else 1


if __name__ == "__main__":
    raise SystemExit(main())
