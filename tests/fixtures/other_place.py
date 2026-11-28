"""A second data file for the journey engine test (GAPS.md G-10).

Four made-up stops at a made-up place. Nothing here is real: it exists only to
prove the journey template takes its stops from the data it is handed. The
clip slots reuse the existing stand-in film so no new media is needed.
"""

FILM = 'experience/media/bansko-descent-720-v3.mp4'
POSTER = 'experience/media/bansko-journey-poster.webp'


def _clip(start, end):
    return {'src': FILM, 'mobile_src': FILM, 'poster': POSTER,
            'start': start, 'end': end, 'standin': True}


STOPS = [
    {'id': 'harbour', 'title': 'Morning in Valtreno.',
     'lines': ['The lake is still. The boards are out.'], 'map_label': 'Harbour',
     'clip': _clip(0.0, 2.0)},
    {'id': 'chairlift', 'title': 'Up the Korvall chair.',
     'lines': ['Ten quiet minutes above the trees.'], 'map_label': 'Chairlift',
     'clip': _clip(2.0, 4.0)},
    {'id': 'ridge', 'title': 'Along the Esker ridge.',
     'lines': ['Wide open and all yours.'], 'map_label': 'Ridge',
     'clip': _clip(4.0, 7.5)},
    {'id': 'square', 'title': 'Back in the square.',
     'lines': ['Hot drinks and the first cut.'], 'map_label': 'Square',
     'clip': _clip(7.5, 9.0)},
]
