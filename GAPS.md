# Gaps — Momentum Clips, plan 1: the immersive scroll

Every question a builder would otherwise guess, answered. "(my call)" marks a
decision made by the Foreman at intake. Builders do not re-decide these.

## G-01 How real is Bansko, and what stays out

Answered (my call, put to Dan 2026-11-25 with no change asked; his approval
of this plan confirms it). Real place, own artwork, no resort identity.

- In: the word Bansko, the town, the Pirin mountains, the real shape of the
  mountain, clips that look like the real town and mountain.
- Out, on every public page, in every clip, poster, alt text and page title:
  the lift company's name, logo, colours as a feature, trail map artwork or a
  tracing of it, piste names, branded cabins and readable signs; Sky Bansko;
  the words "official" and "resort website"; anything copied from the
  Ravenhollow reference (layout, artwork, wording, stop names).
- The independence line, in the footer of every public page, exactly:
  `Momentum Clips is an independent film crew. We are not connected to the lift operator or any ski school.`

## G-02 The words tour, lesson, coach, guide

Answered (my call). Dan, 23 Nov: "our job is to just join them on their day
and record them" and "we're not going to be teaching them or instructing".

- Banned as whole words on public pages, templates and the manifest, any
  letter case: tour, tours, lesson, lessons, coach, coaching, instructor,
  instructors, instruct, instruction, guide, guides, guided, guiding, teach,
  teaching, official, Ulen, "Sky Bansko".
- Two allowed places for tour/tours/guide/instructor/lesson only: the page
  `/is-this-a-snowboard-tour` and the one FAQ entry that links to it.
- "contour" and other longer words are not matches.
- Words to use instead: "snowboard filming in Bansko", "your Bansko snowboard
  holiday on film", "your own film crew for the day".
- The tour question page. Route `/is-this-a-snowboard-tour`. Page title and
  heading: `Is this a Bansko snowboard tour?` Body, exactly:
  `No. You ride your own day, wherever you like. We come along and film it.`
  `We are a film crew. We are not guides or instructors, and we do not run tours or lessons.`
  `You bring your own lift pass and kit. You go home with your holiday on film.`
  Then one button: `See packages`, to /packages.
- Existing wording that breaks the line is rewritten, not deleted with its
  section. If a sentence cannot be kept true without a banned word, drop the
  sentence.

## G-03 The seven stops

Answered by Dan 2026-11-25: "Yes, seven stops". Ids and order are fixed:

1. `arriving` — map label "Arriving"
2. `gear` — map label "Gear"
3. `ride-up` — map label "The ride up"
4. `top` — map label "The top"
5. `run` — map label "The run"
6. `back-in-town` — map label "Back in town"
7. `book` — map label "Book"

## G-04 Card wording

Answered (my call; Dan can change any line in content.py later). Title, then
one line. Exactly:

1. `Morning in Bansko.` / `The mountain is waiting. So are we.`
2. `Boots on.` / `You sort your kit. We bring the cameras.`
3. `Up through the pines.` / `Time to plan your first run.`
4. `The whole mountain opens up.` / `Pick your line. We follow.`
5. `This is the part we film.` / `Follow-cam right behind you.`
6. `Back in Bansko.` / `Your day, cut into a film you keep.`
7. `Book your session` / `You ride. We make it unforgettable.` Button: `See packages`.

The hero keeps `We film your best run.` and `Snowboard video production in
Bansko.` The old three "beats" (4K follow-cam, Drone shots, Edited the same
day) are removed from the page: drone use and same-day delivery are promises
Dan has not confirmed. Their manifest entries may stay unused.

## G-05 Stand-in clips and the slot format

Answered (my call).

- No new video files and no ffmpeg (it is not installed). Each stand-in is a
  time range of a film already in `app/static/experience/media/`:
  `bansko-descent-720-v3.mp4` (mobile: `bansko-descent-540-v3.mp4`) or
  `bansko-journey-v2.mp4`. Split the available seconds across the seven stops
  so stop 1 opens on the town or wide view and stop 5 gets the longest range.
- Slot fields: `src`, `mobile_src`, `poster`, `start`, `end` (seconds),
  `standin` (True for all seven in this run).
- A real clip later is its own file with `start` 0 and `end` its length, and
  `standin` False. Size limit per file: 4 MB (the current hosting limit in
  docs/content-drop-in.md). Shapes: 1280x720 and upright 720x1280, H.264 MP4,
  no sound, with a WebP poster under 250 KB.
- Posters for stand-ins: the existing files in `media/moments/` and the two
  journey posters.
- The page shows no "stand-in" label to visitors. The films section keeps
  its existing "Generated concept film" label.

## G-06 The journey map

Answered (my call). Our own drawing in SVG: one line from town up to the top
and back down, seven round markers with the labels of G-03. It may sit over
the existing `textures/bansko-contours.webp`. It is a journey line, not a
piste map: no lifts, no piste names, no piste colours. On a phone it is a
thin strip of seven dots along the bottom; labels show for the active dot.

## G-07 What happens to the old homepage

Answered (my call). `index.html` becomes the seven-stop journey. The sections
after the journey (films, packages, finale) stay, with stop 7 leading into
them. `index_legacy.html`, `index_video_legacy.html`, the procedural 3D
scripts and `terrain/` are not touched and not deleted: plan 4 uses them.
The six `chapters` in the manifest may change; update the tests that count
them rather than keeping a wrong count.

## G-08 The phone target

Answered (my call). Viewport 375x812, upright. Slow-phone profile for the
measure: 1.6 Mbps down, 750 Kbps up, 150 ms delay, CPU slowed 4 times, set
through Chrome's own throttling. "Usable" means the headline and the Book
button are painted and the button responds. Three runs, the worst counts.
Limit 2500 ms and 400 KB before the first screen. Fonts already in
`experience/fonts/` are kept; preload at most one.

First-screen buttons: `Book your session` to /packages, and `Message us` to
/contact (no phone number or WhatsApp number has been given, so none is
invented).

## G-09 The sticker link

Answered (my call).

- Route `/s/<code>`, code is letters, digits and dashes, at most 32 long.
  Any code, known or not, redirects with a 302 to the target, so a printed
  sticker never lands on an error page. A code that fails the pattern
  redirects too and is counted under `other`.
- Target: one constant in `app/experience/content.py`, `STICKER_TARGET = '/'`.
- Stored: code, day (UTC date), count. One row per code per day. No IP
  address, no user agent, no cookie, no query string.
- The redirect adds nothing to the address. The count is the only record.
- Admin: `/admin/stickers`, staff login required like the other admin pages,
  totals per code for the last 30 days and all time. No QR image is made by
  the run (no QR package is installed, and none is added).

## G-10 The showcase switch and the second data file

Answered (my call). Route `/showcase`: the same journey template and scripts
with booking parts off: no Book or Message buttons, no packages, no prices,
stop 7's card replaced by `Built by Momentum Clips.` with no button. It
carries `noindex` and is left out of the sitemap and the navigation.

The journey template takes its stops from the data it is handed. The engine
test hands it `tests/fixtures/other_place.py`, four made-up stops with
made-up names, and expects four cards and four markers with no code change.

## G-11 Tools, Python and tests

Answered (my call).

- The worktree has no virtual environment. Use the base checkout's Python:
  `C:/Users/Dan/dan_file/white-rabbit/.venv/Scripts/python.exe`. Install
  nothing into it. Disk space is tight (23 GB free at intake).
- Browser checks use installed Google Chrome through Playwright, found the
  way `scripts/check_video_journey.mjs` finds it (the npx cache). Do not run
  `npm install` or `npx playwright install`.
- Each browser script starts and stops its own local server on a free port,
  with an empty test database. No check talks to the internet.
- A verify may run from any working folder: tests and scripts resolve paths
  from their own file location.
- Evidence and screenshots go under the run folder, never into `.runs/` of
  the app.

## G-12 What this plan leaves alone

Answered (my call). Payment, checkout, waiver, booking admin, emails, the
database set-up, package data, hosting and the main address belong to plans
2 and 3. If a job finds a fault there, it is written in the report and not
fixed.

## G-13 Before the run starts

Answered (my call). Preflight needs a clean tree on the base checkout
(`sweep-2026-10-30-fixes`), and `.maestro/` is untracked there. At launch
the Foreman adds `.maestro/` to that checkout's `.git/info/exclude` (a local
setting, no commit). Job `journey-data` adds it to `.gitignore` on the run
branch.

Open gaps: none
