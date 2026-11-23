# Build prompt: Momentum Clips "Bansko descent" scroll experience

> Paste everything below the line into Maestro as one task. It is written to be
> run start to finish by one agent (or an orchestrator with sub-agents) without
> asking questions. Every decision it needs is made here; where something is
> left to the builder, it says so.

---

## 0. Your job, in one paragraph

Rebuild the **homepage** of the Momentum Clips website as a full-screen,
scroll-driven 3D experience: as the visitor scrolls, the camera rides a
snowboard line down a real 3D model of the Bansko ski mountain (Pirin range,
Bulgaria), past a glowing ring of video "cards", past the three packages, and
into the town at the bottom where the "Book your session" call to action
waits. **Today's goal is the engine, not the finish**: the 3D terrain, the
camera path, the scroll choreography, the card ring, the transitions and the
performance work. All real content (footage, photos, a 3D rider model, final
copy) gets added later, so every visual that will become real content must be
a **named, swappable content slot** fed by one config file, showing a clean
placeholder today. When the owner drops in real files later and edits that one
config, the site must be finished with no code changes. Work until every item
in section 12 passes. Do not stop to ask; if something is blocked, take the
documented fallback, record it, and keep going.

## 1. The business and the brief

- **Momentum Clips** is a snowboard video production business in **Bansko,
  Bulgaria**: riders book a session, a filmer follows them on the mountain
  (handheld 4K and drone), and they get an edited highlight video. Packages
  are bought on the site, followed by a waiver and a Calendly booking step.
- The owner wants the site redone **before the ski season starts**. It
  should feel like a premium, award-site experience, not a template.
- **Reference sites (inspiration only; never copy their code, assets, text or
  branding):**
  1. https://emotion-agency.com/projects: the favourite. Projects are a
     **curved ring of glowing cards** inside a dark, reflective 3D room; scroll
     rotates the ring; cards have a soft purple rim glow and a mirror-like
     reflection on the floor; a minimal pill-shaped nav sits bottom centre; a
     progress scrubber ("01 to 16") shows position.
  2. https://www.esrbespoke.au/: **cinematic full-bleed video**, very large
     confident headline type, almost no chrome, small uppercase labels.
  3. https://ascension.pegassi.be/: dark, moody, **scroll zooms you through
     an image/portal** into the next scene.
- The owner's words: "a snowboarding animation of Bansko" combined with the
  Emotion ring, built now with placeholders, content combined later.

## 2. Where the code is and what it is

- Repo: `C:\Users\Dan\dan_file\white-rabbit` (GitHub `pac-dan/whiterabbit`).
  Work on branch **`vercel-port`**.
- **Step 0:** `vercel-port` has uncommitted work from the Vercel port (Socket.IO,
  Redis and eventlet removed, Vercel config added). Run `git status`; if those
  changes are uncommitted, commit them as one commit
  (`vercel port: drop Socket.IO/Redis/eventlet, add Vercel config`) **before**
  starting. Then make a new branch **`bansko-experience`** from it and do all of
  this work there in small commits.
- Stack: **Python 3.12, Flask 3.1, Jinja templates, SQLAlchemy**, Tailwind via
  the CDN script in `app/templates/base.html`, plain JS files in
  `app/static/js/`, one stylesheet `app/static/css/style.css`. **There is no
  JS build step and there must not be one**: no npm build, no bundler, no
  React. Vercel runs the Flask app as a Python function (`wsgi.py` exposes
  `app`); there is no Node build on deploy.
- Local setup (already done on this machine; redo if missing):
  ```bash
  cd /c/Users/Dan/dan_file/white-rabbit
  python -m venv .venv
  ./.venv/Scripts/python.exe -m pip install -r requirements.txt
  ```
- Run locally (development config, SQLite, no HTTPS enforcement):
  ```bash
  cd /c/Users/Dan/dan_file/white-rabbit
  FLASK_ENV=development ./.venv/Scripts/python.exe -m flask --app wsgi:app run --host 127.0.0.1 --port 5000
  ```
  Sample data is already in the local SQLite DB (3 packages, 6 videos, 3
  testimonials). If the DB is empty, seed it:
  ```bash
  FLASK_ENV=development ./.venv/Scripts/python.exe -c "import runpy; ns=runpy.run_path('app.py', run_name='seed'); ctx=ns['app'].app_context(); ctx.push(); ns['seed_db'].callback.__wrapped__()"
  ```
- Homepage: route `main.index` in `app/routes/main.py` renders
  `app/templates/index.html` with `packages` (3 featured, model
  `app/models/package.py`: `name, description, price, duration, features,
  thumbnail_url, ...`), `videos` (6 featured, model `app/models/video.py`:
  `title, youtube_id, thumbnail_url, location_tag, style_tag, rider_level`),
  `testimonials`, `average_rating`. Existing homepage sections: hero, "Why
  choose Momentum Clips", "Book your session" (packages), "Featured videos",
  FAQ.
- `base.html` provides blocks `title`, `content`, `extra_js` and the site nav
  and footer. Brand today: cyan `#00D4FF`, violet `#8B5CF6`, dark navy
  backgrounds, fonts Orbitron (display), Montserrat (headings), Inter (body),
  logo `app/static/images/logo.png`, hero photos
  `app/static/images/hero_1.jpg` and `hero_2.jpg`.
- Tests: `./.venv/Scripts/python.exe -m pytest -q tests`. **4 tests already
  fail on `main` and on `vercel-port`** (`test_create_package`,
  `test_register_page`, `test_booking_index`, `test_new_booking_requires_auth`);
  they test pages that no longer exist. Don't count them against you, and
  don't let the count of failures grow.

### Constraints you must respect

1. **Content Security Policy.** In production, Flask-Talisman (in
   `app/__init__.py`) sets a CSP with a **script nonce**. When a nonce is
   present, browsers **ignore `'unsafe-inline'`**, so **no inline `<script>`
   blocks, no inline event handlers (`onclick=`), no import maps, no
   `eval`/`new Function`**. All JS goes in files under `app/static/`, loaded
   with `<script type="module" src="...">`. Pass data from Jinja to JS through
   `data-*` attributes or a `<script type="application/json">` block (JSON
   script blocks are not executed and are allowed), then read it with
   `JSON.parse(el.textContent)`.
2. **No CDN for the new libraries.** Vendor them into
   `app/static/vendor/` (download once, commit the files, record the version
   and source URL in `app/static/vendor/VERSIONS.md`). Because there is no
   import map, **every import must be a relative path** (`./vendor/three.module.min.js`),
   never a bare specifier like `'three'`. If you vendor a three.js addon
   (e.g. `GLTFLoader.js`), rewrite its `from 'three'` import to the relative
   vendored path and note the edit in `VERSIONS.md`.
3. **Pinned versions** (exact, from jsDelivr):
   - three.js **0.170.0**: `https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js`
     and `three.core.min.js` if that build imports it (check the file's
     imports and vendor whatever it pulls in); addons from
     `https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/...`
     (`loaders/GLTFLoader.js`, `utils/BufferGeometryUtils.js` if GLTFLoader
     needs it, `loaders/DRACOLoader.js` is **not** needed).
   - GSAP **3.12.5** ESM: `https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js`
     won't work as ESM, so use the ESM files from `https://cdn.jsdelivr.net/npm/gsap@3.12.5/`
     (`index.js` / `ScrollTrigger.js` and their relative deps), **or** skip
     GSAP and drive everything from one scroll-progress number (allowed and
     simpler; see 5.3). Your call; record it.
   - Lenis smooth scroll **1.1.13** ESM: `https://cdn.jsdelivr.net/npm/lenis@1.1.13/dist/lenis.mjs`
     (+ `lenis.css`).
4. **Mobile first.** Must work and look intentional at **375×812**. Test on
   it every time you test desktop (1440×900).
5. **Vercel.** The site must still deploy with the command in section 11.
   Static files are served by Flask through the Python function, so keep
   the total new payload lean (budget in section 9) and give vendor and
   experience assets long cache headers (section 9).
6. **Don't break the rest of the site.** Packages, gallery, booking, waiver,
   payment, admin and all other pages keep working and keep their current
   look. Only the homepage changes, plus a small shared nav/footer polish
   only if needed for the homepage to feel coherent.
7. **No copied assets.** Everything visual today is generated in code or is
   the owner's existing images. The terrain comes from open elevation data
   (section 4) with attribution.

## 3. The experience, scene by scene

The page is a **tall scroll track** (about 7 to 9 viewport heights on desktop,
a bit less on mobile) with a **fixed full-screen WebGL canvas** behind a layer
of real HTML text. Scroll position (0 to 1) drives everything. Smooth it with
Lenis. Each chapter has its own HTML `<section>` containing its real copy, so
the page is readable, indexable and accessible even with WebGL off.

| # | Chapter | Scroll | What the camera / scene does | HTML overlay |
|---|---------|--------|------------------------------|--------------|
| 1 | **Summit** | 0.00 to 0.12 | Opens high above the Pirin ridge at blue-hour dusk, slow drift through a thin cloud layer, peaks (Vihren, Todorka) catching last light. Logo/wordmark resolves out of the snow haze. | Big headline: "We film your best run." Subline: "Snowboard video production in Bansko." Small scroll cue. |
| 2 | **Drop in** | 0.12 to 0.30 | Camera pitches down and **drops onto the run**, following a smooth spline down a real-feeling line on the Bansko ski area. A **rider slot** (placeholder low-poly snowboarder) carves ahead with a snow-spray particle trail; camera chases like a follow-cam drone. | Three short beats fade in and out: "4K follow-cam", "Drone shots", "Edited the same day" (placeholder copy in config). |
| 3 | **The ring** | 0.30 to 0.55 | The run opens onto a flat shelf where a **ring of 8 to 12 glowing portrait cards** stands in the snow (the Emotion idea, re-themed as ice/glass panels with a cyan to violet rim glow and a soft reflection on a glossy compacted-snow floor). Scrolling **rotates the ring** past the camera; the front card is largest and brightest. Each card is a **video slot**. A small counter shows "01 / 12". Hover/tap on the front card lifts it and shows its title; click opens the existing gallery page (or the YouTube video if `youtube_id` exists). | Section title "Recent edits" + the active card's title/tags. |
| 4 | **Packages** | 0.55 to 0.75 | Camera continues down past **three tall gates/monoliths** planted on the slope, one per package, lit like slalom gates; each gate face is an **image slot**. As each gate passes centre, its package details slide in. | The 3 packages from the DB: name, price, duration, 2 to 3 features, "Choose" button linking to the existing package detail page. Real data, not placeholder. |
| 5 | **Portal** | 0.75 to 0.88 | The Ascension move: camera rushes into a **portal** (a lit tunnel of snow/light, or the last card scaling up to fill the screen) which transitions to the final scene. Brief and punchy. | Testimonial quote (one, from the DB) with rating. |
| 6 | **Bansko at night** | 0.88 to 1.00 | Camera settles at the base: the town's lights glowing in the valley, snow falling, the mountain silhouetted behind. Calm. | Big CTA: "Book your session", a button to the existing packages/booking flow, contact/social links. Then the normal site footer. |

Choreography rules:
- One continuous camera path for the whole page (a `CatmullRomCurve3` for
  position plus a second curve or per-chapter targets for look-at), so it
  never cuts except at the deliberate portal.
- Scrolling backwards plays everything backwards correctly (pure function of
  progress, no one-shot timelines that break on reverse).
- **Scroll snapping:** none. Free scroll with Lenis smoothing.
- A thin **progress rail** (right edge on desktop, bottom on mobile) with
  6 chapter ticks; clicking a tick scrolls smoothly to that chapter.
- The existing top nav stays, restyled transparent over the canvas with a
  blur background once scrolled; keep the Book Now button prominent.

## 4. The Bansko terrain (real elevation data)

Build the mountain from real elevation so it reads as Bansko to locals.

- **Area:** the Bansko ski area and the town below it, Pirin range,
  Bulgaria. Use a bounding box of about **lat 41.75 to 41.85 N, lon 23.38 to
  23.51 E**. **Self-check:** the highest point in the box should be about
  **2,900 m** (Vihren, ~41.767 N 23.399 E) and the lowest about **900 m**
  (Bansko town, ~41.838 N 23.488 E). If your numbers are far off, your tile
  maths is wrong. Fix it before moving on.
- **Source:** AWS Open Data "Terrain Tiles" in **Terrarium** format, public,
  no key: `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`,
  decode `elevation_m = (R * 256 + G + B / 256) - 32768`. Use zoom **12 or 13**,
  fetch the covering tiles, stitch, crop to the box.
- **Attribution is required.** Read
  https://github.com/tilezen/joerd/blob/master/docs/attribution.md and add the
  required credit line in small type in the homepage footer area.
- **Build script, run once, output committed:** `scripts/build_bansko_terrain.py`
  (Python, uses `requests` and Pillow, both already in requirements). Output:
  - `app/static/experience/terrain/bansko-height.bin`: **Uint16 little-endian**
    elevation in metres, row-major, **512×512** (also write a 256×256 version
    `bansko-height-256.bin` for low-end devices).
  - `app/static/experience/terrain/bansko-height.json`:
    `{ "width", "height", "minM", "maxM", "bbox": [w,s,e,n], "metresPerPixelX", "metresPerPixelY", "source", "attribution" }`.
  - `app/static/experience/terrain/preview.png`: an 8-bit hillshade preview
    for humans to eyeball.
- **Fallback (only if the tile fetch is impossible from your environment):**
  generate a procedural ridge-and-valley heightmap with the same file format,
  name it the same, set `"source": "procedural fallback"` in the JSON, and
  record this in the run ledger. The engine must not care which it got.
- **In the scene:** a `PlaneGeometry` displaced by the heightmap (CPU-side,
  once at load), vertical exaggeration ~1.3 to 1.6× (tune by eye), snow
  material: white/blue-grey with slope-based shading (steep faces = darker
  rock, flats = bright snow; do it in a small custom shader or vertex
  colours), plus subtle sparkle. Distance fog matching the sky. A second,
  lower-resolution ring of distant terrain or simple mountain silhouettes so
  the horizon isn't a hard edge.
- **The ride line:** hand-place 10 to 15 control points from the upper ski area
  (around Todorka / Shiligarnika) down toward the town, sample the
  heightmap to sit each point just above the snow, and smooth with a
  Catmull-Rom curve. Keep them in `app/static/experience/js/path.js` as
  lat/lon pairs converted to scene space, so they're easy to edit.
- **Town lights** (chapter 6): instanced small emissive points scattered
  in the valley floor area around Bansko's coordinates, warm orange-white,
  gently twinkling.

## 5. Architecture

### 5.1 Files (create these; small files, one job each)

```
app/static/vendor/                 three, (gsap), lenis + VERSIONS.md
app/static/experience/
  terrain/                         heightmap .bin/.json/preview (section 4)
  placeholders/                    generated placeholder images (see 6)
  content.json                     NOT here, see 5.2 (content is server config)
app/static/experience/js/
  main.js          entry: feature-detect, pick quality tier, boot or fall back
  renderer.js      WebGLRenderer, resize, DPR cap, render loop, visibility pause
  scroll.js        Lenis setup, progress 0..1, chapter maths, progress rail
  camera.js        camera path curves + per-chapter look targets
  terrain.js       load heightmap, build mesh, snow shader, distant ridges
  sky.js           gradient sky dome, sun/moon, clouds, fog colour by progress
  snow.js          falling snow + rider spray particles (instanced/points)
  rider.js         rider slot: placeholder figure OR loaded GLB, board trail
  ring.js          the card ring (chapter 3)
  gates.js         package gates (chapter 4)
  portal.js        portal transition (chapter 5)
  town.js          town lights (chapter 6)
  slots.js         content-slot loader: image/video/model → texture/mesh, with placeholder fallback
  overlay.js       syncs HTML overlay sections to progress (fade/slide), counters
  quality.js       device tiering + FPS watchdog that steps quality down
  debug.js         ?debug=1 panel: fps, progress, chapter, tier, draw calls
app/static/experience/css/experience.css
app/templates/index.html           rewritten (old one kept as index_legacy.html)
app/experience/content.py          the content manifest (5.2)
scripts/build_bansko_terrain.py
scripts/build_placeholders.py
tests/test_experience.py
```

### 5.2 The content manifest: the "combine later" contract

This is the most important part of the build. **All swappable content lives in
one Python file, `app/experience/content.py`**, as a plain dict, so the owner
(or a later agent) edits one place.

```python
# app/experience/content.py
# Every visual that will become real content is a slot.
# To finish the site: drop files in app/static/experience/media/ and set "src".
# Leave "src" as None to keep the placeholder.
EXPERIENCE = {
    "hero": {
        "headline": "We film your best run.",
        "subline": "Snowboard video production in Bansko.",
        "background_video": {"src": None, "poster": None},   # optional full-bleed clip behind chapter 1
    },
    "rider": {"type": "model", "src": None, "scale": 1.0, "animation": None},  # .glb later
    "beats": [
        {"label": "4K follow-cam", "media": {"type": "video", "src": None}},
        {"label": "Drone shots",   "media": {"type": "video", "src": None}},
        {"label": "Edited the same day", "media": {"type": "image", "src": None}},
    ],
    "ring": {
        "title": "Recent edits",
        "source": "videos",          # "videos" = use featured videos from the DB (title, tags, youtube_id);
                                     # "manual" = use the "cards" list below
        "cards": [ {"title": "...", "media": {"type": "video", "src": None}, "link": None}, ... ],  # 12 entries
        "count": 12,
    },
    "gates": {"media": [ {"type": "image", "src": None}, {"type": "image", "src": None}, {"type": "image", "src": None} ]},
    "portal": {"media": {"type": "image", "src": None}},
    "finale": {"headline": "Book your session", "button": "See packages"},
}
```

Rules:
- `index()` in `app/routes/main.py` passes `EXPERIENCE` (plus the DB data it
  already passes) to the template. The template renders all **copy as real
  HTML** and serialises the slot data into
  `<script type="application/json" id="experience-data">{{ data|tojson }}</script>`.
  JS reads it with `JSON.parse`.
- **Slot types** handled by `slots.js`: `image` (jpg/png/webp → texture),
  `video` (mp4/webm → muted, looping, `playsinline` `<video>` → `VideoTexture`;
  only plays while its card/gate is on screen), `model` (glb → GLTFLoader;
  if it has animations, play the one named in `"animation"` or the first).
  Each slot resolves to **its placeholder** when `src` is `None`, missing, or
  fails to load; the page must never break on a bad file.
- When `ring.source == "videos"`, cards use the DB videos: title + tags as
  overlay text, the card face is a placeholder until a `src` is set for that
  index (YouTube thumbnails are cross-origin and may not be usable as WebGL
  textures, so don't rely on them; if you try them, fall back cleanly on a
  CORS failure).
- Media lives in `app/static/experience/media/` (create it with a
  `README.md` explaining the drop-in: formats, sizes and the slot each file
  feeds). Recommended specs to write there: ring/beat videos **720×1280
  portrait, H.264 MP4, ≤ 4 MB, 4 to 8 s loops, no audio**; gate/portal images
  **1200×1600 WebP**; rider model **GLB ≤ 3 MB**, Y-up, metres, facing +Z,
  with an idle/ride animation; hero background video **1920×1080 H.264 ≤ 8 MB**.
- Write `docs/content-drop-in.md`: a one-page, plain-English guide for the
  owner: "to put your footage in, copy the file here, edit this line, done",
  with one worked example per slot type.
- **Prove the contract works:** in a test or a dev script, set at least one
  slot of each type to a real local file (generate a tiny test MP4 with
  `ffmpeg` if available, otherwise test video with a generated WebM from a
  canvas recording in a dev page, or document why video wasn't
  machine-verifiable; a test PNG; and a GLB exported from the placeholder
  rider with three's `GLTFExporter` via a dev page or a Node script) and
  confirm it renders in place of the placeholder. Then set them back to
  `None`.

### 5.3 Scroll engine

- Lenis drives smooth scroll; `scroll.js` exposes `progress` (0..1) and a
  `chapterProgress(i)` helper (0..1 within chapter i, clamped).
- Every scene module exposes `update(progress, dt)` and is a pure function of
  progress for anything positional (time-based only for ambient things like
  snow, twinkle and ring idle sway).
- If you use GSAP ScrollTrigger, sync it to Lenis per the Lenis docs. If you
  don't, that's fine; just keep it one source of truth.
- Overlay text: each chapter `<section>` fades/slides in based on its
  chapter progress (CSS transforms + opacity only, toggled by JS setting a
  CSS custom property like `--p`, no layout thrash).

### 5.4 Rendering

- `WebGLRenderer({ antialias: tier >= 2, powerPreference: "high-performance" })`,
  `outputColorSpace = SRGBColorSpace`, ACES filmic tone mapping, DPR capped
  (desktop ≤ 2, mobile ≤ 1.5, low tier 1).
- **Pause rendering** when the tab is hidden or the canvas is fully scrolled
  out (e.g. when the footer is in view).
- Reflection on the ring floor: cheap fake (mirrored card meshes with a
  gradient fade, or a simple planar reflection at low resolution on tier 3
  only). **No full post-processing stack.** If you want bloom, do a single
  cheap glow (emissive + additive sprites) instead of `EffectComposer`.
- Dispose of textures/geometries you replace (slot swaps) to avoid leaks.

## 6. Look and feel (today: "simple background", engine first)

- Palette: night-alpine. Sky gradient deep navy `#050816` to blue-hour
  `#1b2a4a`, snow white/ice-blue, accents from the brand: **cyan `#00D4FF`**
  and **violet `#8B5CF6`** for glows, rims, the progress rail and buttons.
  Warm `#FFB86B` only for town lights.
- Type: keep the brand fonts. Headlines **Montserrat 800/900**, uppercase,
  very large (ESR scale, `clamp(40px, 9vw, 140px)`), tight tracking; small
  uppercase labels in Inter 600 with wide tracking; Orbitron only for the
  counter/numbers ("01 / 12").
- "Simple background for now" means: **no photographic textures needed
  today**; terrain, sky, snow and glow are all procedural; placeholder
  media are generated, branded, and obviously placeholders but still
  good-looking.
- **Placeholders** (`scripts/build_placeholders.py`, Pillow, output
  `app/static/experience/placeholders/`): portrait 720×1280 WebP cards with
  a dark gradient, a subtle snow-noise texture, the brand gradient rim, the
  slot name and number in small type ("RING 03", "GATE 2", "BEAT 1"), and a
  faint snowboarder silhouette. Same style for gates (1200×1600) and portal.
- **Placeholder rider:** a low-poly figure built from three primitives
  (capsules/boxes) on a board, in a carving pose, with a subtle lean that
  follows the path curvature, and a snow-spray particle trail from the
  board's tail. It must sit on the snow (sample the heightmap under it).
- Motion: calm and weighty, never jittery. Ease everything. No autoplay audio.

## 7. Fallbacks and accessibility (must ship today)

- **No WebGL / init failure / `prefers-reduced-motion: reduce`:** don't start
  the 3D. Show a static, good-looking version: the existing
  `hero_2.jpg` hero with the headline, then the same chapter sections
  stacked normally (packages, recent edits as a grid of the DB videos,
  testimonial, CTA). Reduced-motion users can opt in with a small "Play the
  3D descent" button.
- Text is real HTML in reading order; headings h1 then h2s; buttons are
  `<a>`/`<button>` with labels; focus styles visible; contrast AA over the
  canvas (use a subtle text shadow or scrim).
- The canvas is `aria-hidden="true"`.
- Keyboard: arrow/space/page keys scroll normally (Lenis keeps native
  scroll); the progress rail ticks are focusable buttons.
- Loading: a minimal branded loader (logo + thin progress bar driven by real
  asset loading: heightmap, placeholders); it must clear within 1.5 s on a
  normal connection, and after 6 s at most fall back to the static version
  with a console warning rather than hang.

## 8. Quality tiers

`quality.js` picks a tier at boot and an FPS watchdog steps down one tier if
the average over 2 s drops below 45 fps (desktop) / 28 fps (mobile):

| Tier | When | Terrain | Snow particles | Ring reflection | DPR |
|------|------|---------|----------------|-----------------|-----|
| 3 | desktop with a decent GPU | 512² heightmap, ~512² segments | ~6k | planar reflection, low-res | ≤ 2 |
| 2 | default / most phones | 512² heightmap, 256² segments | ~2.5k | faked mirror meshes | ≤ 1.5 |
| 1 | low-end / watchdog | 256² heightmap, 128² segments | ~800 | none | 1 |

## 9. Performance budget and caching

- New JS (vendored + experience, uncompressed): ≤ **900 KB** total; three's
  min build is most of it. Terrain .bin ≤ 520 KB; all placeholders together
  ≤ 1.5 MB. Don't load card/gate media until their chapter is within one
  chapter of view.
- Targets: 60 fps desktop at tier 3, ≥ 30 fps on a mid-range phone at tier 2;
  time to first rendered frame ≤ 2.5 s on desktop over a normal connection.
- Caching: `create_app` sets `SEND_FILE_MAX_AGE_DEFAULT = 0` globally.
  Override `get_send_file_max_age` (or equivalent) so files under
  `static/vendor/` and `static/experience/` get `Cache-Control: public,
  max-age=31536000, immutable`, and reference them with a version query
  string (`?v=<short git sha or manual version>`) so new deploys bust the
  cache. Leave other static files as they are.

## 10. Production security check (CSP)

The local dev config doesn't run Talisman, so a CSP bug would only show up in
production. Verify it explicitly:
```bash
cd /c/Users/Dan/dan_file/white-rabbit
FLASK_ENV=production SECRET_KEY=local-csp-check-key-not-secret DATABASE_URL=sqlite:///dev_snowboard_media.db ANTHROPIC_API_KEY=local-check MAIL_USERNAME=local@check.test MAIL_PASSWORD=local-check ./.venv/Scripts/python.exe -m flask --app wsgi:app run --host 127.0.0.1 --port 5001
```
(Talisman forces HTTPS; send `X-Forwarded-Proto: https` with curl, or add a
local-only bypass you remove afterwards.) Then:
- `curl -s -D - -o /dev/null -H "X-Forwarded-Proto: https" http://127.0.0.1:5001/` → capture the CSP header.
- Confirm the homepage has **no inline script without a nonce**, no inline
  handlers, and every script/style/media/worker URL it uses is allowed. If the
  3D needs `blob:` for workers or textures, add the narrowest CSP entry
  needed in `app/__init__.py`, and say so in the report.
- Load it in a headless browser with the header set (Playwright
  `extraHTTPHeaders`) and confirm **zero CSP violations** in the console.

## 11. Verification and delivery

Use Dan's run-ledger convention: create
`C:\Users\Dan\dan_file\white-rabbit\.runs\2026-10-26-bansko-experience\` with
`PLAN.md`, `CHECKLIST.md`, `EVIDENCE.md`, `evidence/`. An item is done only
when the change is in the tree, a command you actually ran proves it, its
output is saved to a non-empty file under `evidence/`, and `EVIDENCE.md`
records the command and path. Never tick a block of items at once. If
something can't be verified, leave it unticked and say why.

Browser checks: use Playwright via `npx -y playwright@1.48.2` (install
Chromium with `npx -y playwright@1.48.2 install chromium`) or the
browser tools you have. Write the check script to
`scripts/check_experience.mjs` so it can be rerun. It must, at **1440×900
and 375×812**:
1. open `http://127.0.0.1:5000/`, wait for the loader to clear;
2. collect console errors and failed requests (must be zero, apart from
   known third-party noise you list explicitly);
3. scroll to each chapter's midpoint (progress 0.06, 0.21, 0.42, 0.65, 0.82,
   0.95), wait 800 ms, screenshot to `evidence/shots/<w>x<h>-ch<N>.png`;
4. read `window.__experience` (expose a tiny read-only debug object: tier,
   fps estimate, chapter, progress, draw calls) and save it per shot;
5. emulate `prefers-reduced-motion: reduce` and confirm the static fallback
   renders with all sections;
6. disable WebGL (launch flag `--disable-webgl`) and confirm the fallback.

Deploy a Vercel preview at the end (logged in already as `pac-dan`; team
**`devman-1a64abec`**; project `white-rabbit` already linked):
```bash
cd /c/Users/Dan/dan_file/white-rabbit
npx -y vercel@latest deploy --yes --scope devman-1a64abec --env FLASK_ENV=development --env DATABASE_URL=sqlite:////tmp/preview.db
```
The preview DB starts empty (no packages/videos): **the homepage must still
look complete with zero DB rows** (placeholders for cards, gates that say
"Package coming soon" or hide gracefully). Check it with
`npx -y vercel@latest curl <preview-url>/ --scope devman-1a64abec -- -s -o /dev/null -w "%{http_code}"`
(must be 200) and the same for `/static/experience/js/main.js` and the terrain
`.bin`. Do **not** deploy to production (`--prod`), do not touch DNS, do not
change Vercel project settings.

Push the branch to GitHub (`git push -u origin bansko-experience`) only after
`pytest` shows no new failures and the browser check passes. Do not merge to
`main`. Do not open a PR unless asked.

## 12. Definition of done (all must pass, with evidence)

1. `vercel-port` work committed; all new work on `bansko-experience` in small commits.
2. `scripts/build_bansko_terrain.py` produces the heightmap files; JSON min/max ≈ 900 m / 2,900 m (or the fallback is recorded).
3. Homepage renders the 3D scene locally with zero console errors at 1440×900 and 375×812.
4. All 6 chapters screenshot correctly at both sizes, and scrolling back up reverses cleanly (screenshot chapter 3 after scrolling to the end and back).
5. The ring rotates with scroll, shows "NN / 12", front card is clickable and goes to the gallery (or video).
6. Package gates show the 3 DB packages with working links to their detail pages; with zero packages the page still looks right.
7. `app/experience/content.py` is the only place content is set; each slot type (image, video, model) has been proven to swap from placeholder to a real file and back (evidence per type, or a recorded reason if video can't be machine-verified).
8. Reduced-motion and no-WebGL fallbacks render all content.
9. Production CSP check passes with zero violations.
10. Quality tier + watchdog work (`?debug=1` panel shows tier; forcing `?tier=1` renders the low tier).
11. Payload within budget (list file sizes in evidence); vendor/experience files return the long `Cache-Control`.
12. `pytest` shows no new failures versus the 4 known ones; `tests/test_experience.py` checks the homepage returns 200, contains the `experience-data` JSON block, and still returns 200 with an empty DB.
13. Other pages (`/packages`, `/gallery`, `/about`, `/faq`, `/contact`, `/testimonials`, `/auth/login`) still return 200 and look unchanged.
14. Vercel preview deployed, homepage + assets return 200 via `vercel curl`.
15. `docs/content-drop-in.md` and `app/static/experience/media/README.md` written.
16. Branch pushed to `origin/bansko-experience`.

## 13. Final report

Finish with a short plain-English report (Dan reads it, not developers):
the preview URL, 6 screenshots (desktop) + 6 (mobile) linked from
`evidence/shots/`, what's placeholder vs real, exactly how to add footage
(point to `docs/content-drop-in.md`), what you couldn't verify and why, and
any CSP or performance compromises you made. Keep "I ran it and saw X"
separate from "I believe X".
