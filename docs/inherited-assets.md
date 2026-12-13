# What this repo inherits, and from where

Audit done 13 Dec 2026, before any new work. The point is to record what already
exists so the hackathon does not rebuild it, and to be honest about what does not.

## 1. BHB pre-1800 MARC — Margins repo (copied here)

`data/raw/bhb_new_le1800.jsonl.gz` — **10,774 records**, lossless JSONL from the
2025 Alma MARCXML export of the Bibliography of the Hebrew Book, filtered to
008 date <= 1800. Key: `bhb_id` (035 `(BHB)nnnnnn`, leading zeros stripped).

- **8,862 of 10,774 (82.3%)** carry an NLI Alma MMS id (`nli_mms_id`).
- The full 353 MB source XML is **symlinked**, not copied: `data/raw/bhb_alma_export.xml`.
- Provenance and the old-TSV comparison: `docs/BHB_merge_report_margins.md`.

**Trap carried over from the merge report:** in the new export, old `260$f`
(manufacturer) migrated into `260$b` (publisher). A naive `260b -> 260b` merge
relabels printers as publishers. Map old `260f` to the printer slot.

## 2. BHB <-> NLI concordance — Triaspora (code copied, no data file)

There is **no standalone concordance file to copy.** Triaspora derives the link at
runtime from the same Margins JSONL (`bhb_id` -> `nli_mms_id`), and adds a useful
extra rule for *other* catalogues: MARC **510 $c** citing "Bibliography of the
Hebrew Book" yields a `bhb_510` match (UB Basel does this).

`scripts/from-triaspora/match_catalogues.py` holds that logic. Its path constants
still point at `~/Documents/GitHub/Margins/BHB/` and need repointing to `data/raw/`.

Worth knowing from Triaspora's wider harvest (24 institutions, pre-1800
Hebrew-script): BHB contributed **902 strong candidates absent from the NLI
language harvests**, and its records were not all reachable from NLI alone.

## 3. BHB <-> Kima place linking — DiJeSt, in Google Sheets (NOT yet in git)

This is the asset the hackathon plan depends on, and it **does exist**, as
remembered — in Drive, not in any repo:

| Sheet | Rows | Link |
|---|--:|---|
| BHB-Kima | 107,979 | https://docs.google.com/spreadsheets/d/1IFiSMrJhk3g0yiMtNK6ifguo3Lm0cMOZLhIOiEHYOiE/edit |
| BHB-Kima4Looker | 107,979 | https://docs.google.com/spreadsheets/d/1VNOTNriRQEJbLAd6Y0r508yyYMkpVQHpu74u9qy2gao/edit |

Backing the Looker/Data Studio report:
https://datastudio.google.com/u/0/reporting/73a17dcc-f092-4dec-8c57-58b606862b2d

Columns (4Looker): `Kima-ID` (`https://data.geo-kima.org/Place/<n>`), `geometry`,
`lat`, `lng`, `Title`, `Place` (Hebrew, e.g. `ורצ'לי (איטליה)`),
`_ - primary_rom_full` (romanised, `Vercelli (Italy)`), `Language`, `Creator`,
`Author`, subtitle, `Year`, and an NLI ULI `uri`.

**Two limits, stated rather than assumed:**
1. Every row carries a Kima ID — the sheet is the **matched subset**, so it does
   not record what failed to match. Unmatched imprint places must be recomputed.
2. It spans **all of BHB, mostly post-1800** (top rows are 1960s–90s). The
   pre-1800 slice is a subset and has to be cut out and counted.
3. It joins on an NLI **ULI `doc_number`** (old Aleph `MBI01`), not on the Alma
   MMS id or `bhb_id` used by the files in `data/raw/`. **The join key needs
   bridging** before the two halves can be combined.

The related mapping sheet `mapping-nli10-dijest` has a BHB tab with a
`halfnormalized toponym` column covering 106,881 rows:
https://docs.google.com/spreadsheets/d/13l4WzzmImoxJXwljZB_bYuDvMXW3I4G05SUpxs-bfjg/edit

## 4. Kima gazetteer with derived Wikidata — Kimatch repo

`~/Documents/GitHub/Kimatch/20250126KimaPlacesCSVx.csv` — **48,128 places** with
`WikiData_Id`, `Geoname_ID`, `VIAF_ID`, `NAF_ID`, `MAZAL_ID`, `lat`, `lon`, and
Hebrew / romanised / Arabic primary forms. Plus `Kima-Variants-20250929.tsv`.

So Kima -> Wikidata needs no new work: it is a column. The matching engine
(cascade, phonetics, parent-first hierarchy) is the `kimatch` CLI; there is also a
`kimatch` skill for the human-in-the-loop donate workflow.

Newer exports sit in `~/Downloads` (`20251015 Kima places.zip`, Sept 2025 xlsx).

## 5. BHB local language codes — Kimatch (copied here)

`docs/variant-languages.md`. BHB's own codes all mean "language X in Hebrew
letters": `ghb`/`geb` German, `jit` Judeo-Italian, `jgk` Judeo-Greek, `kar`
Karaim, `hta` Karaite Tatar, `hgr` Georgian, `rbb` typo for `jrb`. MARC has no
`ghb`. NLI also misuses standard codes (`tat` = Judeo-Tat, `tgk` = Judeo-Bukharic).

Relevant to the Göttingen argument: **German printed in Hebrew letters is coded
`ghb` by BHB and `yid`/`heb` by NLI** — at NLI, of ~3,450 pre-1800 German-coded
printed records, exactly 1 is Hebrew script.

Known erratum to fix if reused: Margins `bibliographic_units_and_marc.md` §11
mislabels `heb|ghb` as Judeo-Arabic; it is German in Hebrew letters.

## What is therefore genuinely still to do

1. Extract imprint place + printer from BHB MARC `260` (`$a` place, old `$f` ->
   printer) for the 10,774 pre-1800 records. **Not yet done anywhere.**
2. Bridge the ULI `doc_number` <-> Alma MMS <-> `bhb_id` keys, to reuse the
   DiJeSt Kima links instead of rematching from scratch.
3. Cut the pre-1800 slice of BHB-Kima; measure matched vs unmatched.
4. Rematch the remainder with `kimatch`, carrying Kima's `WikiData_Id`.
5. Filter to Central Europe and shape the export to the PCPS-CE data model
   (which we have not yet seen — ask the organisers for the schema).

---

## Addendum (2026-12-13): the ULI ↔ Alma ↔ bhb_id bridge is built

Item 2 of "what is genuinely still to do" is **done**, and it needed no network
access. `scripts/build_bridge.py` → `data/curated/id_bridge.tsv`.

**The key is derivable, not lookup-based.** NLI's Alma records keep the legacy
Aleph number in MARC `035 $a` as `(IsJJNL)<9 digits>NNL01-Aleph`, and those nine
digits are the middle of the MMS id:

```
99 <9-digit Aleph/ULI doc_number> 0205171
   990018499160205171  ->  001849916
```

Verified against NLI's own `035` for both records fetched from the keyless IIIF
endpoint. That matters because **the old ULI Aleph endpoint is dead** —
`uli.nli.org.il/F?...local_base=MBI01` returns **HTTP 404** (confirmed again
today), so no lookup route exists; only derivation.

**Coverage:**

| | records |
|---|--:|
| total pre-1800 | 10,774 |
| carry `bhb_id` + BHB's own Alma id | 10,774 (100%) |
| carry an NLI catalogue MMS id | 8,862 |
| → **ULI doc_number derived** | **8,469 (78.6%)** |
| → Alma-native MMS (`997…5171`), never had an Aleph number | 393 |
| no NLI record at all | 1,912 |

**Two caveats for whoever does the join:**

1. **Many-to-one.** 8,469 rows share only 8,271 distinct doc_numbers: 175
   doc_numbers belong to 2+ BHB records (multi-volume sets, or editions BHB
   separates and NLI merges). Deduplicate before joining or the join fans out.
2. The 393 Alma-native records are **not** a derivation failure — they never had
   an Aleph doc_number, so no bridge to DiJeSt can exist for them.

So up to 78.6% of the pre-1800 slice can in principle reuse the DiJeSt Kima
links instead of being rematched. How much that actually saves is still unknown:
the DiJeSt sheet is the *matched subset* only (limit 1 above), and we have not
yet cut its pre-1800 rows to see the overlap.
