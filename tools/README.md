# SkulptAI public pages — how to regenerate

Two documents live here, each published in five languages:

| Document | Published at | Source |
|---|---|---|
| Privacy policy | `/`, `/ja/`, `/zh-Hant/`, `/zh-Hans/`, `/ko/` | `tools/i18n/policy/` |
| Support | `/support/`, `/support/ja/`, … | `tools/i18n/support/` |

**Every published page is generated.** Do not edit `index.html` anywhere — edit the
source under `tools/i18n/<doc>/source.html` and rebuild.

## To change a page

1. Edit `tools/i18n/<doc>/source.html`.
2. Update every `tools/i18n/<doc>/<lang>.json` entry the change affects. Each file is
   a list whose Nth entry is the Nth distinct text node of the English source;
   `null` means "leave as written" (symbols, the contact address).
3. Delete `tools/i18n/<doc>/source.sha`, then run `python3 tools/build.py` (or
   `python3 tools/build.py support` for one document).
4. Commit the regenerated pages and the new `source.sha`.

## Why the sha pin exists

Translations are indexed **by position**. If a source gains or loses a string, every
later index shifts and the translated pages would quietly say the wrong thing. The pin
makes that a loud failure instead. It has already earned itself once: adding the
language bar changed the node list, which is why the bar is applied on output rather
than written into the source.

The build also fails if a string that should have changed is still in English.

## The English version is authoritative

Each translated page says so and links back. Translations exist so readers can
understand these documents, not to replace them.
