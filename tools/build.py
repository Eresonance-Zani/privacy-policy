#!/usr/bin/env python3
"""Build the localized SkulptAI pages (privacy policy and support).

Each document has one English source under tools/i18n/<doc>/source.html and one
translation file per language. Text nodes are replaced by EXACT whole-node match,
so markup, CSS and structure are identical across every language — a translated
page cannot drift structurally from the English one.

Translations are indexed BY POSITION in the list of distinct text nodes, so two
guards protect them:

  * source.sha pins the file those positions were derived from. Edit the English
    source and the build refuses to run until the indices are re-checked.
  * any string that should have changed but is still English fails the build.

The published English page is also generated here, from the same pristine source
plus the language bar — never edited in place, so adding the bar can never shift
the positions the translations depend on.
"""
import hashlib, json, os, re, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(TOOLS)

DOCS = {
    'policy':  {'dir': SITE,                           'nodes': 126},
    'support': {'dir': os.path.join(SITE, 'support'),  'nodes': None},
}

LANGS = ['ja', 'zh-Hant', 'zh-Hans', 'ko']
ORDER = ['en'] + LANGS
LABEL = {'en': 'English', 'ja': '日本語', 'zh-Hant': '繁體中文',
         'zh-Hans': '简体中文', 'ko': '한국어'}

# A CJK face ahead of the Latin stack, so glyphs never fall back to a font without
# them. Applied only to localized pages; the English page keeps its own stack.
CJK_FONTS = {
    'ja':      "'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Yu Gothic', Meiryo",
    'ko':      "'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic'",
    'zh-Hans': "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei'",
    'zh-Hant': "'PingFang TC', 'Hiragino Sans CNS', 'Microsoft JhengHei'",
}

LANGBAR_CSS = """
        .langbar {
            display: flex; flex-wrap: wrap; gap: 4px 10px; justify-content: center;
            font-size: 13px; margin-bottom: 20px; padding-bottom: 16px;
            border-bottom: 1px solid var(--border);
        }
        .langbar a { color: var(--teal); text-decoration: none; }
        .langbar span { color: var(--gray); font-weight: 700; }
        .translation-note {
            background: var(--light); border: 1px solid var(--border); border-radius: 8px;
            padding: 12px 14px; margin: 0 0 20px; font-size: 13px; color: var(--gray);
        }
        .translation-note a { color: var(--teal); }
"""


def distinct_strings(html):
    """Every distinct text node, in document order.

    DISTINCT, not positional: `✓` and `Sensitive` each appear many times. A
    translation file is indexed by unique string, and every repeat of it picks up
    the same wording.
    """
    seen = []
    for p in re.split(r'(<[^>]+>)', html):
        if p.startswith('<'):
            continue
        t = p.strip()
        if t and t not in seen:
            seen.append(t)
    return seen


def apply(html, mapping):
    """Replace whole text nodes by exact match — never a substring."""
    parts = re.split(r'(<[^>]+>)', html)
    for i, p in enumerate(parts):
        if p.startswith('<'):
            continue
        t = p.strip()
        if t and t in mapping:
            parts[i] = p.replace(t, mapping[t])
    return ''.join(parts)


def langbar(current):
    out = []
    for code in ORDER:
        if code == current:
            out.append(f'<span>{LABEL[code]}</span>')
        else:
            href = '../' if code == 'en' else (f'{code}/' if current == 'en' else f'../{code}/')
            out.append(f'<a href="{href}">{LABEL[code]}</a>')
    return '<nav class="langbar">\n    ' + '\n    '.join(out) + '\n</nav>'


def cross_links(html, doc, code):
    """`{POLICY}` on the support page points at the policy in the SAME language."""
    if doc != 'support':
        return html
    target = '../' if code == 'en' else f'../../{code}/'
    return html.replace('{POLICY}', target)


def render(doc, code, src, strings=None, meta=None):
    head, body = src.split('</head>', 1)
    head = head.replace('    </style>', LANGBAR_CSS + '    </style>')

    if code != 'en':
        head = head.replace('<html lang="en">', f'<html lang="{code}">')
        head = head.replace(
            "font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;",
            f"font-family: -apple-system, BlinkMacSystemFont, {CJK_FONTS[code]}, "
            "'Segoe UI', Roboto, sans-serif;")
        head = re.sub(r'<title>.*?</title>', f"<title>{meta['title']}</title>", head, flags=re.S)

        english = distinct_strings(body)
        if strings is not None and len(strings) != len(english):
            raise SystemExit(f"{doc}/{code}: {len(strings)} translations for "
                             f"{len(english)} strings")
        mapping = {en: tr for en, tr in zip(english, strings) if tr is not None}
        body = apply(body, mapping)

        # A string whose translation IS the original (✓, the copyright line)
        # legitimately survives; one that should have CHANGED and did not is a bug.
        left = [t for t in distinct_strings(body) if t in mapping and mapping[t] != t]
        if left:
            raise SystemExit(f"{doc}/{code}: not replaced — {left[0][:60]!r}")

        note = f'\n<p class="translation-note">{meta["note"]}</p>\n'
    else:
        note = ''

    body = body.replace('<body>\n', f'<body>\n\n{langbar(code)}\n{note}', 1)
    return cross_links(head + '</head>' + body, doc, code)


def build(doc):
    cfg = DOCS[doc]
    i18n = os.path.join(TOOLS, 'i18n', doc)
    src = open(os.path.join(i18n, 'source.html'), encoding='utf-8').read()

    digest = hashlib.sha256(src.encode()).hexdigest()[:12]
    pin = os.path.join(i18n, 'source.sha')
    if os.path.exists(pin):
        expected = open(pin).read().strip()
        if expected != digest:
            raise SystemExit(
                f"{doc}: source.html changed (sha {digest}, expected {expected}).\n"
                f"Text-node positions may have moved — re-check tools/i18n/{doc}/*.json,\n"
                f"then write the new sha to tools/i18n/{doc}/source.sha.")
    else:
        open(pin, 'w').write(digest + '\n')
        print(f"  pinned {doc} source sha {digest}")

    n = len(distinct_strings(src.split('</head>', 1)[1]))
    if cfg['nodes'] and n != cfg['nodes']:
        raise SystemExit(f"{doc}: expected {cfg['nodes']} strings, found {n}")

    meta = json.load(open(os.path.join(i18n, 'meta.json'), encoding='utf-8'))
    os.makedirs(cfg['dir'], exist_ok=True)
    with open(os.path.join(cfg['dir'], 'index.html'), 'w', encoding='utf-8') as f:
        f.write(render(doc, 'en', src))
    print(f"  ✓ {doc}/en — {n} strings, legal text unchanged")

    for code in LANGS:
        strings = json.load(open(os.path.join(i18n, f'{code}.json'), encoding='utf-8'))
        out = os.path.join(cfg['dir'], code)
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(render(doc, code, src, strings, meta[code]))
        print(f"  ✓ {doc}/{code} — {n} strings")


if __name__ == '__main__':
    for doc in (sys.argv[1:] or DOCS):
        print(doc)
        build(doc)
