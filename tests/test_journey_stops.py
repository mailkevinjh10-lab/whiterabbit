"""The seven journey stops of GAPS.md G-03, in order, with every field."""
from app.experience.content import EXPERIENCE

EXPECTED = [
    ('arriving', 'Arriving'),
    ('gear', 'Gear'),
    ('ride-up', 'The ride up'),
    ('top', 'The top'),
    ('run', 'The run'),
    ('back-in-town', 'Back in town'),
    ('book', 'Book'),
]
CARDS = [
    ('Morning in Bansko.', 'The mountain is waiting. So are we.'),
    ('Boots on.', 'You sort your kit. We bring the cameras.'),
    ('Up through the pines.', 'Time to plan your first run.'),
    ('The whole mountain opens up.', 'Pick your line. We follow.'),
    ('This is the part we film.', 'Follow-cam right behind you.'),
    ('Back in Bansko.', 'Your day, cut into a film you keep.'),
    ('Book your session', 'You ride. We make it unforgettable.'),
]
STOP_FIELDS = {'id', 'title', 'lines', 'map_label', 'clip'}
CLIP_FIELDS = {'src', 'mobile_src', 'poster', 'start', 'end', 'standin'}


def stops():
    return EXPERIENCE['journey']['stops']


def test_exactly_seven_stops_in_order():
    assert [(s['id'], s['map_label']) for s in stops()] == EXPECTED


def test_every_stop_has_every_field():
    for stop in stops():
        assert STOP_FIELDS <= set(stop), stop['id']
        assert isinstance(stop['title'], str) and stop['title'].strip(), stop['id']
        assert isinstance(stop['lines'], list) and stop['lines'], stop['id']
        assert all(isinstance(line, str) and line.strip() for line in stop['lines']), stop['id']
        assert CLIP_FIELDS <= set(stop['clip']), stop['id']
        clip = stop['clip']
        for key in ('src', 'mobile_src', 'poster'):
            assert isinstance(clip[key], str) and clip[key], (stop['id'], key)
        assert isinstance(clip['start'], (int, float)), stop['id']
        assert isinstance(clip['end'], (int, float)), stop['id']
        assert isinstance(clip['standin'], bool), stop['id']


def test_card_wording_matches_gaps_g04():
    assert [(s['title'], s['lines'][0]) for s in stops()] == CARDS
    assert stops()[-1]['button'] == 'See packages'


def test_stop_ids_are_unique():
    ids = [s['id'] for s in stops()]
    assert len(ids) == len(set(ids))


def test_run_stop_has_the_longest_clip():
    lengths = {s['id']: s['clip']['end'] - s['clip']['start'] for s in stops()}
    assert max(lengths, key=lengths.get) == 'run'
