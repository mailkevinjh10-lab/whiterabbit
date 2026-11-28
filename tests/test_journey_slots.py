"""Every journey clip slot is a real stand-in range (GAPS.md G-05)."""
import struct
from pathlib import Path

from app.experience.content import EXPERIENCE

STATIC = Path(__file__).resolve().parents[1] / 'app' / 'static'
MEDIA = STATIC / 'experience' / 'media'
ALLOWED_FILMS = {
    'experience/media/bansko-descent-720-v3.mp4',
    'experience/media/bansko-descent-540-v3.mp4',
    'experience/media/bansko-journey-v2.mp4',
}


def stops():
    return EXPERIENCE['journey']['stops']


def static_file(rel):
    path = (STATIC / rel).resolve()
    assert STATIC.resolve() in path.parents, rel
    return path


def mp4_seconds(path):
    """Duration from the MP4 movie header (mvhd), stdlib only."""
    data = path.read_bytes()
    at = data.find(b'mvhd')
    assert at > 0, path
    version = data[at + 4]
    if version == 1:
        scale, length = struct.unpack('>IQ', data[at + 24:at + 36])
    else:
        scale, length = struct.unpack('>II', data[at + 16:at + 24])
    return length / scale


def test_every_slot_file_exists_under_static():
    for stop in stops():
        clip = stop['clip']
        for key in ('src', 'mobile_src', 'poster'):
            assert static_file(clip[key]).is_file(), (stop['id'], key, clip[key])


def test_every_slot_is_marked_standin():
    assert all(stop['clip']['standin'] is True for stop in stops())


def test_stand_ins_use_only_the_existing_films():
    for stop in stops():
        clip = stop['clip']
        assert clip['src'] in ALLOWED_FILMS, stop['id']
        assert clip['mobile_src'] in ALLOWED_FILMS, stop['id']
        assert clip['poster'].endswith('.webp'), stop['id']


def test_start_is_below_end_and_inside_the_film():
    for stop in stops():
        clip = stop['clip']
        assert 0 <= clip['start'] < clip['end'], stop['id']
        for key in ('src', 'mobile_src'):
            length = mp4_seconds(static_file(clip[key]))
            assert clip['end'] <= length, (stop['id'], key, clip['end'], length)


def test_no_new_video_files_in_media():
    films = {p.name for p in MEDIA.rglob('*') if p.suffix.lower() in {'.mp4', '.webm', '.mov'}}
    assert films == {Path(f).name for f in ALLOWED_FILMS}
