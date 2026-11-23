# Momentum Clips — signup screening questions

Short, launch-ready questionnaire for the newsletter signup / first-session
intake form. The shape (qualifying + segmenting) is inspired by Higgsfield's
onboarding without copying their wording.

Goal, in order of importance:

1. Know whether this person is a plausible customer (qualifying).
2. Learn which segment they're in so we can tailor outreach and gallery
   content (segmenting).
3. Discover where they heard about us so we know which channels pay off.

Keep this under 60 seconds to complete. Four questions is the ceiling.

## Questions

### 1. What brings you here?
> Qualifying. Separates "I'll be in Bansko and want this filmed" from
> "I'm just here for the videos."

- I'm planning a Bansko trip this season
- I'm already a snowboarder, deciding whether to upgrade with a filmer
- I run a snowboard camp / tour / school and want footage for clients
- I'm here for the videos — not planning to book

### 2. Who are you riding with?
> Segmenting. Drives package recommendations: solo vs crew vs group tour.

- Solo
- Partner / one friend
- Small crew (3–5)
- Group / school (6+)

### 3. How soon are you looking to film?
> Qualifying + segmenting. Low-intent "someday" vs high-intent "this trip."

- This season (next 3 months)
- Next season
- No fixed timeline — just curious

### 4. How did you hear about Momentum Clips?
> Channel attribution. Open-ended with a few seeded options so we see
> which channels compound.

- Instagram
- TikTok
- A friend / rider mentioned it
- Search (Google / etc.)
- Local — Bansko shop / school / resort
- Other (free text)

## Notes for implementation

- The template snippet at `app/templates/includes/signup_screening.html`
  wraps these questions as a drop-in form section. It expects to be
  POSTed to a route that persists answers (not implemented in this cycle;
  the newsletter_subscribers table has no fields for this, so we need a
  decision on storage before wiring it).
- Treat answers as **optional**. A visitor who signs up without answering
  still gets the welcome email; they just don't get segmented.
- When wiring the backing store, log the four answers in a dedicated table
  (e.g. `signup_profile`) keyed by email, so the newsletter table stays
  thin and the GDPR delete story is simple (drop one row).
- The questionnaire is not asked at paid-checkout time — Dan asks real
  customers in person. This is for cold signups only.
