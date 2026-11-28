"""The tour question page (GAPS.md G-02): title, exact answer, one button, linked from FAQ, in sitemap."""
import re
from html import unescape

import pytest

from app import create_app, db

ROUTE = '/is-this-a-snowboard-tour'
TITLE = 'Is this a Bansko snowboard tour?'
BODY = [
    'No. You ride your own day, wherever you like. We come along and film it.',
    'We are a film crew. We are not guides or instructors, and we do not run tours or lessons.',
    'You bring your own lift pass and kit. You go home with your holiday on film.',
]


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def page(client, path):
    response = client.get(path)
    assert response.status_code == 200, path
    return unescape(response.get_data(as_text=True))


def test_tour_page_answers_200(client):
    assert client.get(ROUTE).status_code == 200


def test_tour_page_title_and_heading(client):
    html = page(client, ROUTE)
    title = re.search(r'<title>(.*?)</title>', html, re.S).group(1).strip()
    assert title == TITLE
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S).group(1).strip()
    assert h1 == TITLE


def test_tour_page_body_exact(client):
    html = page(client, ROUTE)
    for line in BODY:
        assert f'<p>{line}</p>' in html, line


def test_tour_page_one_button_to_packages(client):
    html = page(client, ROUTE)
    main = html.split('class="ap-section tour-question"', 1)[1].split('</section>', 1)[0]
    buttons = re.findall(r'<a[^>]*class="exp-button"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', main, re.S)
    assert buttons == [('/packages', 'See packages')]


def test_faq_links_to_tour_page(client):
    html = page(client, '/faq')
    entries = [e for e in re.findall(r'<details data-faq.*?</details>', html, re.S) if ROUTE in e]
    assert len(entries) == 1
    assert TITLE in entries[0]


def test_sitemap_lists_tour_page(client):
    xml = page(client, '/sitemap.xml')
    assert re.search(r'<loc>http://[^<]+' + re.escape(ROUTE) + r'</loc>', xml)
