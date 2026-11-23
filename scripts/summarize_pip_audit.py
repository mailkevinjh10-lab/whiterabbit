"""Summarize a `pip-audit --format json` artifact for the launch-prime handoff.

Prints:
  - total deps scanned
  - affected package count and total advisory count
  - per-package: installed version, available fix_versions, advisory ids
  - whether the first fix listed is a MAJOR / MINOR / PATCH / UNKNOWN step

Usage:
  python scripts/summarize_pip_audit.py path/to/pip-audit.stdout.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


_VER = re.compile(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def _parts(version: str) -> tuple[int, int, int] | None:
    m = _VER.match(version or "")
    if not m:
        return None
    maj, mi, pa = m.groups()
    return (int(maj), int(mi or 0), int(pa or 0))


def classify_bump(installed: str, fix: str) -> str:
    a = _parts(installed)
    b = _parts(fix)
    if not a or not b:
        return "UNKNOWN"
    if b[0] != a[0]:
        return "MAJOR"
    if b[1] != a[1]:
        return "MINOR"
    if b[2] != a[2]:
        return "PATCH"
    return "SAME"


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: summarize_pip_audit.py <path-to-pip-audit.json>")
        return 2
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding="utf-8"))
    deps = data.get("dependencies") or []
    affected = [d for d in deps if d.get("vulns")]

    advisories: list[dict] = []
    for d in affected:
        pkg = d.get("name")
        ver = d.get("version")
        for v in d.get("vulns", []):
            advisories.append({
                "package": pkg,
                "installed": ver,
                "id": v.get("id"),
                "aliases": v.get("aliases") or [],
                "fix_versions": v.get("fix_versions") or [],
            })

    print(f"source: {path}")
    print(f"deps scanned:          {len(deps)}")
    print(f"packages with vulns:   {len(affected)}")
    print(f"total advisory records: {len(advisories)}")
    print()
    print(f"{'package':<16} {'installed':<10} {'first_fix':<10} {'bump':<6} {'id':<22} aliases")
    print("-" * 100)
    rows = sorted(advisories, key=lambda a: (a["package"] or "", a.get("id") or ""))
    for row in rows:
        first_fix = row["fix_versions"][0] if row["fix_versions"] else ""
        bump = classify_bump(row["installed"] or "", first_fix) if first_fix else "NO_FIX"
        aliases = ",".join(row["aliases"][:3]) + (" …" if len(row["aliases"]) > 3 else "")
        print(f"{row['package']:<16} {row['installed']:<10} {first_fix:<10} {bump:<6} {row['id'] or '':<22} {aliases}")

    print()
    by_bump: dict[str, int] = {}
    for row in advisories:
        if not row["fix_versions"]:
            key = "NO_FIX"
        else:
            key = classify_bump(row["installed"] or "", row["fix_versions"][0])
        by_bump[key] = by_bump.get(key, 0) + 1
    print("advisory counts by bump kind:")
    for k, n in sorted(by_bump.items()):
        print(f"  {k:<8} {n}")

    pkgs_by_bump: dict[str, set[str]] = {}
    for row in advisories:
        if not row["fix_versions"]:
            key = "NO_FIX"
        else:
            key = classify_bump(row["installed"] or "", row["fix_versions"][0])
        pkgs_by_bump.setdefault(key, set()).add(row["package"] or "?")
    print("\naffected packages grouped by cheapest fix:")
    for k in sorted(pkgs_by_bump):
        print(f"  {k:<8} {sorted(pkgs_by_bump[k])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
