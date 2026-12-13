---
name: kimatch
description: General-purpose workflow for matching any place dataset to the Kima Historical Gazetteer and curating donations (variants, external IDs, attestations) for manual hand-off to Kima. Source-agnostic — works for any language/script, not just Yiddish. Use when the user wants to look up place names in Kima, find similar Kima places for spellings that aren't exact, disambiguate among candidates, or prepare data to contribute back to Kima. Three stages: (0) map the input, (1) match with the full cascade, (2) curate donations.
---

# Kimatch — Match & Donate Workflow

A **human-in-the-loop** workflow to align a place dataset to the Kima Gazetteer and
prepare contributions. It is general: a per-job config (Stage 0) declares the input
format, the fields, the script/language, and any hierarchy — so the same procedure
serves any dataset, not just Zylbercweig/Yiddish. Matching uses the engine in the
`Kimatch` repo (`/Users/sinairusinek/Documents/GitHub/Kimatch`); this skill
orchestrates it.

It does **not** auto-decide matches and it does **not** push to Kima. It surfaces
ranked candidates, the human confirms, and Stage 2 emits a donation file the user
hands to the Kima team manually (the Kima API is read-only — see
[references/kima-api.md](references/kima-api.md)).

> **Safety at scale (read before bulk-confirming).** An *exact name match is NOT
> automatically safe.* At scale it produces silent false positives three ways:
> (1) **ambiguity** — one spelling is a registered variant on >1 distinct Kima
> place (Newark vs New York, Tarnów vs Kielce); (2) **homographs** — a common word
> equals an obscure place name (Yiddish "synagogue" שול = Šiauliai); (3)
> **geographic implausibility** — a far-flung place wins on spelling alone. The
> engine now guards against these: a spelling resolving to >1 place becomes
> `name_ambiguous` (never auto-picked), every match gets a **sound-consistency
> check** (`phonetic_mismatch` flag when the input doesn't sound like the chosen
> place — the wrong-city class), an opt-in **geo-plausibility check**
(`geo_implausible` flag + demotion when a match lands implausibly far from the
input's own coords — see `thresholds.max_plausible_km` below), and results are
graded **A/B/C**. Only **grade A**
> is safe to auto-link. Never auto-link `fuzzy` or `name_ambiguous`.

**Always run via the repo venv** (`.venv/bin/kimatch …`). It guarantees the
phonetic tools are present; the system `python3` lacks them. If the venv is missing,
run `bash scripts/bootstrap.sh` first. See [references/tooling.md](references/tooling.md).

## When to invoke

- "Look up <place name> in Kima" / "what's the Kima ID for X?"
- "Find Kima places similar to <spelling that has no exact match>"
- "Match this dataset/queue against Kima"
- "Prepare these matches to contribute to Kima"

Skip for: editing matcher code itself (just edit the repo), or pure string-equality
questions with no gazetteer involved.

---

## Stage 0 — Map the input (conversational onboarding)

Goal: produce a **job config** JSON (template:
[references/job-config-template.json](references/job-config-template.json); save
filled configs under `jobs/<dataset>.json`). This is the agent-run "quick look":
**you** inspect the file, propose a mapping, and confirm it with the user. (A later
web UI will reuse the same `profile_file` library function for self-serve onboarding.)

Procedure:

1. **Profile the file** — run the deterministic profiler:
   ```bash
   .venv/bin/kimatch profile <input_file>          # add --json for structured output
   ```
   It reports, per column: dominant **script** (hebrew/latin/arabic/cyrillic/greek),
   sample values, distinct count, and a **guessed role** (id / name / lat / lon /
   wikidata / url / date / hierarchy / other).

2. **Reason over the profile** to draft a `MatchJob`:
   - `fields.names` = the name column(s); for multi-script datasets list them together
     and set `fields.name_scripts` (e.g. `{"name_he":"hebrew","name_rom":"latin"}`).
   - `fields.id / lat / lon / wikidata / kima_id` from the role guesses.
   - `script` + `language` (job-level) — language drives phonetic tool choice
     (e.g. `"yiddish"` → Ashkenazi Beider-Morse; `"polish"` → Polish BM).
   - If columns look like **country / province / region / district**, propose a
     `hierarchy` (coarsest→finest), marking the settlement level `"target": true`.

3. **Confirm with the user** via the question panels: language/script, the column→role
   mapping, and whether to enable hierarchy. Only ask what you genuinely can't infer.

4. **Write** `jobs/<dataset>.json`.

5. **Self-check** — confirm tools are live and the config loads:
   ```bash
   .venv/bin/kimatch doctor                        # all needed scripts ready?
   .venv/bin/kimatch lookup -c jobs/<dataset>.json -n "<a sample name>"
   ```

---

## Stage 1 — Match (the heavy guns)

The engine always offers a **ranked candidate list** (it never silently picks one),
unioning every signal: Wikidata QID → exact name/variant → fuzzy trigram → phonetic
(DM-soundex + Beider-Morse + Yiddish→IPA, chosen per script/language). Two entry
points, same engine:

### Interactive single lookup
```bash
cd /Users/sinairusinek/Documents/GitHub/Kimatch
.venv/bin/kimatch lookup -c <skill>/jobs/<x>.json -n "ווארשע"
# multi-script: repeat -n.  Add --lat/--lon to boost nearby. Add --live to
# cross-check the top candidates against the live Kima API (fresh external IDs).
```
Present the candidates to the user as a ranked table: `#kima_id · romanized · Hebrew ·
[score method] · external IDs · coords · Kima URL`. Then **ask the user to pick** the
right one (or "none"). Record the decision (see Stage 2 decisions file).

### Batch a queue
```bash
.venv/bin/kimatch match -c <skill>/jobs/<x>.json -o out.csv
```
When the config declares a `hierarchy`, batch matching runs **parent-first**: each
parent (country/province) is resolved to coordinates that disambiguate the settlement
(e.g. "Brest" + Belarus vs France → the right Kima place). The resolved parent is
recorded in the `_parent_resolved` column.

A **live progress line** (percentage · count · rate · ETA) prints to stderr during
the match phase when run in a terminal — useful for the large queues. It's
auto-suppressed when output is piped; force it with `--progress` or hide it with
`--no-progress`.

Output columns: `_match_status` (exact_id/name_exact/name_ambiguous/fuzzy/no_match),
`_match_method`, `_grade` (A_autolink/B_review/C_review), `_confidence`,
`_sound_match` (does the input sound like the chosen place?), `_flags`
(e.g. `phonetic_mismatch`, `ambiguous_exact_name`), `_kima_id`,
`_kima_name_rom/_heb`, `_distance_km`, `_candidates` (pipe-separated IDs).
Add `--split-by-grade` to also write `out.A_autolink.csv` / `.B_review.csv` /
`.C_review.csv` for separate triage queues.

**Triage by grade, not by raw confidence:**
- **A_autolink** → exact ID, or a single unambiguous exact-name/Wikidata hit that
  sounds consistent. Safe to auto-confirm; light spot-check.
- **B_review** → a single plausible pick that still wants a human glance: resolved
  by a tiebreaker (coords/prior), or a strong hit carrying `phonetic_mismatch`
  (possible wrong city — *or* a real new-variant donation candidate). Worth a look.
- **C_review** → `name_ambiguous` (>1 place — pick from `_candidates`), weak `fuzzy`
  (re-run `lookup` to see the full ranked list), or `no_match`. Always human.
- `no_match` → spelling/script gap; try alternate name forms, or accept as genuinely
  absent from Kima (a candidate for a *new place*, out of scope here).

**Reuse confirmed answers (`--prior-resolutions <file>`):** feed a previous run's
confirmed-decisions file (any csv/tsv/json with a name + kima_id column) to break
exact-name ties by *identical normalized spelling* — higher precision than guessing
and it collapses spelling variants for free. It never invents a match.

**Geographic implausibility** (a spelling matching a far-off place, e.g. a true
homophone like Cuba/Quba that phonetics can't separate) is auto-flagged when you
set `thresholds.max_plausible_km` in the job config: a single-place match whose
chosen place sits farther than that from the input row's own coordinates gets the
`geo_implausible` flag, and a far-off *exact-name* hit is demoted from A to C (a
human queue). This is a precision filter for gross cross-border homographs
(אַפּט→Apt-France), not a near-miss disambiguator — two real towns 100 km apart
won't separate. It needs coords on **both** sides (so it's a no-op for coord-less
rows), and Wikidata-QID hits are exempt (a QID outweighs a coordinate gap, which
more likely means the input's own coords are off). If your dataset has no coords,
keep eyeballing A-grade hits whose country looks wrong; a country allow-list for
the coord-less case remains a planned fallback.

**Phonetic recall (per-script tool selection — see [references/tooling.md](references/tooling.md)):**
Daitch-Mokotoff soundex is the recall engine; it indexes every romanized form
(`primary_rom` + all Latin-script variants), so a query reaches a place through any
of its historical romanizations (לעמבעריק → Lviv via its 'Lemberg' variant). Scoring
blends trigram with a vowel-reduced consonant-skeleton pass (recovers vowel-only
differences: פרוזשענע → Pruzhany), with **Beider-Morse** as a bounded rescue for
borderline cases. Tool choice is driven by the job's script/language: Latin/European
needs no bridge; Hebrew/Yiddish uses a **vocalization-aware transliterator**
(`kimatch/core/hebrew.py`) that *reads* the pointing instead of discarding it
(komets-aleph אָ → /o/, so טראָי "Troy" no longer collapses into טראי), treats
aleph/ayin as vowel carriers, and resolves Yiddish digraphs; Arabic/Cyrillic skip
phonetics gracefully until transliterators are wired. All of this lives ONLY on the
Hebrew/Yiddish strategy — the Latin path never loads it. Run `kimatch doctor` to see
what's live.

**Wikidata reconciliation hygiene** (if you suggest cross-checking against Wikidata,
use `kimatch/data/wikidata.py`): always send a **descriptive User-Agent** (the
default is silently blocked by Wikimedia → looks like "no results"); **type-verify
every QID via P31** before trusting it (the top search hit is often the wrong *kind*
of thing — "America" → US Dollar, "Lithuanian" → the language); and **never assert a
QID from memory** — resolve and verify it. `resolve_place()` does all three.

---

## Stage 2 — Curate donations (only after matches are confirmed)

Goal: a donation file the user hands to Kima manually. Driven by the `donate:` block
of the job config, mapped to four contribution types:

1. **New variant** — `{kima_place_id, variant, source}` from `donate.variant_from`
   columns. The core contribution: a name form Kima doesn't yet have for that place.
2. **External-ID gap-fill** — for each id in `donate.external_ids`, compare the input
   value against the Kima record's current value (fetch live via the API or read the
   dump). Emit **only IDs Kima is missing** — never overwrite existing ones; flag
   conflicts for human review.
3. **Attestations** — `name_in_text`, `language`, `date_start/end`, `url`, `source`
   per `donate.attestation`. **Sourcing is dataset-specific and deferred** — confirm
   with the user what attestation evidence the dataset actually carries before
   emitting these. Skip the block if data is thin.
4. **Provenance** — `match_method`, `confidence`, and the human's decision, so Kima
   can audit each donation.

Inputs to Stage 2: the confirmed-decisions file from Stage 1 (one row per input with
its chosen `kima_id` + decision). Output: grouped JSON (per Kima place) plus a
flat TSV for spreadsheet review. **Do not** emit donations for unconfirmed or
rejected rows.

> Stage 2 export code is intentionally not pre-built end-to-end: the variant +
> external-ID-gap-fill + provenance parts are well-defined, but attestation shape
> depends on the dataset. Build the exporter against a real confirmed-decisions file
> once Stage 1 has produced one, following the field mapping above.

---

## Files & references
- Engine & CLI: `Kimatch` repo — `kimatch/core/matcher.py` (`find_candidates`,
  `match_place`), `kimatch/cli.py` (`lookup`, `match`), `kimatch/config.py` (`MatchJob`).
- Live API client: `kimatch/data/kima_api.py` (`KimaAPI`) — read-only.
- API capabilities & limits: [references/kima-api.md](references/kima-api.md).
- Config template: [references/job-config-template.json](references/job-config-template.json).
- Cross-script matching strategy: the `entity-matching` skill.
