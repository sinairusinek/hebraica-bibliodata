# hebraica-bibliodata

**Hebrew- and Yiddish-script imprints printed in Central Europe before 1800**, with
places reconciled to the [Kima historical gazetteer](https://geo-kima.org) and
through it to Wikidata and GeoNames.

Prepared for the **PCPS-CE Göttingen Hackathon, 13–15 January 2027** at GWDG
(COST Action CA23137, *Print Culture and Public Spheres in Central Europe 1500–1800*).

---

## The argument

Until 1800, Hebrew and Yiddish were European languages of print. Jewish books were
produced in Prague, Kraków, Lublin and Fürth — sometimes by Christian printers —
under the same regimes of privilege and censorship as other books. Yet they are
catalogued and studied apart: in separate databases, in a separate script.

This dataset asks what it takes to put them back in the picture, and what changes
when they are there:

1. **Integration.** What does it take to bring Hebrew-script imprints into the
   PCPS-CE reference dataset — another script, another calendar, another
   cataloguing tradition?
2. **Space.** Do the places of Hebrew and Yiddish printing coincide with the
   general centres of print, or form a distinct geography? How does it shift over time?
3. **Networks.** Where do Hebrew and non-Hebrew print meet — in printers, presses,
   places active in both?

---

## The data

**Source:** the Bibliography of the Hebrew Book (BHB), as exported from NLI Alma in
2025, filtered to imprint date ≤ 1800.

| | |
|---|--:|
| records | **10,774** |
| with an NLI Alma MMS id | 8,862 (82.3%) |
| with an imprint place (`260 $a`) | 10,771 |
| with a normalised toponym (`951 $a`) | 10,773 |
| distinct normalised places | **208** |

Coverage is Hebrew, Yiddish, Judeo-Italian, Judeo-Greek, Karaim and more — BHB's
own language codes all mean "language X in Hebrew letters" and do not exist in
MARC. See [docs/variant-languages.md](docs/variant-languages.md).

---

## Place reconciliation

BHB field **`951 $a`** already carries a normalised toponym in *both* Hebrew and
romanised form. That collapses the matching problem from 10,774 records to **208
distinct place pairs** — small enough to curate by hand where it matters.

Use `951`, not `260 $a`: the latter is the transcribed imprint, with brackets,
punctuation and press-specific spellings (ויניציאה, ‎[ויניציאה], ‎ויניציאה.).

A floor-level probe — exact name, country gloss stripped — against Kima's 48,128 places:

| | |
|---|--:|
| distinct place pairs | 208 |
| exact name match to Kima | 163 |
| …carrying a Wikidata QID | 155 |
| **records covered** | **8,870 / 10,773 = 82.3%** |

```bash
python3 scripts/profile_places.py -o data/derived/places_probe.tsv
```

The 45 unmatched pairs are overwhelmingly German spelling variants — *Fuerth*,
*Koenigsberg*, *Dyhernfurth*, *Frankfort on the Main*, *Sulzbach*, *Offenbach* —
which is what the kimatch cascade exists to resolve. **82.3% is a floor, not a
ceiling.**

> **Exact matching is not automatically safe.** At scale it yields silent false
> positives through ambiguity (one spelling registered on several Kima places),
> homographs, and geographic implausibility. BHB `951` is a bare settlement name
> with no country field, so parent-first disambiguation is unavailable here; the
> plausibility check has to do that work. See the warning in
> [skills/kimatch/SKILL.md](skills/kimatch/SKILL.md).

### Running the cascade

The [kimatch](https://github.com/sinairusinek/Kimatch) skill is vendored into
[skills/kimatch/](skills/kimatch/) with a job config for this dataset,
[jobs/bhb_imprints.json](skills/kimatch/jobs/bhb_imprints.json). It is
**human-in-the-loop**: it ranks candidates, a human confirms, and it never pushes
to Kima (the Kima API is read-only). The engine itself lives in the Kimatch repo.

---

## Target: `cost-biblio-ds`

The hackathon's reference dataset is
[ULB-Darmstadt/cost-biblio-ds](https://github.com/ULB-Darmstadt/cost-biblio-ds) —
PostgreSQL, built from LTNL, VD17, SKC, NLL, CNB, SNK and e-rara.

Its `authority_places` table takes exactly what Kima supplies:

| `authority_places` | supplied by Kima |
|---|---|
| `wikidata_id` | `WikiData_Id` |
| `geonames_id` | `Geoname_ID` |
| `latitude` / `longitude` | `lat` / `lon` |
| `preferred_name_en` | `primary_rom_full` |
| `country_qid` | derivable from the gloss / Wikidata |

So the integration path is clean: BHB becomes a new `source_libraries` row, its
records go into `bibliographic_records`, and `place_mappings` carries the raw
Hebrew string → canonical place. **Kima's Hebrew-script variants are the
contribution** — they let the shared authority file resolve names no Latin-script
gazetteer covers.

---

## Layout

```
data/raw/        large exports — git-ignored; the 353 MB Alma XML is symlinked
data/derived/    generated tables; only small curated ones are tracked
scripts/
  profile_places.py     place profiling + Kima exact-match probe
  from-margins/         BHB extraction, NLI harvest (paths need repointing)
  from-triaspora/       BHB↔NLI and MARC 510$c matching logic
skills/kimatch/  vendored match-and-donate workflow + this dataset's job config
docs/
  inherited-assets.md   what this repo inherits, with provenance and traps
  variant-languages.md  BHB's non-standard language codes
  BHB_merge_report_margins.md
```

**Read [docs/inherited-assets.md](docs/inherited-assets.md) first.** It records
what already exists (including a BHB–Kima linking in Google Sheets, from the
DiJeSt project) so the hackathon does not rebuild it, and two traps that will
corrupt the data if ignored — notably the `260 $f` → `260 $b` migration, which
relabels printers as publishers on a naive merge.

---

## Status and open questions

Done: source data assembled, place profiling, Kima probe, target schema identified.

Open:

1. Extract **printer/publisher** from `260` — honouring the `$f` → `$b` trap.
2. Run the kimatch cascade over the 45 unmatched pairs.
3. Bridge ULI `doc_number` ↔ Alma MMS ↔ `bhb_id` to reuse the existing DiJeSt
   BHB–Kima sheets rather than rematching.
4. **Define "Central Europe."** BHB's largest imprint places are Venice, Amsterdam,
   Istanbul and Thessaloniki — a Jewish print geography that does not respect the
   Action's boundaries. Whether to filter to the Action's remit or carry the whole
   set and let the comparison show the difference is a question for the group.
5. Agree the contribution shape with the `cost-biblio-ds` maintainers.

## Licence and credit

BHB records are the National Library of Israel's; terms to confirm before
redistribution. Kima is CC-BY. Code here is MIT.

Sinai Rusinek, Elijah Lab, University of Haifa.
