# Add your footage to Momentum Clips

Copy files into **app/static/experience/media/** and edit **app/experience/content.py**. Packages, prices, film titles and testimonials continue to come from the existing admin. No JavaScript build is required.

## Replace a stop clip

The homepage journey has seven stops (Arriving, Gear, The ride up, The top,
The run, Back in town, Book). Each stop plays its own clip. Today every clip
is a stand-in: a few seconds cut from the Bansko descent film. You can swap
them one at a time, in any order. Make each clip from
[shot-list.md](shot-list.md), which gives every stop's file names.

**1. Put three files in `app/static/experience/media/stops/`.** Create the
folder the first time. For stop 5 (The run) the files are:

- `stop-5-run-720.mp4`: wide, 1280x720
- `stop-5-run-upright.mp4`: upright, 720x1280 (phones get this one)
- `stop-5-run.webp`: the poster, the first frame of the clip

Both films: H.264 MP4, no sound, under 4 MB each (the current Flask hosting
limit). Poster: WebP under 250 KB. Use the exact names from the shot list.
To replace a clip that is already real, overwrite its three files with the
same names.

**2. Change one line in `app/experience/content.py`.** Find the stop by its
`'id'` in the `'stops'` list. Its `'clip': {...}` entry is the stand-in.
Replace that whole entry with this one line, using your clip's length in
seconds for `end`:

```python
'clip': {'src': 'experience/media/stops/stop-5-run-720.mp4', 'mobile_src': 'experience/media/stops/stop-5-run-upright.mp4', 'poster': 'experience/media/stops/stop-5-run.webp', 'start': 0, 'end': 6.0, 'standin': False}},
```

Keep the closing `}},` at the end of the line: the first `}` closes the clip,
the second closes the stop. Leave the stop's `title`, `lines`, `map_label`
and (for stop 7) `button` alone. A real clip always has `start` 0, `end`
equal to its length, and `standin` False. The page plays from `start` to
`end` as the visitor scrolls through that stop, so an `end` longer than the
clip leaves the last part of the scroll frozen.

**3. Bump `VERSION`** at the top of the same file (for example
`'bansko-texture-1'` to `'bansko-stops-1'`), so browsers fetch the new files
instead of an old copy.

**4. Check it.** Run
`C:/Users/Dan/dan_file/white-rabbit/.venv/Scripts/python.exe scripts/check_clip_slots.py`.
It lists every stop as stand-in or real with its file sizes, and fails if a
file is missing or too big. Then open the homepage on a laptop and a phone
and scroll through the stop.

Visitors never see a "stand-in" label, so the page looks the same whether a
stop is real or not. `tests/test_journey_slots.py` checks this run's
stand-ins only (every slot `standin` True, cut from the existing films). Once
the first real clip is in, update those two tests to allow real slots from
`media/stops/` instead of deleting the file.

To undo a swap, put the old stand-in entry back (it is in git history) and
bump `VERSION` again.

## Add a film and poster

The floating collection starts with five labelled moments from the supplied **Generated concept film**. Each has an extracted portrait poster and a start time in `films.moments`. They are chapters of one film, not five client projects. Featured database films with a supplied poster or local media join this collection once. Unillustrated database records remain on the existing gallery page, where temporary images are labelled **Concept artwork / preview pending**.

For the first database film, change `ring.cards[0].media`:

```python
{'type': 'video', 'src': 'experience/media/first-run.mp4',
 'poster': 'experience/media/first-run.webp'}
```

Use portrait 720×1280 H.264 MP4 and a matching WebP poster. Keep files under 4 MB with current Flask hosting. The poster appears on the card; the film plays with controls only when selected. Concept cards start at their configured moment and continue to the end; player controls can replay the complete film. Without local video, an existing database YouTube ID opens its player after a click. Check that the ID is a real, playable business film before publishing; seeded IDs are not proof of client work.

## Change a card image

For a poster retaining the database film destination:

```python
{'type': 'image', 'src': 'experience/media/first-run.webp'}
```

A portrait WebP around 720×1080 and under 250 KB works well. Genuine custom database thumbnails are also used. Titles/tags stay in the database. The current homepage uses featured database entries; the old manual twelve-slot ring belongs to the recoverable procedural implementation.

## Replace the journey

Set `journey.src`, `mobile_src`, `poster` and `town_poster` to new static-relative filenames. Edit its cues for timing and framing for crop. See [video-journey.md](video-journey.md). A sharper original would improve full-screen desktop quality more than upscaling the current 720p source.

## Retained model slot

The procedural rider is retained for recovery and is not loaded by the filmed journey. Its replacement contract remains:

```python
'rider': {'type': 'model', 'src': 'experience/media/rider.glb',
          'scale': 1.0, 'height': 2.5, 'animation': 'Ride',
          'board_node': 'Snowboard', 'poses': None}
```

Use GLB under 3 MB, Y-up, metres, facing +Z, embedded textures, in-place animation. Changing this slot does not add a 3D rider over the film.

Increase VERSION after content changes, deploy a preview, and check actual cards/playback on desktop and phone. Keep original footage elsewhere; this folder contains web exports.
