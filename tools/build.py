#!/usr/bin/env python3
"""Build localized SkulptAI privacy-policy pages from the English index.html.

Text nodes are replaced BY POSITION, so markup, CSS and structure stay identical to
the English page and no English string has to be re-typed as a key. The source is
pinned by hash: if index.html changes, the positions may shift and the build refuses
to run rather than silently writing a mistranslated page.
"""
import hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))          # …/tools
SITE = os.path.dirname(ROOT)                                # repository root
# The pristine English page, WITHOUT the language bar. Built artefacts (including
# the published English index.html) are written from it, so adding the bar can never
# shift the text-node positions the translations are indexed by.
SRC = os.path.join(ROOT, 'i18n', 'source.html')
EN_OUT = os.path.join(SITE, 'index.html')
OUT = SITE
NODES = 126

ORDER = ['en', 'ja', 'zh-Hant', 'zh-Hans', 'ko']
LABEL = {'en': 'English', 'ja': '日本語', 'zh-Hant': '繁體中文',
         'zh-Hans': '简体中文', 'ko': '한국어'}

# A CJK face ahead of the Latin stack, so glyphs never fall back to a font without
# them. Appended only on localized pages; the English page keeps its own stack.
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

    DISTINCT, not positional: `✓` and `Sensitive` each appear many times, and the
    150 text nodes in the page reduce to 126 unique strings. A translation file is
    therefore indexed by unique string, and every repeat picks up the same wording.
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


def build(code, strings, meta):
    src = open(SRC, encoding='utf-8').read()
    head, body = src.split('</head>', 1)

    head = head.replace('<html lang="en">', f'<html lang="{code}">')
    head = head.replace(
        "font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;",
        f"font-family: -apple-system, BlinkMacSystemFont, {CJK_FONTS[code]}, "
        "'Segoe UI', Roboto, sans-serif;")
    head = head.replace('<title>SkulptAI — Privacy Policy</title>', f"<title>{meta['title']}</title>")
    head = head.replace('    </style>', LANGBAR_CSS + '    </style>')

    english = distinct_strings(body)
    if len(english) != NODES:
        raise SystemExit(f"{code}: expected {NODES} distinct strings, found {len(english)}")
    if len(strings) != NODES:
        raise SystemExit(f"{code}: translation file has {len(strings)} entries, expected {NODES}")

    # null means "leave as written" — symbols and the contact address.
    mapping = {en: tr for en, tr in zip(english, strings) if tr is not None}
    body = apply(body, mapping)

    # A string whose translation IS the original (✓, the copyright line) legitimately
    # survives; only a string that should have CHANGED and did not is a failure.
    left = [t for t in distinct_strings(body) if t in mapping and mapping[t] != t]
    if left:
        raise SystemExit(f"{code}: {len(left)} string(s) not replaced, first: {left[0][:60]!r}")

    body = body.replace('<body>\n', '<body>\n\n%s\n\n<p class="translation-note">%s</p>\n'
                        % (langbar(code), meta['note']), 1)

    os.makedirs(os.path.join(OUT, code), exist_ok=True)
    with open(os.path.join(OUT, code, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(head + '</head>' + body)


def build_english():
    """Publishes the English page: pristine text plus the language bar. Rebuilt from
    SRC every time, so it is never edited in place and never drifts."""
    src = open(SRC, encoding='utf-8').read()
    src = src.replace('    </style>', LANGBAR_CSS + '    </style>')
    src = src.replace('<body>\n', f'<body>\n\n{langbar("en")}\n', 1)
    with open(EN_OUT, 'w', encoding='utf-8') as f:
        f.write(src)
    return True


if __name__ == '__main__':
    raw = open(SRC, 'rb').read()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    pin = os.path.join(ROOT, 'i18n', 'source.sha')
    if os.path.exists(pin):
        expected = open(pin).read().strip()
        if expected != digest:
            raise SystemExit(
                f"index.html changed (sha {digest}, expected {expected}).\n"
                "Text-node positions may have moved — re-extract and re-check the\n"
                "translations before building, then update i18n/source.sha.")
    else:
        open(pin, 'w').write(digest + '\n')
        print(f"pinned source sha {digest}")

    meta = json.load(open(os.path.join(ROOT, 'i18n', 'meta.json'), encoding='utf-8'))
    for code in ['ja', 'zh-Hant', 'zh-Hans', 'ko']:
        strings = json.load(open(os.path.join(ROOT, 'i18n', f'{code}.json'), encoding='utf-8'))
        build(code, strings, meta[code])
        print(f"✓ {code}/index.html — {NODES} nodes")
    build_english()
    print("✓ en/index.html — legal text unchanged, language bar added")
