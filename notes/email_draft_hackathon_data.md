# Draft email — hackathon data sample

**To:** joelle.weis@bnl.etat.lu
**Cc:** peter.kiraly@gwdg.de, kerstin.manninger@gmail.com
**Subject:** Göttingen Hackathon — data sample and description (Hebrew-script imprints, pre-1800)
**Attach:** `data/derived/bhb_sample.tsv` (200 rows)
**Deadline:** 15 December 2026

---

Dear Joëlle,

Following the 3 December meeting, here is the sample and description of the data I
would bring to Göttingen. I am cc'ing Péter and Kerstin, as part of this concerns
the reference dataset and its place authority.

**What it is.** The Bibliography of the Hebrew Book (BHB), as exported from the
National Library of Israel's Alma in 2025 and filtered to imprint dates up to 1800:
**10,774 records** of books printed in Hebrew script. The languages are Hebrew and
Yiddish for the most part, but also Judeo-Italian, Judeo-Greek, Karaim and others —
BHB uses its own language codes, all meaning "language X in Hebrew letters", which
have no MARC equivalent.

The attached sample is 200 records with the fields I would contribute. The full set
is MARC, and I can supply it in whatever shape is most useful.

**Structure.** Each record carries a BHB identifier, an NLI Alma MMS id where one
exists (8,862 of 10,774), title and author in Hebrew script, the imprint as
transcribed, a printer or publisher statement, the date as printed (often in Hebrew
letters) alongside a normalised year, and a language code.

**Places, which is where I think it connects to the reference dataset.** BHB
carries a normalised toponym in *both* Hebrew and romanised form for 10,773 of the
10,774 records. That reduces the whole dataset to **208 distinct places**, which is
small enough to curate properly rather than approximately.

I have matched those against [Kima](https://geo-kima.org), a historical gazetteer
of Hebrew-script place names (c. 48,000 places) which carries Wikidata and GeoNames
identifiers and coordinates. A deliberately conservative first pass — exact name
matching only — resolves 163 of the 208 places, covering **82.3% of records**, and
155 of those come with a Wikidata QID. The remainder are mostly German spelling
variants (Fuerth, Koenigsberg, Dyhernfurth, Frankfort on the Main), which a
phonetic matching cascade should take care of before January.

I looked at `cost-biblio-ds` and its `authority_places` table takes exactly what
Kima supplies: `wikidata_id`, `geonames_id`, `latitude`, `longitude`,
`preferred_name_en`. So the obvious path is for BHB to become a `source_libraries`
entry, with `place_mappings` holding the Hebrew string against the canonical place.
If that is right, the contribution that may be worth most to the group is not the
Hebrew books as such but the **Hebrew-script variants for places the reference
dataset already contains** — Prague, Kraków, Lublin, Fürth and so on — so that the
shared authority file can resolve names no Latin-script gazetteer covers.

**Two things I would like to check before January**, mainly for Péter:

1. Is there a preferred exchange format for an incoming dataset — the curated CSVs
   under `06_curated/`, or something else? I would rather match your pipeline than
   invent a shape.
2. How are places currently reconciled, and would you want Hebrew-script variants
   added to the existing authority entries, or kept as a parallel mapping table? I
   am asking because this is reversible now and awkward later.

**One open question for the group, which is really a research question.** BHB's
largest imprint places are Venice, Amsterdam, Istanbul and Thessaloniki. Jewish
print geography does not respect the Action's boundaries, and Central European
Hebrew printing (Prague, Kraków, Lublin, Fürth, Sulzbach, Dyhernfurth, Zholkva) is
a subset of a wider network. Whether to filter to the Action's remit or to carry
the whole set and let the comparison show the difference seems to me worth deciding
together rather than by me in advance — and it bears directly on the mapping
group's questions.

**Research question**, broadly: do the places of Hebrew and Yiddish printing
coincide with the general centres of print in the dataset, or form a distinct
geography — and where do the two meet, in printers, presses, or towns active in both?

Working notes and code are at
https://github.com/sinairusinek/hebraica-bibliodata, and I will keep them current
as preparation continues.

I am glad to be joining, and looking forward to Göttingen.

Best wishes,
Sinai

---
Dr. Sinai Rusinek
Project lead and DH consultant, Elijah Lab, University of Haifa
