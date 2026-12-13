# Tooling & per-script tool selection

## Always use the venv
Matching depends on optional tools (`abydos` Daitch-Mokotoff & Beider-Morse, the
`dybbuk-phonetic` Yiddish→IPA bridge + `panphon`). The **system `python3` does not
have them** — always run `.venv/bin/kimatch …`.

- Set up / repair: `bash scripts/bootstrap.sh` (creates `.venv` on Python 3.11,
  installs Kimatch `[phonetic]` + the dybbuk bridge editable, runs `doctor`).
- Check what's live: `.venv/bin/kimatch doctor` — lists each tool ✓/✗ and, per
  script, whether phonetic capability is ready.

## How tools are chosen (kimatch/core/phonetics.py)
The matcher asks `strategy_for(script, language)` for a strategy per name, based on
the job config (or auto-detected script via `detect_script`):

| Script | Proxy to Latin | Phonetic engines | Needs |
|--------|----------------|------------------|-------|
| latin / European | normalize (identity) | DM soundex + Beider-Morse (`language_arg` by language) | abydos |
| hebrew / yiddish | Yiddish→IPA→DM input (dybbuk bridge) | DM + Beider-Morse `ash` | abydos + dybbuk |
| arabic / cyrillic / greek | — (no transliterator yet) | none → exact + same-script fuzzy only | graceful stub |

`language` matters: it picks the Beider-Morse `language_arg` (e.g. `polish`,
`german`, `yiddish→ash`). Set it job-level (`"language"`) and/or per-column
(`fields.name_languages`).

## Recall vs. cost
- **DM soundex** is fast and indexed over the whole gazetteer → it does candidate
  generation (recall).
- **Beider-Morse** is ~850× slower, so it is **not** indexed. It runs only on the
  small DM candidate set, only for borderline scores, as a rescue/precision boost.
- A full BM recall index would need a disk-cached build (deferred).

## Extending to a new script
Add a proxy/transliterator in `phonetics.py`, register it in `strategy_for`, and add
its tool requirements to `_SCRIPT_REQUIREMENTS` in `kimatch/core/tools.py` so
`doctor` reports readiness.
