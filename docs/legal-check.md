# Legal check: wording waiting for review

Three pieces of public wording need a lawyer's reading before launch. None of
them has had one yet. This list says where each lives, what it says and what
to ask about. Changing the waiver is plan 2 work (BRIEF.md off limits, GAPS.md
G-12); this run only lists it.

## Waiver

- Where: `WAIVER_TEXT` and `CURRENT_WAIVER_VERSION = '1.0'` in
  `app/models/waiver.py`. Shown on `/waiver/<token>` (template
  `app/templates/waiver.html`) and `/waiver/standalone` (template
  `app/templates/waiver_standalone.html`). The code itself already carries the
  note "IMPORTANT: Have this reviewed by a lawyer".
- What it says: an assumption of risk, waiver of liability and indemnity
  agreement in eight parts: description of activities (snowboard filming and
  videography), assumption of risk, release and waiver of liability including
  the company's negligence, indemnification, medical acknowledgment, media
  release, governing law, acknowledgment of understanding, signed by typing a
  full legal name.
- Questions for the lawyer:
  - Does a release that covers the company's own negligence hold under
    Bulgarian law, where the filming takes place?
  - Part 7 names "the jurisdiction where the Services are provided" rather
    than a named country. Should it name Bulgaria?
  - Is a typed full name enough as a signature for this agreement?
  - Is the media release in part 6 (any lawful purpose, no compensation) too
    wide, and does it need a separate opt-in under GDPR?
  - Does it need a version in Bulgarian, or for minors a parent's signature?
- If the text changes: raise `CURRENT_WAIVER_VERSION`, because signed records
  store the version they agreed to.

## Tour page

- Where: route `/is-this-a-snowboard-tour` (`app/routes/main.py`, template
  `app/templates/tour_question.html`), and the FAQ entry that links to it
  (`app/templates/includes/faq_items.html`, id `tour-question`). Wording fixed
  by GAPS.md G-02.
- What it says:
  - Title and heading: `Is this a Bansko snowboard tour?`
  - `No. You ride your own day, wherever you like. We come along and film it.`
  - `We are a film crew. We are not guides or instructors, and we do not run tours or lessons.`
  - `You bring your own lift pass and kit. You go home with your holiday on film.`
  - FAQ entry: `No. We are a film crew, not a tour. You ride your own day and we film it.`
- Questions for the lawyer:
  - Does this wording keep the business clear of the rules for mountain
    guides, ski or snowboard instructors and tour operators in Bulgaria?
  - Is anything else needed on the page (for example that the rider is
    responsible for their own route and safety) to match the waiver?

## Independence line

- Where: the footer of every public page, in `app/templates/base.html`
  (element with `data-independence`). Wording fixed by GAPS.md G-01; checked on
  every public route by `tests/test_public_footer.py`.
- What it says, exactly:
  `Momentum Clips is an independent film crew. We are not connected to the lift operator or any ski school.`
- Questions for the lawyer:
  - Is this enough to avoid any suggestion of a link with the lift operator,
    given the pages use the name Bansko and show the real mountain?
  - Does filming on the lift company's slopes for money need its permission,
    whatever the website says?
