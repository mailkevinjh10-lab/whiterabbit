"""The journey engine (GAPS.md G-10): the same template renders another place.

The journey template and its scripts take their stops from the data they are
handed. Here they are handed tests/fixtures/other_place.py (four made-up
stops) instead of the seven Bansko stops, with no change to the template or the
scripts, and the page must show four cards and four map markers.
"""
import re
from copy import deepcopy
from pathlib import Path

import pytest
from flask import render_template

from app import create_app, db
from app.experience.content import EXPERIENCE, VERSION, build_experience
from app.experience.public import SHOWCASE_CLOSING, showcase_experience
from tests.fixtures import other_place

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'app' / 'templates' / 'index.html'
SCROLL = ROOT / 'app' / 'static' / 'experience' / 'js' / 'scroll.js'


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def other_place_experience():
    """The built homepage data with only the stops swapped for the other place."""
    data = build_experience([], [], '/gallery', lambda ident: f'/packages/{ident}')
    data['journey']['stops'] = deepcopy(other_place.STOPS)
    return data


def render(app, experience):
    with app.test_request_context('/'):
        return render_template('index.html', experience=experience,
                               experience_version=VERSION, testimonials=[],
                               showcase=experience.get('showcase', False))


def articles(html):
    return re.findall(r'<article id="stop-([^"]+)" class="journey-stop"', html)


def markers(html):
    return re.findall(r'class="map-marker"[^>]*data-map-stop="([^"]+)"', html)


def test_fixture_is_a_different_place_with_four_stops():
    assert len(other_place.STOPS) == 4
    bansko = {s['id'] for s in EXPERIENCE['journey']['stops']}
    assert not bansko & {s['id'] for s in other_place.STOPS}
    for stop in other_place.STOPS:
        assert 'Bansko' not in stop['title'] + ' '.join(stop['lines'])


def test_bansko_still_renders_seven(app):
    html = render(app, build_experience([], [], '/gallery', lambda i: f'/packages/{i}'))
    assert len(articles(html)) == 7
    assert len(markers(html)) == 7


def test_other_place_renders_four_cards_and_four_markers(app):
    html = render(app, other_place_experience())
    ids = [s['id'] for s in other_place.STOPS]
    assert articles(html) == ids
    assert markers(html) == ids
    for stop in other_place.STOPS:
        assert stop['title'] in html
        assert stop['map_label'] in html
        for line in stop['lines']:
            assert line in html
    assert 'stop 4 of 4' in html
    assert 'in 4 stops' in html
    assert 'stop 5 of' not in html
    # None of the Bansko stops leak in.
    for stop in EXPERIENCE['journey']['stops']:
        assert f'id="stop-{stop["id"]}"' not in html


def test_other_place_cards_carry_their_own_clip_ranges(app):
    html = render(app, other_place_experience())
    for i, stop in enumerate(other_place.STOPS):
        clip = stop['clip']
        assert (f'data-stop="{stop["id"]}" data-stop-index="{i}" '
                f'data-start="{clip["start"]}" data-end="{clip["end"]}"') in html


def test_other_place_through_the_showcase_switch(app):
    html = render(app, showcase_experience(other_place_experience()))
    assert len(articles(html)) == 4
    assert len(markers(html)) == 4
    assert SHOWCASE_CLOSING in html
    assert '€' not in html
    assert 'stop-packages' not in html
    assert 'id="hero-book"' not in html


def test_template_and_scripts_hold_no_stop_count():
    """No change is needed because nothing in them fixes the number of stops."""
    template = TEMPLATE.read_text(encoding='utf-8')
    assert 'experience.journey.stops' in template
    assert not re.search(r'\bstops\[\s*6\s*\]|range\(\s*7\s*\)|loop\.index\s*==\s*7', template)
    script = SCROLL.read_text(encoding='utf-8')
    assert not re.search(r'\bstops\[\s*6\s*\]|===\s*7\b|<\s*7\b|length\s*===?\s*7', script)
