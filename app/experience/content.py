"""The owner's single content manifest. Paths are relative to Flask static/.

Drop files in static/experience/media/, then replace the relevant src=None.
Database package/video/testimonial copy stays managed by the existing admin.
"""
from copy import deepcopy

VERSION = 'bansko-texture-1'

# Where every printed sticker link (/s/<code>) sends people. Change it here only.
STICKER_TARGET = '/'
EXPERIENCE = {
    'journey': {
        'mode': 'video',  # 'procedural' restores the previous terrain/rider engine.
        'src': 'experience/media/bansko-descent-720-v3.mp4',
        'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
        'poster': 'experience/media/bansko-journey-poster.webp',
        'town_poster': 'experience/media/bansko-town-poster.webp',
        'fps': 24,
        # Progress spans hero top to town arrival, independently of later content.
        # Hold the opening through the first quarter of that scroll distance.
        'cues': [[0, 0], [.25, 0], [.42, .15], [.80, .72], [1, .995], [1.1, .995]],
        # object-position X percentages; source rider stays near the centre.
        'framing': [[0, 52], [.277, 57], [.61, 50], [.75, 53], [1, 58]],
        # The seven stops (GAPS.md G-03, wording G-04). Each clip slot is a
        # stand-in time range of the 9.04 s descent film (G-05): open slope
        # 0-2.4 s, pines 2.4-6.8 s, lift 6.8 s, town 7.6 s to the end. Stop 1
        # opens on the town; stop 5 has the longest range. A real clip later is
        # its own file with start 0, end its length and standin False.
        'stops': [
            {'id': 'arriving', 'title': 'Morning in Bansko.',
             'lines': ['The mountain is waiting. So are we.'], 'map_label': 'Arriving',
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/bansko-town-poster.webp',
                      'start': 7.6, 'end': 8.6, 'standin': True}},
            {'id': 'gear', 'title': 'Boots on.',
             'lines': ['You sort your kit. We bring the cameras.'], 'map_label': 'Gear',
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/moments/moment-1.webp',
                      'start': 0.0, 'end': 1.2, 'standin': True}},
            {'id': 'ride-up', 'title': 'Up through the pines.',
             'lines': ['Time to plan your first run.'], 'map_label': 'The ride up',
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/moments/moment-2.webp',
                      'start': 2.4, 'end': 4.0, 'standin': True}},
            {'id': 'top', 'title': 'The whole mountain opens up.',
             'lines': ['Pick your line. We follow.'], 'map_label': 'The top',
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/moments/moment-4.webp',
                      'start': 6.8, 'end': 7.6, 'standin': True}},
            {'id': 'run', 'title': 'This is the part we film.',
             'lines': ['Follow-cam right behind you.'], 'map_label': 'The run',
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/moments/moment-3.webp',
                      'start': 4.0, 'end': 6.8, 'standin': True}},
            {'id': 'back-in-town', 'title': 'Back in Bansko.',
             'lines': ['Your day, cut into a film you keep.'], 'map_label': 'Back in town',
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/moments/moment-5.webp',
                      'start': 8.0, 'end': 8.98, 'standin': True}},
            {'id': 'book', 'title': 'Book your session',
             'lines': ['You ride. We make it unforgettable.'], 'map_label': 'Book',
             'button': 'See packages', 'packages': True,
             'clip': {'src': 'experience/media/bansko-descent-720-v3.mp4',
                      'mobile_src': 'experience/media/bansko-descent-540-v3.mp4',
                      'poster': 'experience/media/bansko-journey-poster.webp',
                      'start': 1.2, 'end': 2.4, 'standin': True}},
        ],
    },
    'hero': {
        'headline': 'We film your best run.',
        'subline': 'Snowboard video production in Bansko.',
        'button': 'Book your session',
        'message_button': 'Message us',
        'background_video': {'type': 'video', 'src': None, 'poster': None},
    },
    'rider': {'type': 'model', 'src': None, 'scale': 1.0, 'animation': None,
              'height': 2.5, 'board_node': 'Snowboard', 'poses': None},
    'beats': [
        {'label': '4K follow-cam', 'media': {'type': 'video', 'src': None}},
        {'label': 'Drone shots', 'media': {'type': 'video', 'src': None}},
        {'label': 'Edited the same day', 'media': {'type': 'image', 'src': None}},
    ],
    'ring': {
        'title': 'Recent edits', 'source': 'videos', 'count': 12,
        'cards': [{'title': f'Your next great run / {i:02}',
                   'tags': 'Bansko / Snowboard films',
                   'media': {'type': 'video', 'src': None}, 'link': None}
                  for i in range(1, 13)],
    },
    'gates': {'title': 'Find your line.', 'media': [
        {'type': 'image', 'src': f'experience/media/moments/moment-{i}.webp'} for i in (1, 3, 5)]},
    'portal': {'title': 'A run worth reliving.', 'media': {'type': 'image', 'src': None}},
    'finale': {'headline': 'Book your session', 'button': 'See packages',
               'subline': 'You ride. We make it unforgettable.'},
    'arrival': {'headline': 'Back in Bansko.', 'subline': 'The run ends. The feeling stays.'},
    'films': {'title': 'Feel every turn.', 'subline': 'One alpine concept. Five moments to step into.',
              'note': 'Explore moments from our generated concept film. Client films join the collection as footage is added.',
              'concept': {'title': 'From mountain to town', 'label': 'Generated concept film',
                          'poster': 'experience/media/bansko-journey-poster.webp',
                          'src': 'experience/media/bansko-descent-720-v3.mp4'},
              'moments': [
                  {'title': 'The open line', 'start': 0, 'poster': 'experience/media/moments/moment-1.webp'},
                  {'title': 'Into the pines', 'start': 2.4, 'poster': 'experience/media/moments/moment-2.webp'},
                  {'title': 'Follow the feeling', 'start': 4.7, 'poster': 'experience/media/moments/moment-3.webp'},
                  {'title': 'Above it all', 'start': 6.8, 'poster': 'experience/media/moments/moment-4.webp'},
                  {'title': 'After the last turn', 'start': 8, 'poster': 'experience/media/moments/moment-5.webp'},
              ],
              'missing_poster_label': 'Film preview unavailable'},
    'labels': {'location': 'Bansko, Bulgaria', 'range': 'Pirin mountains',
               'scroll': 'Scroll to drop in', 'drop': 'Leave a little more than tracks.',
               'loading': 'Finding your line', 'placeholder': 'Footage slot',
               'empty_package': 'Package coming soon', 'empty_package_note': 'Something worth waiting for.',
               'empty_review': 'Your story starts on the mountain.',
               'collection_caption': 'A few seconds. A whole feeling.'},
    'chapters': ['The opening', 'The journey', 'The films', 'Your session', 'Book your session'],
}


def build_experience(videos, packages, gallery_url, package_url):
    """Copy before resolving DB content so requests never mutate the manifest."""
    data = deepcopy(EXPERIENCE)
    cards = data['ring']['cards']
    count = max(8, min(12, int(data['ring']['count'])))
    data['ring']['count'] = count
    resolved = []
    for i in range(count):
        card = deepcopy(cards[i] if i < len(cards) else cards[i % len(cards)])
        if data['ring']['source'] == 'videos' and videos:
            video = videos[i % len(videos)]
            card['title'] = video.title
            card['tags'] = ' / '.join(filter(None, [video.location_tag, video.style_tag, video.rider_level]))
            card['link'] = card.get('link') or (f'https://www.youtube.com/watch?v={video.youtube_id}' if video.youtube_id else gallery_url)
        card['link'] = card.get('link') or gallery_url
        card['placeholder'] = f'experience/placeholders/ring-{i+1:02}.webp'
        resolved.append(card)
    data['ring']['cards'] = resolved
    # A supplied concept film is labelled honestly; DB entries are never duplicated
    # to pad a carousel. Seeded YouTube artwork is not presented as client imagery.
    concept = data['films']['concept']
    films = [dict(title=m['title'], tags=f"Generated concept film / {m['start']:04.1f}s",
                  poster=m['poster'], src=concept['src'], start=m['start'], youtube_id=None,
                  link=gallery_url, concept=True, fallback=concept['poster'], missing=False)
             for m in data['films']['moments']]
    for i, video in enumerate(videos):
        override = cards[i % len(cards)].get('media', {})
        poster = override.get('poster') or (override.get('src') if override.get('type') == 'image' else None)
        custom = video.thumbnail_url
        if not poster and custom and 'img.youtube.com' not in custom:
            poster = custom
        # Keep unillustrated/seeded entries on the existing gallery page, rather
        # than dressing them with unrelated imagery and implying client work.
        if not poster and not override.get('src'):
            continue
        fallback = 'images/hero_2.jpg' if i % 2 else 'images/hero_1.jpg'
        films.append(dict(title=video.title, tags=' / '.join(filter(None,[video.location_tag,video.style_tag])),
                          poster=poster or fallback, fallback=fallback, missing=not bool(poster),
                          src=override.get('src') if override.get('type') == 'video' else None,
                          youtube_id=video.youtube_id, link=f'{gallery_url}/{video.id}', concept=False))
    data['films']['cards'] = films
    data['packages'] = [dict(name=p.name, price=float(p.price), duration=p.duration,
                            features=p.to_dict()['features'][:3], link=package_url(p.id)) for p in packages]
    return data
