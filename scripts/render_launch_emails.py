"""Render-check every launch-prime email template against the Jinja env.

Produces one byte count per template on stdout and raises on any template
that fails to compile. This is the verify step for CHECKLIST items L1 and L3;
it does NOT send anything.
"""
from __future__ import annotations

import sys
from pathlib import Path

from flask import render_template

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402


TEMPLATES = [
    # L1 — onboarding sequence
    ("onboarding_welcome.html", dict(first_name="Alex")),
    ("onboarding_welcome.txt", dict(first_name="Alex")),
    ("onboarding_feature_intro.html", {}),
    ("onboarding_feature_intro.txt", {}),
    ("onboarding_feedback_request.html", {}),
    ("onboarding_feedback_request.txt", {}),
    # L3 — marketing
    (
        "marketing_launch.html",
        dict(headline="We're live.", lede="Bookings open.", offer="10% off first session before Dec 1."),
    ),
    (
        "marketing_launch.txt",
        dict(headline="We're live.", lede="Bookings open.", offer="10% off first session before Dec 1."),
    ),
    (
        "marketing_reengagement.html",
        dict(unsubscribe_url="https://example.test/unsub/t"),
    ),
    (
        "marketing_reengagement.txt",
        dict(unsubscribe_url="https://example.test/unsub/t"),
    ),
]


def main() -> int:
    app = create_app("testing")
    failures: list[tuple[str, str]] = []
    with app.app_context(), app.test_request_context("/"):
        for name, ctx in TEMPLATES:
            try:
                rendered = render_template(f"emails/{name}", **ctx)
            except Exception as exc:  # pragma: no cover — captured in evidence
                failures.append((name, str(exc)))
                print(f"FAIL  emails/{name}: {exc}")
                continue
            size = len(rendered.encode("utf-8"))
            if size < 100:
                failures.append((name, f"rendered output too small ({size} bytes)"))
                print(f"FAIL  emails/{name}: {size} bytes (empty?)")
                continue
            print(f"ok    emails/{name}: {size} bytes")
    if failures:
        print(f"\n{len(failures)} failure(s)")
        return 1
    print(f"\nall {len(TEMPLATES)} templates rendered")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
