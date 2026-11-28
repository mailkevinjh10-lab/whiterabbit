"""Sticker admin page /admin/stickers (GAPS.md G-09): staff only, totals per code, last 30 days and all time."""
from datetime import datetime, timedelta, timezone


from app import db
from app.models.sticker_scan import StickerScan
from app.models.user import User


def login(client, user):
    from flask import g
    g.pop('_login_user', None)
    with client.session_transaction() as session:
        session['_user_id'] = str(user.id)
        session['_fresh'] = True


def today():
    return datetime.now(timezone.utc).date()


def make_user(email, is_admin):
    user = User(email=email, name='Person', is_admin=is_admin)
    user.set_password('a-long-test-password')
    db.session.add(user)
    db.session.commit()
    return user


def test_signed_out_visitor_is_sent_to_login(client):
    response = client.get('/admin/stickers')
    assert response.status_code == 302
    assert '/auth/login' in response.headers['Location']


def test_non_staff_account_cannot_see_totals(app, client):
    StickerScan.record('bansko-lift-1')
    login(client, make_user('rider@example.com', False))
    response = client.get('/admin/stickers')
    assert response.status_code == 302
    assert b'bansko-lift-1' not in response.data


def test_staff_sees_totals_per_code_for_30_days_and_all_time(app, client):
    old = today() - timedelta(days=45)
    for _ in range(3):
        StickerScan.record('bansko-lift-1')
    StickerScan.record('bansko-lift-1', day=today() - timedelta(days=29))
    StickerScan.record('bansko-lift-1', day=old)
    StickerScan.record('bansko-lift-1', day=old)
    StickerScan.record('cafe-door', day=old)
    StickerScan.record('other')
    login(client, make_user('staff@example.com', True))
    response = client.get('/admin/stickers')
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert '<td>bansko-lift-1</td><td>4</td><td>6</td>' in html
    assert '<td>cafe-door</td><td>0</td><td>1</td>' in html
    assert '<td>other</td><td>1</td><td>1</td>' in html
    assert html.index('bansko-lift-1') < html.index('cafe-door')


def test_staff_page_with_no_scans_says_so(app, client):
    login(client, make_user('staff@example.com', True))
    response = client.get('/admin/stickers')
    assert response.status_code == 200
    assert 'No sticker scans yet.' in response.get_data(as_text=True)
