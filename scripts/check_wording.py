"""Banned-word check for the wording line (GAPS.md G-01 and G-02).

Renders every public route with the test app (empty in-memory database),
reads every public template and the content manifest (app/experience/content.py),
and exits 1 when a banned word appears as a whole word outside the two allowed
places: the page /is-this-a-snowboard-tour and the one FAQ entry that links to it.

What is read:
- rendered pages: visible text plus the text attributes a visitor or a search
  engine sees (alt, title, aria-label, placeholder, meta content, value), and
  JSON-LD scripts. Class names, ids and URLs are not prose and are not read.
- templates: the same, after Jinja tags are removed; string literals inside
  Jinja tags that contain a space (prose handed to macros) are read as text.
- content.py: every string literal.

"Whole word" means not touching another letter: "contour" is not "tour".
Allowed in the two allowed places (my call: the plurals are included, because
the G-02 page body itself says "guides or instructors" and "tours or lessons"):
tour, tours, guide, guides, instructor, instructors, lesson, lessons.

Usage: python scripts/check_wording.py   (runs from any working folder)
"""
import ast
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TEMPLATES = ROOT / 'app' / 'templates'
MANIFEST = ROOT / 'app' / 'experience' / 'content.py'
TOUR_ROUTE = '/is-this-a-snowboard-tour'
TOUR_TEMPLATE = 'tour_question.html'

BANNED = [
    'tour', 'tours', 'lesson', 'lessons', 'coach', 'coaching', 'instructor',
    'instructors', 'instruct', 'instruction', 'guide', 'guides', 'guided',
    'guiding', 'teach', 'teaching', 'official', 'ulen', 'sky bansko',
]
ALLOWED_IN_PLACES = {'tour', 'tours', 'guide', 'guides', 'instructor',
                     'instructors', 'lesson', 'lessons'}

BANNED_RE = re.compile(
    r'(?<![A-Za-z])(' + '|'.join(w.replace(' ', r'\s+') for w in sorted(BANNED, key=len, reverse=True)) + r')(?![A-Za-z])',
    re.IGNORECASE,
)
ALLOWED_RE = re.compile(
    r'(?<![A-Za-z])(' + '|'.join(sorted(ALLOWED_IN_PLACES, key=len, reverse=True)) + r')(?![A-Za-z])',
    re.IGNORECASE,
)
MASK = '▢'

# Templates a visitor never sees: staff pages, emails (plan 2 and 3, GAPS.md G-12),
# signed-in booking and profile pages, and the legacy homepages kept for plan 4 (G-07).
PRIVATE_TEMPLATE_PARTS = ('admin/', 'emails/', 'booking/')
PRIVATE_TEMPLATES = {'auth/profile.html', 'auth/edit_profile.html',
                     'index_legacy.html', 'index_video_legacy.html'}

# Route prefixes that are not public pages.
PRIVATE_PREFIXES = ('/admin', '/api', '/booking', '/static', '/s/', '/auth/profile',
                    '/auth/logout', '/health', '/favicon.ico', '/sitemap.xml',
                    '/robots.txt', '/payment/webhook', '/newsletter')

TEXT_ATTRS = {'alt', 'title', 'aria-label', 'placeholder', 'content', 'value', 'aria-description'}


class TextExtractor(HTMLParser):
    """Collects visible text and text attributes; skips scripts and styles except JSON-LD."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for name, value in attrs.items():
            if name in TEXT_ATTRS and value:
                if tag == 'meta' and name == 'content' and attrs.get('name') in ('csrf-token', 'viewport', 'robots'):
                    continue
                if tag == 'input' and name == 'value' and attrs.get('type') == 'hidden':
                    continue
                self.parts.append(value)
        if tag in ('script', 'style') and not (tag == 'script' and attrs.get('type') == 'application/ld+json'):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data)


def faq_entry_spans(source, link_markers):
    """Spans of <details data-faq ...>...</details> that link to the tour question page."""
    spans = []
    for m in re.finditer(r'<details\b[^>]*\bdata-faq\b.*?</details>', source, re.S):
        if any(marker in m.group(0) for marker in link_markers):
            spans.append((m.start(), m.end()))
    return spans


def mask_allowed(source, spans):
    """Replace allowed words inside the allowed spans so they are not counted."""
    out, last = [], 0
    for start, end in spans:
        out.append(source[last:start])
        out.append(ALLOWED_RE.sub(lambda m: MASK * len(m.group(0)), source[start:end]))
        last = end
    out.append(source[last:])
    return ''.join(out)


def html_text(source):
    parser = TextExtractor()
    parser.feed(source)
    parser.close()
    return '\n'.join(parser.parts)


def strip_jinja(source):
    """Drop Jinja tags; keep string literals with a space in them (prose passed to macros)."""
    def keep_prose(m):
        literals = re.findall(r"'([^']*)'|\"([^\"]*)\"", m.group(0))
        prose = [a or b for a, b in literals if ' ' in (a or b)]
        return ' ' + ' '.join(prose) + ' '
    source = re.sub(r'\{#.*?#\}', ' ', source, flags=re.S)
    return re.sub(r'\{\{.*?\}\}|\{%.*?%\}', keep_prose, source, flags=re.S)


def find_banned(text):
    return sorted({m.group(1).lower() for m in BANNED_RE.finditer(text)})


def snippets(text, limit=3):
    out = []
    for m in BANNED_RE.finditer(text):
        s = text[max(0, m.start() - 40):m.end() + 40].replace('\n', ' ')
        out.append(f'...{s.strip()}...')
        if len(out) >= limit:
            break
    return out


def public_templates():
    for path in sorted(TEMPLATES.rglob('*.html')):
        rel = path.relative_to(TEMPLATES).as_posix()
        if rel in PRIVATE_TEMPLATES or rel.startswith(PRIVATE_TEMPLATE_PARTS):
            continue
        yield rel, path


def public_routes(app):
    routes = []
    for rule in app.url_map.iter_rules():
        if 'GET' not in rule.methods or rule.arguments:
            continue
        if rule.rule.startswith(PRIVATE_PREFIXES):
            continue
        routes.append(rule.rule)
    return sorted(set(routes))


def check_routes(failures):
    os.environ.setdefault('FLASK_ENV', 'testing')
    from app import create_app, db
    app = create_app('testing')
    checked = 0
    with app.app_context():
        db.create_all()
        client = app.test_client()
        for route in public_routes(app):
            response = client.get(route)
            ctype = response.headers.get('Content-Type', '')
            if response.status_code != 200 or 'text/html' not in ctype:
                print(f'skip route {route}: {response.status_code} (no page to read)')
                continue
            checked += 1
            source = response.get_data(as_text=True)
            if route == TOUR_ROUTE:
                source = mask_allowed(source, [(0, len(source))])
            else:
                source = mask_allowed(source, faq_entry_spans(source, [TOUR_ROUTE]))
            text = html_text(source)
            words = find_banned(text)
            if words:
                failures.append((f'route {route}', words, snippets(text)))
        db.session.remove()
        db.drop_all()
    return checked


def check_templates(failures):
    checked = 0
    for rel, path in public_templates():
        checked += 1
        source = path.read_text(encoding='utf-8')
        if rel == TOUR_TEMPLATE:
            source = mask_allowed(source, [(0, len(source))])
        else:
            source = mask_allowed(source, faq_entry_spans(source, [TOUR_ROUTE, 'main.tour_question']))
        text = html_text(strip_jinja(source))
        words = find_banned(text)
        if words:
            failures.append((f'template {rel}', words, snippets(text)))
    return checked


def check_manifest(failures):
    tree = ast.parse(MANIFEST.read_text(encoding='utf-8'))
    strings = [node.value for node in ast.walk(tree)
               if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    text = '\n'.join(strings)
    words = find_banned(text)
    if words:
        failures.append(('manifest app/experience/content.py', words, snippets(text)))
    return 1


def main():
    failures = []
    routes = check_routes(failures)
    templates = check_templates(failures)
    manifests = check_manifest(failures)
    for where, words, examples in failures:
        print(f'FAIL {where}: {", ".join(words)}')
        for example in examples:
            print(f'    {example}')
    total = sum(len(words) for _, words, _ in failures)
    print(f'checked {routes} routes, {templates} templates, {manifests} manifest: '
          f'{total} banned words')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
