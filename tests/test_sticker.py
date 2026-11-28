"""Sticker link /s/<code> (GAPS.md G-09): redirect to one target, count per code per day."""
import pytest

from app import create_app, db
from app.experience import content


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


def location(response):
    loc = response.headers['Location']
    return loc.removeprefix('http://localhost')


@pytest.mark.parametrize('code', ['bansko-lift-1', 'never-printed', 'A1', 'x' * 32])
def test_redirect_any_code_goes_to_target(client, code):
    response = client.get(f'/s/{code}')
    assert response.status_code == 302
    assert location(response) == content.STICKER_TARGET


@pytest.mark.parametrize('path', ['/s/bad_code!', '/s/' + 'y' * 33, '/s/a/b', '/s/'])
def test_redirect_bad_code_still_redirects(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert location(response) == content.STICKER_TARGET


def test_redirect_adds_nothing_to_the_address(client):
    response = client.get('/s/bansko-lift-1?utm_source=sticker&ref=me')
    assert response.status_code == 302
    assert location(response) == content.STICKER_TARGET
    assert '?' not in response.headers['Location']


def test_redirect_target_is_set_in_one_place(client, monkeypatch):
    monkeypatch.setattr(content, 'STICKER_TARGET', '/somewhere-else')
    response = client.get('/s/bansko-lift-1')
    assert response.status_code == 302
    assert location(response) == '/somewhere-else'


def rows(app):
    from app.models.sticker_scan import StickerScan
    return {(r.code, r.day): r.count for r in StickerScan.query.all()}


def today():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).date()


def test_count_one_per_visit_per_code_per_day(app, client):
    for _ in range(3):
        client.get('/s/bansko-lift-1')
    client.get('/s/never-printed')
    assert rows(app) == {('bansko-lift-1', today()): 3, ('never-printed', today()): 1}


def test_count_new_day_starts_a_new_row(app, client):
    from datetime import timedelta
    from app.models.sticker_scan import StickerScan
    yesterday = today() - timedelta(days=1)
    StickerScan.record('bansko-lift-1', day=yesterday)
    client.get('/s/bansko-lift-1')
    assert rows(app) == {('bansko-lift-1', yesterday): 1, ('bansko-lift-1', today()): 1}


def test_count_bad_codes_go_under_other(app, client):
    for path in ['/s/bad_code!', '/s/' + 'y' * 33, '/s/a/b', '/s/']:
        client.get(path)
    assert rows(app) == {('other', today()): 4}


def test_count_stores_nothing_about_the_visitor(app, client):
    from app.models.sticker_scan import StickerScan
    assert {c.name for c in StickerScan.__table__.columns} == {'id', 'code', 'day', 'count'}
    response = client.get('/s/bansko-lift-1?utm_source=sticker&ref=me',
                          headers={'User-Agent': 'TrackMe/1.0', 'X-Forwarded-For': '203.0.113.9'},
                          environ_base={'REMOTE_ADDR': '198.51.100.7'})
    assert 'Set-Cookie' not in response.headers
    stored = [(r.id, r.code, r.day, r.count) for r in StickerScan.query.all()]
    text = repr(stored)
    for leak in ['TrackMe', '203.0.113.9', '198.51.100.7', 'utm_source', 'ref=me']:
        assert leak not in text
    assert [(code, count) for _, code, _, count in stored] == [('bansko-lift-1', 1)]


def test_count_failure_still_redirects(app, client, monkeypatch):
    from app.models.sticker_scan import StickerScan

    def broken(*args, **kwargs):
        raise RuntimeError('database down')
    monkeypatch.setattr(StickerScan, 'record', broken)
    response = client.get('/s/bansko-lift-1')
    assert response.status_code == 302
    assert location(response) == content.STICKER_TARGET
