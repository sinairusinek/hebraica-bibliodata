# hebraica-bibliodata

Bringing Hebrew- and Yiddish-script imprints printed in Central Europe before 1800
into a shared bibliographical dataset, with places reconciled to the
[Kima historical gazetteer](https://geo-kima.org) and through it to Wikidata.

Work for the **PCPS-CE Göttingen hackathon, 13–15 January 2027**
(COST Action CA23137, *Print Culture and Public Spheres in Central Europe 1500–1800*).
Proposal: `Hackathon_Gottingen_proposal_Rusinek.md` in `~/Mazkirishi`, and as a
[Google Doc](https://docs.google.com/document/d/16JfW3QKaZoZsWRVWnJ9aL5nI4UA9QKqKzYdeIBKXg-s/edit).

## The argument

Until 1800, Hebrew and Yiddish were European languages of print. Jewish books were
produced in Prague, Kraków, Lublin and Fürth, sometimes by Christian printers,
under the same regimes of privilege and censorship as other books — yet they are
catalogued and studied apart. This dataset tests what it takes to put them back in
the picture.

## Source

The **Bibliography of the Hebrew Book (BHB)**, as exported from NLI Alma in 2025,
filtered to imprint date ≤ 1800: **10,774 records**, of which 8,862 carry an NLI
MMS id. The full inventory of what this repo inherits, with provenance and traps,
is in **[docs/inherited-assets.md](docs/inherited-assets.md)** — read that first.

## Place reconciliation: where it stands

BHB field **951 `$a`** already carries a normalised toponym in *both* Hebrew and
romanised form, for 10,773 of 10,774 records. That collapses the matching problem
from 10,774 records to **208 distinct place pairs**.

A floor-level probe (exact name, country gloss stripped) against Kima's 48,128
places:

| | |
|---|--:|
| distinct place pairs | 208 |
| exact name match to Kima | 163 |
| …of which carry a Wikidata QID | 155 |
| **record coverage** | **8,870 / 10,773 = 82.3%** |

Reproduce with `python3 scripts/profile_places.py -o data/derived/places_probe.tsv`.

The 45 unmatched pairs are overwhelmingly German spelling variants — *Fuerth* for
Fürth, *Koenigsberg*, *Dyhernfurth*, *Frankfort on the Main*, *Sulzbach* — which is
precisely what the [kimatch](https://github.com/sinairusinek/Kimatch) cascade
(phonetic, variant table, parent-first hierarchy) is built to resolve. So 82.3% is
a floor, not an estimate of the achievable rate.

## Layout

```
data/raw/        # large exports, git-ignored; BHB Alma XML is symlinked
data/derived/    # generated tables; only small curated ones are tracked
scripts/         # this project's code
  from-margins/     # inherited BHB extraction / NLI harvest (paths need repointing)
  from-triaspora/   # BHB↔NLI and 510$c matching logic
docs/            # provenance, language codes, merge report
```

## Still to do

1. Extract imprint place *and printer* from `260` — note the `260$f` → `260$b`
   migration trap documented in the merge report; map old `$f` to the printer slot.
2. Bridge ULI `doc_number` ↔ Alma MMS ↔ `bhb_id`, to reuse the existing DiJeSt
   BHB–Kima sheets rather than rematching from scratch.
3. Run the kimatch cascade over the 45 unmatched place pairs.
4. Define "Central Europe" and filter — a decision to take with the organisers.
5. Shape the export to the PCPS-CE data model. **We have not seen the schema yet;
   ask the organisers for it.**
