# Localized privacy policy — how to regenerate

`index.html` at the repository root is the **published English page**. It is generated,
not edited: the source of truth is `tools/i18n/source.html`, which is the same page
without the language bar.

## To change the policy text

1. Edit `tools/i18n/source.html`.
2. Update every `tools/i18n/<lang>.json` whose entry the change affects.
3. Delete `tools/i18n/source.sha`, then run `python3 tools/build.py`.
4. Commit the regenerated `index.html`, `ja/`, `zh-Hant/`, `zh-Hans/`, `ko/` and the new sha.

## Why the sha pin exists

Translations are indexed **by position** in the list of distinct text nodes (126 of
them). If `source.html` gains or loses a string, every later index shifts and the
translated pages would silently say the wrong thing. `tools/i18n/source.sha` pins the
file the indices were derived from, and the build refuses to run when it no longer
matches — a loud failure instead of a quiet mistranslation.

The build also fails if any string that should have changed was left in English.

## Authoritative version

The English page is authoritative. Each translated page says so and links back to it.
Translations exist so readers can understand the policy, not to replace it.
