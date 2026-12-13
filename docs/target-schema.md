# `cost-biblio-ds` target schema — read from the repo, not guessed

Last updated 2026-12-13. Source:
[ULB-Darmstadt/cost-biblio-ds](https://github.com/ULB-Darmstadt/cost-biblio-ds)
`src/models.py` (SQLAlchemy, PostgreSQL). **The repo is public** — the schema did
not need to wait on the organisers. Only the *contribution shape* does.

Fetch the authoritative copy:

```bash
gh api repos/ULB-Darmstadt/cost-biblio-ds/contents/src/models.py --jq .content | base64 -d
```

Note `collected_data.sql` in that repo is a **Git LFS pointer** to a 121 MB dump,
not readable by a plain raw.githubusercontent fetch.

## Tables we write to

| table | what BHB supplies |
|---|---|
| `source_libraries` | one new row: BHB (`code` ≤ 20 chars, unique) |
| `bibliographic_records` | the 10,774 imprints |
| `authority_places` | the ~197 distinct places, via Kima |
| `place_mappings` | raw Hebrew/romanised string → canonical place |
| `authority_authors` + `author_mappings` | BHB `100 $a`, if we do authors |
| `subjects` | not populated by us |

## `bibliographic_records` — the column mapping

| column | type | from BHB |
|---|---|---|
| `title` | Text | `245 $a` |
| `subtitle` | Text | `245 $b` |
| `place_of_publication` | Text | **`260 $a` raw** (the transcribed form) |
| `publication_date` | Date | derive from `year_008`; many are approximate |
| `publication_date_string` | String(**100**) | `260 $c` verbatim |
| `other_publication_info` | Text | `260 $b` printer/publisher |
| `language` | String(**20**) | `041 $a` — **one code only; BHB has 1,829 multilingual records** |
| `edition` | Text | `250 $a` |
| `identifier` | String(**100**) | `bhb_id`, or the Alma MMS id |
| `type_of_piece` | String(50) | from leader/008 |
| `place_id` | FK | resolved Kima place |
| `raw_data` | JSON | **the whole MARC record — use this, nothing is lost** |

## Constraints that bite

These are real and must be handled, not discovered during a load:

1. **`authority_places.wikidata_id` is UNIQUE.** But **23 QIDs are shared by more
   than one BHB place string** (`Venice`/`Vnice`, `Mantua`/`Mantoua`/`Nantova`,
   `Thessaloniki`/`Tessaloniki`, `Frankfort on the Main`/`…main`). A row per BHB
   string violates the constraint. **One `authority_places` row per QID; the
   several raw strings go to `place_mappings`.** That is exactly what the mapping
   table is for.
2. **`authority_places.geonames_id` is UNIQUE** and **27 of our places have a QID
   but no GeoNames id**. Write `NULL`, never `''` — Postgres allows many NULLs
   under a UNIQUE constraint but only one empty string.
3. **`place_mappings.raw_string` is UNIQUE** across the whole table, shared with
   every other source library. A bare `ווארשא` could collide with another
   project's row. Decide with the maintainers whether to namespace it.
4. **`language` is String(20) and singular.** BHB's 1,829 multilingual records
   cannot be represented; either take `041 $a` first and keep the rest in
   `raw_data`, or propose a `record_language_association` table.
5. **`publication_date` is a real `Date`.** BHB dates are often `[תק"ס 1800, בערך]`
   — approximate, bracketed, or a range. Do not fabricate a day/month: keep the
   verbatim string in `publication_date_string` and leave `publication_date` NULL
   where the year is not certain. **And exclude the 14 forged imprints**
   (`data/derived/false_imprints.tsv`) or flag them — ~5 are not pre-1800 at all.

## What still needs the organisers

Only the **contribution shape**: whether BHB arrives as a pull request of load
CSVs (their `scripts/05_generate_load_files.py` writes
`places_authority.csv` / `places_mapping.csv` into `data/authority/`), as a SQL
dump, or as an upstream importer like their `src/importer_marcxml.py`. Since BHB
is MARC, `importer_marcxml.py` is the closest precedent and worth reading before
proposing anything.
