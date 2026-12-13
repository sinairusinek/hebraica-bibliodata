# hebraica-bibliodata

**Hebrew-script imprints printed before 1800** — in Hebrew, Yiddish, Ladino and the
other Jewish languages written in Hebrew letters — with places reconciled to the
[Kima historical gazetteer](https://geo-kima.org) and through it to Wikidata and
GeoNames.

The hackathon's frame is Central Europe, but the dataset is not cut
geographically, and the Jewish languages do not respect that frame. The largest
Ladino press here is **Venice** (97 records), ahead of Istanbul (58) and Salonica
(50), with Amsterdam (31) fourth — so Ladino printing is not a separate Ottoman
story that can be filtered off. Keeping these places in is deliberate: the
Central-European presses are not legible as a network without the places their
books, printers and type travelled to.

Prepared for the **PCPS-CE Göttingen Hackathon, 13–15 January 2027** at GWDG
(COST Action CA23137, *Print Culture and Public Spheres in Central Europe 1500–1800*).

---

## The argument

Until 1800, Hebrew, Yiddish and Ladino were European languages of print. Jewish books were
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
| …after folding spelling variants | **197** |

Languages, counted from `041 $a` over this slice (1,829 records are
multilingual, so these overlap):

| | records | |
|---|--:|---|
| Hebrew `heb` | 10,645 | 98.8% |
| Yiddish `yid` | 841 | 7.8% |
| **Ladino (Judeo-Spanish) `lad`** | **292** | **2.7%** |
| Judeo-Italian `jit` | 48 | BHB local code |
| Judeo-Arabic `jrb` | 8 | |
| Judeo-Greek `jgk`, Judeo-Provençal `hpv`, Judeo-Persian `jpr`, Karaim | 1–2 each | |

Ladino is the **third language of this corpus** and one of only four Jewish
languages with a real MARC code (`heb`, `yid`, `lad`, `jrb`); BHB's own codes
cover the rest and all mean "language X in Hebrew letters". Its presses are
Venice (97), Istanbul (58), Salonica (50), Amsterdam (31) and Livorno (26) —
much of it set in Rashi letters, which no Latin-script catalogue indexes.

These are **floors**: NLI gives no code at all to Judeo-Italian, Judeo-Greek,
Western Yiddish or Judeo-Provençal, coding such books as the co-territorial
language or as `heb`. Reproduce with `python3 scripts/profile_languages.py`;
detection heuristics in [docs/variant-languages.md](docs/variant-languages.md).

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

The 45 unmatched pairs are overwhelmingly spelling variants — *Fuerth*,
*Koenigsberg*, *Frankfort on the Main* — not missing places.

The largest single miss was not German: **שלוניקי / Thessaloniki, 363 records**,
a major Ladino press. It turned out to be a pure string artifact — Kima has it as
`Thessalonikē` (macron on eta) and `סלוניקי` (samekh, not shin), id 103, `Q17151`.

Folding diacritics and the Hebrew *matres lectionis* lifts coverage from
**82.3% to 94.3%** with no fuzzy matching at all:

```bash
python3 scripts/profile_places.py --fold
```

And the 11 that still miss are **all already in Kima** — under a qualified name
(Sulzbach-Rosenberg, Offenbach am Main), or under the modern official name where
BHB has the German/Yiddish exonym (Dyhernfurth → Brzeg Dolny, Danzig → Gdańsk,
Poryck → Pavlivka). Excluding the 29 records that name no place (`S. l.`,
`Russia-Poland`), the real ceiling is **99.7%**.

Kima's *variant* table settles it: **38 of the 45 misses (1,851 records) resolve
against spellings Kima already holds**, contributed by NLI/NILA. The two places that still looked
absent were both retired by checking NLI's MARC: one is a dual imprint whose
second place BHB truncated away, the other an imprint NLI flags as **falsified**
and really c. 1830. **Not one place in this dataset is missing from Kima.**

So Hebrew-script toponyms are **not** this project's contribution to the
gazetteer — that assumption was wrong. What remains is a set of press spellings:
[data/donations/](data/donations/README.md).

**82.3% was a floor set by byte equality, not by Kima's coverage.** Full
resolution table, with QIDs: [docs/place-match-residue.md](docs/place-match-residue.md).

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
2. Run the kimatch cascade over the 11 still-unmatched pairs (was 45; folding and
   variant lookup resolved the rest — see [docs/place-match-residue.md](docs/place-match-residue.md)).
3. ~~Bridge ULI `doc_number` ↔ Alma MMS ↔ `bhb_id`~~ — **done** (`scripts/build_bridge.py`,
   8,469 of 10,774 records, 78.6%; the key is derivable from the MMS id, so no
   lookup is needed — the old ULI Aleph endpoint is dead). Whether this actually
   saves rematching is still open: the DiJeSt sheet is the matched subset only.
4. **Reconcile GeoNames against Wikidata.** Our Wikidata ids are far more
   reliable than our GeoNames ids: of the 187 matched places with a valid QID,
   only 155 carry a GeoNames id and **32 (679 records) have none**. Verify the
   155 against Wikidata `P1566` and derive the missing 32 from it. Note some QIDs
   return two GeoNames ids (e.g. `Q6837` Wittenberg), so a take-first rule is not
   safe. See [docs/target-schema.md](docs/target-schema.md) for why this matters
   at load time (`geonames_id` is UNIQUE).
5. **Define "Central Europe."** BHB's largest imprint places are Venice, Amsterdam,
   Istanbul and Thessaloniki — a Jewish print geography that does not respect the
   Action's boundaries. Whether to filter to the Action's remit or carry the whole
   set and let the comparison show the difference is a question for the group.
6. Agree the contribution shape with the `cost-biblio-ds` maintainers — the
   schema itself is settled ([docs/target-schema.md](docs/target-schema.md));
   only the delivery format is open.

## Licence and credit

BHB records are the National Library of Israel's; terms to confirm before
redistribution. Kima is CC-BY. Code here is MIT.

Sinai Rusinek, Elijah Lab, University of Haifa.
