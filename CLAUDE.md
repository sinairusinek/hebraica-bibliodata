# Working notes for Claude in this repo

Read [README.md](README.md) and [docs/inherited-assets.md](docs/inherited-assets.md)
before doing anything with the data. The second one records what already exists, so
work is not rebuilt, and the traps that will silently corrupt the data.

## What this is

Dataset preparation for the **PCPS-CE Göttingen hackathon, 13–15 January 2027**
(COST CA23137): Hebrew- and Yiddish-script imprints printed before 1800, with places
reconciled to the Kima gazetteer and through it to Wikidata/GeoNames.

Target to integrate into: [cost-biblio-ds](https://github.com/ULB-Darmstadt/cost-biblio-ds)
(PostgreSQL). Its `authority_places` takes `wikidata_id`, `geonames_id`, lat/lon,
`preferred_name_en` — exactly what Kima supplies.

## Facts worth not re-deriving

- BHB pre-1800: **10,774 records**; 8,862 have an NLI Alma MMS id.
- Match places on MARC **`951 $a`** (normalised, present in BOTH scripts for
  10,773 records), **not** `260 $a` (transcribed, bracketed, press spellings).
- That makes the problem **208 distinct place pairs**, not 10,774 records.
- Exact-name probe vs Kima: 163/208 matched, 155 with a QID, **82.3% of records**.
  The 45 misses are mostly German variants (Fuerth, Koenigsberg, Dyhernfurth).
- Reproduce: `python3 scripts/profile_places.py -o data/derived/places_probe.tsv`

## Traps

1. **`260$f` → `260$b` migration.** In the 2025 export the old manufacturer
   subfield moved into the publisher slot. A naive `260b → 260b` merge relabels
   **printers as publishers**. Map old `$f` to the printer slot.
2. **`ghb` is German in Hebrew letters**, not Judeo-Arabic (Margins
   `bibliographic_units_and_marc.md` §11 has this wrong). All BHB local language
   codes mean "language X in Hebrew letters" — see `docs/variant-languages.md`.
3. **Exact name matching is not automatically safe at scale** — ambiguity,
   homographs, geographic implausibility. BHB `951` has no country field, so
   parent-first disambiguation is unavailable; the plausibility check must carry it.
   See `skills/kimatch/SKILL.md`.

## Conventions

- Large data stays out of git. `data/raw/` is ignored; the 353 MB Alma XML is a
  **symlink** into the Margins repo. Track small curated tables with `git add -f`.
- Scripts are runnable standalone and state their caveats in the docstring rather
  than hiding them. Keep that.
- The kimatch workflow is **human-in-the-loop** and never pushes to Kima; the Kima
  API is read-only. Donations are handed over manually.

## Spending

Anything that costs money (API calls, paid services) follows the global rule: pilot
and measure first, quote from measurement, get explicit approval before a full run.
