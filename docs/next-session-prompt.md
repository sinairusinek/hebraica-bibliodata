# Prompt for the next session

Copy everything below the line into a new Claude Code session in this repo.

---

Repo: `~/Documents/GitHub/hebraica-bibliodata`, branch `master`, working tree
clean at `f596ecd`. Read `CLAUDE.md`, `README.md`, `docs/target-schema.md` and
`docs/place-match-residue.md` before changing anything — they record findings you
should not re-derive.

## Three tasks, in this order

### 1. GeoNames ↔ Wikidata reconciliation (do this first — it is self-contained)

**Our Wikidata ids are much more reliable than our GeoNames ids.** Treat Wikidata
as the authority and GeoNames as the thing to be checked and completed.

Of our 197 distinct places (`data/derived/places_probe.tsv`), 187 carry a valid
`Q…` id. Of those, **155 also carry a GeoNames id and 32 do not** (679 records
affected, led by Frankfurt an der Oder 229 and Altona 120).

Write `scripts/reconcile_geonames.py` that:

- **Verifies** the 155 existing GeoNames ids against Wikidata property **`P1566`**
  (GeoNames ID) and reports every disagreement — do not silently overwrite.
- **Derives** the missing 32 from `P1566`.
- Writes a curated table (suggest `data/curated/geonames_reconciliation.tsv`)
  with, per place: kima_id, QID, existing GeoNames id, Wikidata's GeoNames id,
  and a verdict (`agree` / `disagree` / `derived` / `absent_in_wikidata`).

Verified working method, keyless and free — no API key, no cost:

```bash
# single
curl -s "https://www.wikidata.org/w/api.php?action=wbgetclaims&entity=Q4024&property=P1566&format=json"
# batch, up to 50 ids per call
curl -s "https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q1630|Q2814|Q22690&props=claims&format=json"
```

Spot-checked results: `Q4024`→2925535, `Q1630`→2911296, `Q2814`→2911516,
`Q22690`→2994160, `Q43014`→6543229.

**Three traps, already found:**

1. **Some QIDs return two GeoNames ids** — `Q6837` (Wittenberg) gives
   `['6548975','7303020']`. A take-first rule is wrong; report the ambiguity and
   let a human pick, consistent with how this repo handles everything else.
2. **Kima's `WikiData_Id` column is dirty.** 1,622 of 48,124 rows hold a 9-digit
   number instead of a `Q…` id (their `VIAF_ID` is `NULL`, so the provenance is
   unclear), and 42 have leading whitespace. Validate with
   `re.fullmatch(r'Q\d+', v.strip())` before calling Wikidata. Only 2 of *our*
   places are affected and both are known problems (Ostrog, Mezhirov).
3. **Some of our QIDs point at an administrative unit, not a town** — e.g.
   `Grodno → Q673875 "Grodno (Poland : Powiat)"`. Flag those; a Powiat's GeoNames
   id is not the town's. This is the same class of error as §8 of
   `docs/place-match-residue.md`.

**Mezhirov** is the one place where Kima itself is incomplete: Kima 88897 has
neither QID nor coordinates. If Wikidata can supply both, that is a genuine
donation candidate — the only one found so far besides press spellings.

### 2. Extract printer/publisher from MARC `260`

Not done anywhere yet, and the converter needs it for
`bibliographic_records.other_publication_info`.

**The trap is in `CLAUDE.md` and it is the whole point:** in the 2025 Alma export
the old manufacturer subfield `260 $f` migrated into the publisher slot `260 $b`.
A naive `260b → publisher` mapping **relabels printers as publishers**. Map the
old `$f` to the printer slot. Verify against the raw record before trusting any
field, and state what you did in the script's docstring, per this repo's
convention.

### 3. Write the converter to `cost-biblio-ds` shape

Target schema is **settled and documented** in `docs/target-schema.md` — read it
rather than re-deriving. `ULB-Darmstadt/cost-biblio-ds` is **public**; the full
SQLAlchemy definition is at `src/models.py`:

```bash
gh api repos/ULB-Darmstadt/cost-biblio-ds/contents/src/models.py --jq .content | base64 -d
```

(`collected_data.sql` in that repo is a **Git LFS pointer** to a 121 MB dump, not
fetchable by a plain raw.githubusercontent request.) Their
`src/importer_marcxml.py` is the closest precedent for a MARC source — read it
before choosing an output format.

Emit load files in the shape their `scripts/05_generate_load_files.py` expects
(`places_authority.csv`, `places_mapping.csv` in `data/authority/`).

**Constraints that will break a naive load — all five are in `docs/target-schema.md`:**

- `authority_places.wikidata_id` is **UNIQUE**, but **23 QIDs are shared by more
  than one BHB place string** (Venice/Vnice, Thessaloniki/Tessaloniki). Emit
  **one row per QID** and send the several raw strings to `place_mappings`.
- `geonames_id` is **UNIQUE** and 27–32 places lack one → write **`NULL`, never
  `''`** (Postgres permits many NULLs, only one empty string).
- `place_mappings.raw_string` is UNIQUE across **all** source libraries.
- `language` is `String(20)` and **singular**; 1,829 BHB records are multilingual.
- `publication_date` is a real `Date`; BHB dates are often `[תק"ס 1800, בערך]`.
  Keep the verbatim string in `publication_date_string` and leave the Date NULL
  where the year is not certain.

**Exclude or flag the 14 forged imprints** (`data/derived/false_imprints.tsv`) —
NLI says the place or date is falsified and ~5 are not pre-1800 at all.
`scripts/make_sample.py` already shows the pattern via its `imprint_suspect`
column.

## Standing conventions in this repo

- **Human-in-the-loop.** Nothing is auto-pushed to Kima; the Kima API is
  read-only and donations are handed over manually. Ship review queues with
  per-row flags, where a clean flag means "no automated red flag", not "verified".
- **Verify before asserting.** Several claims this session were wrong on first
  pass — a place "absent from Kima" was present under its Hebrew or modern name;
  an exact string match put 120 Altona imprints in **Kansas**. Check the Hebrew
  primary *and* the variants table (`Kima-Variants-20250929.tsv`, 150k rows), not
  just the places CSV, before concluding anything is missing.
- Scripts are runnable standalone and state their caveats in the docstring.
- Large data stays out of git; track small curated tables with `git add -f`.
- Measure before quoting a cost, and ask before any paid run. Everything in these
  three tasks is free: Wikidata and the NLI IIIF endpoint are both keyless.

## Deferred on purpose — do not start without asking

Measuring how much rematching the ULI bridge actually saves. It needs the DiJeSt
[BHB-Kima4Looker sheet](https://docs.google.com/spreadsheets/d/1VNOTNriRQEJbLAd6Y0r508yyYMkpVQHpu74u9qy2gao/edit)
cut to pre-1800 and joined on `uli_doc_number`. That sheet is the **matched
subset only** and spans mostly post-1800, so the overlap is unknown. The user
parked this deliberately.
