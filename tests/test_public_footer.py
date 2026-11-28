"""Every public page footer carries the independence line of GAPS.md G-01, exactly."""
import importlib.util
import re
from html import unescape
from pathlib import Path

import pytest

from app import create_app, db

LINE = ('Momentum Clips is an independent film crew. '
        'We are not connected to the lift operator or any ski school.')

_spec = importlib.util.spec_from_file_location(
    'check_wording', Path(__file__).resolve().parent.parent / 'scripts' / 'check_wording.py')
check_wording = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_wording)


@pytest.fixture(scope='module')
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def html_pages(app):
    client = app.test_client()
    pages = {}
    for route in check_wording.public_routes(app):
        response = client.get(route)
        if response.status_code == 200 and 'text/html' in response.headers.get('Content-Type', ''):
            pages[route] = unescape(response.get_data(as_text=True))
    return pages


def footer(html):
    found = re.findall(r'<footer\b.*?</footer>', html, re.S)
    assert len(found) == 1, 'expected exactly one <footer>'
    return found[0]


def test_public_routes_are_found(app):
    pages = html_pages(app)
    for route in ('/', '/packages', '/faq', '/about', '/is-this-a-snowboard-tour'):
        assert route in pages, route


def test_every_public_footer_has_the_line(app):
    missing = []
    for route, html in html_pages(app).items():
        text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', footer(html)))
        if LINE not in text:
            missing.append(route)
    assert not missing, f'footer without the independence line: {missing}'


def test_not_found_page_footer_has_the_line(app):
    response = app.test_client().get('/no-such-page-here')
    assert response.status_code == 404
    html = unescape(response.get_data(as_text=True))
    if '<footer' in html:
        assert LINE in re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', footer(html)))
