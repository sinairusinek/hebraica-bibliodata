# Draft email — hackathon data sample

**To:** joelle.weis@bnl.etat.lu
**Cc:** peter.kiraly@gwdg.de, kerstin.manninger@gmail.com
**Subject:** Göttingen Hackathon — data sample and description (Hebrew-script imprints, pre-1800)
**Attach:** `data/derived/bhb_sample.tsv` (200 rows, 199 with a Wikidata QID)
**Deadline:** 15 December 2026
**Status:** revised 13 Dec 2026 against the finished place matching (99.7%) and
the working `cost-biblio-ds` converter. Earlier version quoted 82.3% and described
the remaining places as unresolved. Revising it also surfaced four wrong matches
(Fürth among them, 406 records) which are now fixed — see docs/place-match-residue.md §10.

---

Dear Joëlle,

Following the 3 December meeting, here is the sample and description of the data I
would bring to Göttingen. I am cc'ing Péter and Kerstin, as part of this concerns
the reference dataset and its place authority.

**What it is.** The Bibliography of the Hebrew Book (BHB), as exported from the
National Library of Israel's Alma in 2025 and filtered to imprint dates up to 1800:
**10,774 records** of books printed in Hebrew script. The languages are Hebrew
(10,645 records) and Yiddish (841), but **Ladino is a substantial third** (292,
printed mainly at Venice, Istanbul and Salonica), alongside Judeo-Italian,
Judeo-Greek, Karaim and others. BHB uses its own local codes for these, each meaning
"language X in Hebrew letters", which have no MARC equivalent — worth flagging
early, since a naive read of the language field will mislabel them.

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
identifiers and coordinates. **That matching is now finished: 99.7% of records
(10,743 of 10,773) carry a place with coordinates**. The 200 distinct normalised
place strings collapse to **165 authority places, every one with a Wikidata QID**
and, where Wikidata has a `P1566`, a GeoNames id. (In the attached 200-record
sample, 199 of 200 rows carry a QID; the single blank is a Volhynian village
for which Kima holds coordinates but no QID — a gap in the gazetteer rather than a
matching failure, and one this project can now fill.)

I mention the route because it bears on how much to trust the result. A first pass
by exact name matching reached 82.3%; the gap to 99.7% was not fuzzy matching but
*folding* — diacritics and Hebrew matres lectionis — plus Kima's own variant table,
which already holds BHB's spellings because Kima ingested the same NLI authority
files. Every match was then checked by hand against a plausibility box and
Wikidata, which **found and corrected 26 wrong ones**. I would rather show you the
error class than claim a clean number, because the errors are instructive and two
kinds recur in any cross-script gazetteer matching:

- **Homographs across continents.** The Hebrew אלטונה (Altona, 120 records)
  resolved to **Altoona, Kansas**; ואדי אלחיגארה to **Guadalajara, Mexico**. A
  coordinate plausibility box catches these.
- **Collisions created by the normalisation itself**, which the box cannot catch.
  Folding Hebrew *matres lectionis* — necessary to reach 99.7% — makes פירט
  (Fürth) collide with פורת, a moshav in Israel, and the match was taken for
  **406 records**, the third-largest place in the corpus. Israel sits *inside* any
  plausibility box drawn for European printing, so the geometry looks fine. Three
  smaller cases behaved the same way (Köthen→Kutno, Adrianople→Dronfield,
  Kopyl→Cappel). I found these only last week, by auditing every folded match by
  hand rather than trusting the aggregate: of the 29 places that matched only
  after folding, **4 were wrong — a 14% error rate within that set, against
  essentially none among the exact matches.**

If the reference dataset does any transliteration-based matching, that second class
is worth knowing about: the normalisation that raises recall is also what
manufactures the false positives, and the usual geographic sanity check is blind to
them. All corrections are in the repository as a reviewed table, not as code.

`cost-biblio-ds` and its `authority_places` table take exactly what Kima supplies:
`wikidata_id`, `geonames_id`, `latitude`, `longitude`, `preferred_name_en`,
`country_qid`. Rather than describe this, **I have written the converter and it
runs**: BHB becomes a `source_libraries` row, with `place_mappings` holding the
Hebrew string against the canonical place, and it emits your load-file shape
(`source_libraries`, `authority_places`, `place_mappings`, `bibliographic_records`)
with the UNIQUE and foreign-key constraints asserted on every run. I took the column
names from what your `05_generate_load_files.py` reads, since the curated CSVs
themselves are Git LFS pointers and I could not inspect them — so the shape is an
inference from your code and may need a correction from you.

If that path is right, the contribution worth most to the group is probably not the
Hebrew books as such but the **Hebrew-script variants for places the reference
dataset already contains** — Prague, Kraków, Lublin, Fürth and so on — so that the
shared authority file can resolve names no Latin-script gazetteer covers.

The reconciliation also runs in the other direction, which I had not expected.
Checking BHB's places against Kima and Wikidata turned up gaps and errors in *those*
sources: two Kima records missing identifiers they could now be given, and a Kima
GeoNames id pointing at Lübeck, **Australia**. I intend to hand those back to the
Kima team. It seems worth saying because it suggests the reference dataset's own
place authority will gain from being matched against a Hebrew-script gazetteer, not
only the reverse.

**Three things I would like to check before January** — the first two for Péter or
Elizaveta, since they concern the reference dataset rather than my data:

1. **Delivery.** Would you prefer a pull request of load CSVs, a SQL dump, or an
   importer in the manner of your `src/importer_marcxml.py`? That last is the
   closest precedent, BHB being MARC, but it is more work on your side to review.
2. **Namespacing.** `place_mappings.raw_string` appears to be UNIQUE across all
   source libraries, so a bare Hebrew string such as `ווארשא` could collide with
   another project's row. I currently prefix `BHB:` and can turn that off with a
   flag — but it should match whatever convention you already follow, and I would
   rather not be the one to set it.
3. **Hebrew-script variants**: added to the existing authority entries, or kept as a
   parallel mapping table? Reversible now and awkward later, which is why I ask.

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
