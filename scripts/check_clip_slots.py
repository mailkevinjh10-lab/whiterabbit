"""List every journey clip slot as stand-in or real, with its file sizes.

Exits 0 only when every slot file exists under app/static and is under the
size limit of GAPS.md G-05: 4 MB per film, 250 KB per WebP poster.
Run from any folder:
    python scripts/check_clip_slots.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.experience.content import EXPERIENCE  # noqa: E402

STATIC = ROOT / 'app' / 'static'
MB = 1024 * 1024
LIMITS = {'src': 4 * MB, 'mobile_src': 4 * MB, 'poster': 250 * 1024}


def human(size):
    if size >= MB:
        return f'{size / MB:.2f} MB'
    return f'{size / 1024:.0f} KB'


def check_file(rel, limit):
    """Return (line, ok) for one slot file."""
    path = (STATIC / rel).resolve()
    if STATIC.resolve() not in path.parents:
        return f'{rel}: OUTSIDE app/static', False
    if not path.is_file():
        return f'{rel}: MISSING', False
    size = path.stat().st_size
    if size >= limit:
        return f'{rel}: {human(size)} TOO BIG (limit {human(limit)})', False
    return f'{rel}: {human(size)}', True


def main():
    stops = EXPERIENCE['journey']['stops']
    problems = 0
    for number, stop in enumerate(stops, start=1):
        clip = stop.get('clip') or {}
        kind = 'stand-in' if clip.get('standin') else 'real'
        print(f"Stop {number} {stop.get('id')}: {kind} "
              f"({clip.get('start')}s to {clip.get('end')}s)")
        for key, limit in LIMITS.items():
            rel = clip.get(key)
            if not rel:
                print(f'  {key}: NOT SET')
                problems += 1
                continue
            line, ok = check_file(rel, limit)
            print(f'  {key}: {line}')
            problems += 0 if ok else 1
    real = sum(1 for s in stops if not (s.get('clip') or {}).get('standin'))
    print(f'{len(stops)} slots: {len(stops) - real} stand-in, {real} real, '
          f'{problems} problem(s)')
    return 0 if problems == 0 and stops else 1


if __name__ == '__main__':
    sys.exit(main())
