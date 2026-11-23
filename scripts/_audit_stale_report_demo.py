"""Independent proof that `audit_pip` refuses stale output.

The precise reviewer-named scenario:

    1. A valid previous `pip-audit.stdout.json` sits at the canonical path.
    2. The current pip-audit invocation returns exit 1 and writes NO new
       JSON (dependency resolution failed, no output produced).
    3. The whole verifier MUST return non-zero AND the canonical file
       MUST be unchanged (identical bytes before and after).

Steps:
  - Create a temp out_dir and plant a valid prior canonical JSON there.
  - Record the canonical file's bytes-level fingerprint (sha256 + mtime).
  - Patch `_run` to simulate pip-audit exit 1 with no output written to
    the scratch path. Patch `audit_npm` so we isolate the pip path.
  - Invoke `main()` and record its exit code.
  - Re-fingerprint the canonical file; assert it is byte-for-byte
    identical and that main() returned non-zero.

Exits 0 only if both assertions hold. Writes a structured JSON summary
to stdout.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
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


def _fingerprint(path: Path) -> dict:
    data = path.read_bytes()
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "mtime_ns": path.stat().st_mtime_ns,
    }


def main() -> int:
    mod = _load_module()

    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "audit-real"
        out_dir.mkdir(parents=True)
        canonical = out_dir / "pip-audit.stdout.json"

        # Plant a valid prior report — this is exactly what a successful
        # earlier audit would have left on disk.
        prior = {
            "dependencies": [
                {"name": "flask", "version": "3.1.3", "vulns": []},
                {"name": "requests", "version": "2.32.4", "vulns": [
                    {"id": "PYSEC-STALE-1", "fix_versions": ["2.33.0"],
                     "aliases": ["CVE-STALE-OLD"], "description": "old"}
                ]},
            ]
        }
        canonical.write_text(json.dumps(prior, indent=2), encoding="utf-8")
        before = _fingerprint(canonical)

        # Simulate: current pip-audit returns exit 1 and WRITES NOTHING.
        # `_run` is the only code path that spawns pip-audit, so stubbing
        # it stops the subprocess from touching the scratch path.
        def fake_run(cmd, timeout):  # noqa: ARG001
            return (1, "", "ERROR dependency resolution failed; no output written", None)

        def fake_npm(out_dir):  # noqa: ARG001
            return {"ok": True, "summary": "stub npm valid", "exit": 0,
                    "reason": None, "metadata_vulnerabilities": {"total": 0}}

        argv = ["run_security_audits.py", "--out-dir", str(out_dir)]
        with patch.object(mod, "_run", side_effect=fake_run), \
             patch.object(mod, "audit_npm", side_effect=fake_npm), \
             patch.object(sys, "argv", argv):
            main_rc = mod.main()

        after = _fingerprint(canonical)

        result = {
            "main_rc": main_rc,
            "canonical_before": before,
            "canonical_after": after,
            "canonical_unchanged": before == after,
            "canonical_bytes_identical": before["sha256"] == after["sha256"],
            "canonical_mtime_unchanged": before["mtime_ns"] == after["mtime_ns"],
            # Did any scratch leak into _scratch/ after a failed run?
            "scratch_dir_contents": sorted([p.name for p in (out_dir / "_scratch").iterdir()])
                if (out_dir / "_scratch").exists() else [],
        }
        print(json.dumps(result, indent=2))

        if main_rc == 0:
            print("FAIL: verifier returned 0 despite failed current invocation.",
                  file=sys.stderr)
            return 1
        if not result["canonical_bytes_identical"]:
            print("FAIL: canonical pip-audit.stdout.json was modified "
                  "despite failed current invocation.", file=sys.stderr)
            return 1
        if result["scratch_dir_contents"]:
            # Not strictly required by the acceptance criteria, but a failed
            # run should not leave scratch garbage behind.
            print("WARN: scratch file leaked:", result["scratch_dir_contents"],
                  file=sys.stderr)
        print("PASS: stale-report scenario correctly rejected; canonical untouched.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
