# Prompt for the next session

Copy everything below the line into a new Claude Code session in this repo.

---

Repo: `~/Documents/GitHub/hebraica-bibliodata`, branch `master`. Read
`CLAUDE.md`, `README.md`, `docs/target-schema.md`,
`docs/place-match-residue.md` (**including §9**) and
`docs/geonames-reconciliation.md` before changing anything. They record findings
you should not re-derive.

## What is already done — do not rebuild

All three tasks of the previous handoff are **complete and committed**:

| | script | output |
|---|---|---|
| GeoNames ↔ Wikidata reconciliation | `scripts/reconcile_geonames.py` | `data/curated/geonames_reconciliation.tsv` |
| Printer extraction from MARC `260` | `scripts/extract_imprint.py` | `data/derived/imprints.tsv` |
| Converter to `cost-biblio-ds` | `scripts/convert_to_cost.py` | `data/cost/` |

Place coverage is now **99.7% (10,743/10,773)** — the documented ceiling — and
**no row falls outside the plausibility box** (was 418 records).
`data/curated/place_corrections.tsv` holds **22 verified rows**.

`data/donations/` holds the Kima donation candidates — **generated, filtered and
documented, but not yet handed over**. That hand-off is Task 2.

The **hackathon data sample was sent to Joëlle Weis on 13 Dec 2026**, before its 15
Dec deadline, with the four questions for the organisers
([notes/email_sent_hackathon_data.md](../notes/email_sent_hackathon_data.md)). Two of
those answers shape Task 3.

The converter's UNIQUE and FK constraints are asserted on every run and all pass.
Re-run the whole chain with:

```bash
python3 scripts/profile_places.py --fold -o data/derived/places_probe.tsv
python3 scripts/reconcile_geonames.py
python3 scripts/extract_imprint.py
python3 scripts/convert_to_cost.py
```

**`profile_places.py` must be run with `--fold`.** The committed probe was
generated that way; without the flag it silently loses 32 fold-matched places. A
previous session regenerated it without `--fold` and had to restore it.

---

## Task 1 — Cluster printers into authorities (the big one)

**Now promised to the organisers.** The 13 Dec email closes: "In the time before the
Hackathon I hope to do some clustering and resolution work on the
printers/publishers." That makes this the one task with an external expectation
attached, though no date was given.

`data/derived/imprints.tsv` has **8,860 named printers in 2,976 distinct
strings**. Those strings are **catalogue forms, not entities**, and the count is
an *upper bound on presses*, not a figure to quote.

Known conflations:

- `Bragadina` (160) and `Bragadin` (114) are **one** Venetian press — Italian
  inflection (*stamperia Bragadina*). Same for `Vendramina`/`Vendramin`.
- Hebrew forms vary by patronymic and place epithet:
  `יצחק מפרוסטיץ` ~ `יצחק בן אהרן מפרוסטיץ` ~ `יצחק בן אהרן`.
- A trailing `מדפיס` ("printer") survives on some names.

Use the repo's `skills/entity-matching` decision procedure. This is the same
multilingual, cross-script problem as the places, but **harder**: there is no
`951`-equivalent normalised field and no gazetteer with QIDs. Ship a review queue
with per-row flags, human-in-the-loop, per this repo's convention. **A wrong
merge is worse than none.**

### Friedberg is on disk — and is the natural authority

The user asked about this. Ḥayyim Dov Ber Friedberg's survey is organised
**by town → press → active date range**, which is exactly the shape needed:

| file | title | pages |
|---|---|--:|
| `~/Downloads/Hebrewbooks_org_36965.pdf` | תולדות הדפוס העברי | 127 |
| `~/Downloads/Hebrewbooks_org_36967.pdf` | תולדות הדפוס העברי בפולניה | 202 |

Author metadata confirms `פרידברג, חיים דובעריש`. **Not yet processed, and not in
the repo** (`data/raw/` is git-ignored; symlink them as the Alma XML is, or
`git add -f`).

Three things to settle before touching them:

1. **Check for missing volumes.** 127 pages is likely one part of a multi-volume
   survey (the Italy/Levant and Central-Europe volumes may be separate). Search
   HebrewBooks before treating these two as complete coverage — the German and
   Italian presses are the bulk of this corpus and Poland is only one volume.
2. **These are scans → OCR/HTR on Hebrew print.** That is the expensive step.
   **Pilot and measure before quoting any cost, and get explicit approval for a
   budget before a full run** (CLAUDE.md, and the user's standing global rule).
   Report tokens/pages per unit and the price per million assumed.
3. Consider whether the *index* (town → press) is enough. Extracting only the
   structured back-matter may give most of the authority value for a fraction of
   the pages. **Ask the user before deciding scope.**

---

## Task 2 — Package and hand over the Kima donation

Everything to be given back to Kima already sits in `data/donations/` (read its
[README](../data/donations/README.md) first — it records what each file is and,
more importantly, what was **withdrawn** and why). **Nothing has been sent.** The
Kima API is read-only, so hand-off is manual, per `skills/kimatch/SKILL.md`
Stage 2. This task is the curation pass and the packaging — not new matching.

Set expectations before starting: the original hypothesis, that BHB's
German/Yiddish exonyms were missing from Kima, is **false**. Not one place in the
dataset is absent. The donation is therefore modest, and most of its value is in
the **corrections**, not the additions.

### What there is to give

| file / finding | rows | kind | state |
|---|--:|---|---|
| `variant_candidates.tsv` | 117 | new press spellings for places Kima has | 97 clean / 20 flagged |
| `coordinate_candidates.tsv` | 2 | fills gaps in existing Kima rows (Mezhirov 88897, Oleksinets 26660) | drafted, needs confirming |
| Lübeck GeoNames id | 1 | **correction** — Kima holds a wrong id | found, not written up |
| `ambiguous_targets.tsv` | 21 | not a donation; city-vs-ghetto notes for Kima | informational |
| `new_place_candidates.tsv` | 2 | **both withdrawn** — do not resurrect | closed |

Two things are corrections to Kima's own data rather than contributions from the
corpus, and they are the most useful part of the package:

- **Mezhirov, Kima 88897** — `WikiData_Id`, `Geoname_ID`, `lat` and `lon` are all
  NULL. `Q4288782` (Mezhyriv, Vinnytsia Oblast) supplies a QID and coordinates
  but has **no `P1566`**, so only the QID and coordinates can be donated, never a
  GeoNames id. Kima's own romanisation also carries the typo `Ukriane`; mention
  it, don't silently fix it.
- **Novyy Oleksinets, Kima 26660** — QID is NULL, but Kima *does* hold coordinates
  and GeoNames 698884. `Q4326561` (Kremenets Raion, Ternopil Oblast) sits **~40 m**
  from Kima's own coordinates, so this is confirmed geometrically, not by name —
  the strongest row in the set. No Wikidata item claims GeoNames 698884, so Kima
  can donate that id back to Wikidata in exchange. Also no `P1566` to take.
- **Lübeck** — Kima's GeoNames id `2159409` is **Lubeck, Australia**. The QID is
  correct; only the GeoNames id is wrong. This is the clearest single error the
  project found in Kima and belongs in the hand-off explicitly. (It is also why
  `convert_to_cost.py` must not load that id — see Task 3.)

### Steps

1. **Curate the 117 variants with the user.** A clean `review` flag means "no
   automated red flag", **not** "verified" — and the donations README lists five
   known-bad rows that survived all four filters (`קלעא` → Kella, `לייריאה` →
   Liria, the abbreviation `קק"ק`, and two multi-place strings). Those five are a
   floor on the error rate, not the whole of it. Walk the queue with the user;
   **a wrong variant donated to a gazetteer is worse than none**, because Kima
   feeds Wikidata downstream.
2. **Confirm Mezhirov and write up Lübeck** as a corrections file —
   `data/donations/corrections_to_kima.tsv`, same shape as the other donation
   tables: Kima id, field, current value, proposed value, evidence, confidence.
   Verify the Kima id and the QID programmatically before writing either row
   (trap 2 below; a draft Grodno row once pointed at an island in Japan).
3. **Decide the hand-off shape with the user, then ask Kima.** A TSV bundle plus
   a covering note is the default. Whether Kima wants variants as a spreadsheet,
   per-place, or in some form of their own is **their** call — ask before
   formatting for them. Kima is at <https://geo-kima.org>; the project has no
   contact address recorded, so **the user makes the approach** — do not mail
   anyone on their behalf.
4. **Record what was sent, when, and to whom** in `data/donations/README.md`, so
   a later session cannot re-donate the same rows. The README's current headline
   ("NOT yet donated") must be updated the moment anything goes out.

Leave `new_place_candidates.tsv` closed. Both rows were withdrawn on evidence
(Wekelsdorf is a BHB truncation of a dual Prague imprint; Belozerka is a
self-declared forged imprint, and not pre-1800 either). Re-proposing them would
repeat work already done and put bad data in front of Kima.

## Task 3 — Decide the contribution shape with the maintainers

The schema is settled and the converter runs; only the **delivery** is open.
`ULB-Darmstadt/cost-biblio-ds` is public.

```bash
gh api repos/ULB-Darmstadt/cost-biblio-ds/contents/src/models.py --jq .content | base64 -d
gh api repos/ULB-Darmstadt/cost-biblio-ds/contents/scripts/05_generate_load_files.py --jq .content | base64 -d
```

Note **both `collected_data.sql` and `data/data_preparation/06_curated/places_final.csv`
are Git LFS pointers** (121 MB and 390 MB) — not fetchable by a plain raw request,
so their real curated file cannot be inspected. The column names in
`convert_to_cost.py` were taken from what `05_generate_load_files.py` *reads*.

**Both questions were put to them on 13 Dec 2026** — see
[notes/email_sent_hackathon_data.md](../notes/email_sent_hackathon_data.md), sent to
Joëlle Weis, cc Péter Király. **Do not re-ask; wait for the answers**, and do not
pick either answer unilaterally in the meantime — the converter's defaults are fine
until they reply. If a reply has arrived, apply it and note it here:

1. **Namespacing.** `place_mappings.raw_string` is UNIQUE across *all* source
   libraries, so a bare `ווארשא` could collide with another project's row. We
   namespace `BHB:` by default; `--no-namespace` turns it off. One flag, one
   place to change.
2. **Delivery**: a PR of load CSVs, a SQL dump, or an upstream importer like
   their `src/importer_marcxml.py` (the closest precedent, since BHB is MARC).

---

## Task 4 — Smaller, well-defined items

- **Authors.** `authority_authors` / `author_mappings` are unpopulated. BHB
  `100 $a` would feed them; the converter has no author pass at all. Same
  one-row-per-QID + mapping pattern as places. Needs a name authority (VIAF/NLI)
  to be worth more than raw strings.
- **Nine places need a human to pick a GeoNames id** (`ambiguous_wikidata` in
  `geonames_reconciliation.tsv`): Wittenberg, Altdorf, Adrianople, Jena, Giessen,
  Kiel, Lübeck, Worms. In each pair the lower id is the settlement, but **do not
  apply that as a rule** — Naples/Napoli are consecutive ids, so the range is not
  a reliable tell.
- **Do not load Kima's GeoNames id for Lübeck** (`2159409` = Lubeck,
  **Australia**). The QID is correct; only the GeoNames id is wrong. The same
  error is a correction owed back to Kima — see Task 2.
- **Three places have no `country_qid`** (contested: Crimea). Left empty on
  purpose rather than coin-flipped.
- **Decide "Central Europe."** Still open, still a question for the group, not a
  technical one: BHB's largest presses are Venice, Amsterdam, Istanbul and
  Thessaloniki.

---

## Traps that cost time this session

1. **`profile_places.py` needs `--fold`** (above). Check `how` column
   distribution against `git show HEAD:data/derived/places_probe.tsv` if a
   regenerated probe looks worse.
2. **Verify a Kima id before writing it into a correction.** A draft Grodno row
   pointed at Kima 1241 = **Chichi Island, Japan** — the very error class it was
   fixing. Every target is now checked programmatically for name *and* QID.
3. **`raw_string` must be BHB's own `951` text**, not a Kima label or a form you
   reconstructed. Two rows initially carried hand-written Hebrew (`צופוט קלה`
   where BHB has `קלה`). Audited now; keep it that way.
4. **The `260 $f`→`$b` trap cannot be verified against today's NLI.** Current NLI
   records carry **no `$f` at all**, and their `$b` has been edited independently
   since (brackets expanded; printers replaced by `[מוציא לאור לא ידוע]`). The
   migration is only visible against the **old** BHB export, which the Margins
   merge report measured: new `$b` == old `$f` in 10,333 records vs old `$b` in
   304. A session re-checking against NLI would wrongly conclude the trap is not
   real. Internal evidence: 70.1% of `$b` values open with `דפוס` ("press of").
5. **Wikidata `P17` returns the full historical sequence of states** —
   Chufut-Kale lists seven. Drop statements with an end time (`P582`) and prefer
   `rank=preferred`; that leaves one country for 154 of 158 QIDs.
6. **Wikidata ids guessed from memory are wrong.** `Q170069` (guessed for Hrodna)
   does not exist; the city is `Q181376`, found via `wbsearchentities`. Search,
   never recall.
7. For a **single** id, `wbgetentities&ids=Q123` needs the `|` URL-encoded if you
   build the list by joining — an unencoded bare `|` silently returns `missing`.

## Standing conventions

- **Human-in-the-loop.** Nothing is auto-pushed to Kima; the API is read-only.
  Review queues carry per-row flags, where a clean flag means "no automated red
  flag", **not** "verified".
- **Verify before asserting.** Several claims were wrong on first pass this
  session *and* the last. Check Kima's Hebrew primary *and* the 150k-row variants
  table (`Kima-Variants-20250929.tsv`), not just the places CSV.
- Scripts are runnable standalone and state their caveats in the docstring.
- Large data stays out of git; track small curated tables with `git add -f`.
  `data/cost/bibliographic_records.csv` (5 MB) is git-ignored and regenerated.
- **Measure before quoting a cost; ask before any paid run.** Everything done so
  far is free — Wikidata and the NLI IIIF endpoint are both keyless. **Friedberg
  OCR is the first step that is not.**

## Deferred on purpose — do not start without asking

Measuring how much rematching the ULI bridge actually saves. It needs the DiJeSt
[BHB-Kima4Looker sheet](https://docs.google.com/spreadsheets/d/1VNOTNriRQEJbLAd6Y0r508yyYMkpVQHpu74u9qy2gao/edit)
cut to pre-1800 and joined on `uli_doc_number`. That sheet is the **matched
subset only** and spans mostly post-1800, so the overlap is unknown. The user
parked this deliberately.
