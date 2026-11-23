"""Launch-prime cycle tests (2026-10-31).

Covers:
- L2  — /newsletter/subscribe sends the new `onboarding_welcome` template.
- L4  — /feedback endpoint accepts valid input, rejects invalid, stores to DB.
- L5  — screening questionnaire doc + include template exist and are coherent.
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from app import create_app, db
from app.models.feedback import Feedback
from app.models.newsletter import Newsletter


@pytest.fixture
def app():
    app = create_app("testing")
    app.config["BASE_URL"] = "https://example.test"
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


# --- L2 -------------------------------------------------------------------


def test_newsletter_subscribe_uses_onboarding_welcome(client):
    """New subscriber receives the onboarding_welcome template, not the
    legacy newsletter_welcome one."""
    with patch("app.services.email_service.EmailService.send_email", return_value=True) as send:
        resp = client.post(
            "/newsletter/subscribe",
            data={"email": "rider@example.test"},
            follow_redirects=False,
        )
    assert resp.status_code in (302, 303), resp.data
    assert send.called, "EmailService.send_email was not invoked"
    _, kwargs = send.call_args
    assert kwargs.get("template") == "onboarding_welcome"
    assert kwargs.get("to") == "rider@example.test"
    # Template base_url is forwarded so links in the email point at the right host.
    assert kwargs.get("base_url", "").startswith("https://")


# --- L4 -------------------------------------------------------------------


class TestFeedback:
    def test_get_renders_form(self, client):
        resp = client.get("/feedback")
        assert resp.status_code == 200
        body = resp.data.decode("utf-8", errors="replace")
        assert "feedback-rating" in body
        assert "feedback-text" in body
        assert "feedback-email" in body

    def test_post_valid_stores_and_shows_thanks(self, client, app):
        resp = client.post(
            "/feedback",
            data={
                "rating": "4",
                "text": "The gallery sold me — I booked a slot already.",
                "email": "happy@example.test",
            },
        )
        assert resp.status_code == 200, resp.data
        body = resp.data.decode("utf-8", errors="replace")
        assert "Thanks" in body
        with app.app_context():
            stored = Feedback.query.all()
            assert len(stored) == 1
            assert stored[0].rating == 4
            assert stored[0].email == "happy@example.test"
            assert "booked a slot" in stored[0].text

    def test_post_accepts_anonymous_feedback(self, client, app):
        resp = client.post(
            "/feedback",
            data={"rating": "5", "text": "Loved the alpine design, hated the dollar signs."},
        )
        assert resp.status_code == 200
        with app.app_context():
            stored = Feedback.query.one()
            assert stored.email is None

    def test_post_rejects_bad_rating(self, client):
        resp = client.post(
            "/feedback",
            data={"rating": "7", "text": "A perfectly fine sentence."},
        )
        assert resp.status_code == 400
        assert b"Pick a rating" in resp.data

    def test_post_rejects_short_text(self, client):
        resp = client.post(
            "/feedback",
            data={"rating": "3", "text": "nope"},
        )
        assert resp.status_code == 400
        assert b"sentence or two" in resp.data

    def test_post_rejects_bad_email(self, client):
        resp = client.post(
            "/feedback",
            data={
                "rating": "4",
                "text": "This is a sentence long enough to pass validation.",
                "email": "not-an-email",
            },
        )
        assert resp.status_code == 400
        assert b"email address" in resp.data


# --- L5 -------------------------------------------------------------------


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_screening_questionnaire_artifacts():
    """Both artefacts exist, contain the four question stems, and the
    include covers each select input the doc describes."""
    doc = REPO_ROOT / "docs" / "launch" / "screening-questions.md"
    include = REPO_ROOT / "app" / "templates" / "includes" / "signup_screening.html"

    assert doc.exists(), f"missing: {doc}"
    assert include.exists(), f"missing: {include}"

    doc_text = doc.read_text(encoding="utf-8")
    for heading in [
        "What brings you here?",
        "Who are you riding with?",
        "How soon are you looking to film?",
        "How did you hear about Momentum Clips?",
    ]:
        assert heading in doc_text, f"doc missing section: {heading}"

    inc_text = include.read_text(encoding="utf-8")
    for name in ["screen_intent", "screen_group", "screen_timing", "screen_source"]:
        assert f'name="{name}"' in inc_text, f"include missing field: {name}"
