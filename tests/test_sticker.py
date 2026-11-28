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
