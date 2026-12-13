# Draft email — hackathon data sample

**To:** joelle.weis@bnl.etat.lu
**Cc:** peter.kiraly@gwdg.de, kerstin.manninger@gmail.com
**Subject:** Göttingen Hackathon — data sample and description (Hebrew-script imprints, pre-1800)
**Attach:** `data/derived/bhb_sample.tsv` (200 rows, 199 with a Wikidata QID)
**Deadline:** 15 December 2026
**Status:** revised 13 Dec 2026 — updated to the finished place matching (99.7%)
and the working converter, then **cut by a third**; the detail on matching method
and error rates belongs in the repo, not the email. Earlier version quoted 82.3%.
Revising it also surfaced four wrong matches (Fürth, 406 records) now fixed — see
`docs/place-match-residue.md` §10.

---

Dear Joëlle,

Following the 3 December meeting, here is the sample and description of the data I
would bring to Göttingen. I am cc'ing Péter and Kerstin, as part of this concerns
the reference dataset and its place authority.

**What it is.** The Bibliography of the Hebrew Book (BHB), exported from the
National Library of Israel's Alma in 2025 and filtered to imprint dates up to 1800:
**10,774 records** of books printed in Hebrew script — Hebrew (10,645) and Yiddish
(841), but also Ladino (292), Judeo-Italian, Judeo-Greek and Karaim. BHB codes these
with its own local values, each meaning "language X in Hebrew letters", with no MARC
equivalent; a naive read of the language field will mislabel them.

The attached sample is 200 records with the fields I would contribute: a BHB
identifier, an NLI Alma MMS id where one exists (8,862 of 10,774), title and author
in Hebrew script, the imprint as transcribed, a printer or publisher statement, the
date as printed (often in Hebrew letters) alongside a normalised year, and a
language code. The full set is MARC, and I can supply it in whatever shape suits.

**Places, which is where I think it connects to the reference dataset.** BHB
carries a normalised toponym in *both* Hebrew and romanised form for 10,773 of the
10,774 records, which reduces the dataset to **208 distinct places** — small enough
to curate properly rather than approximately. I have matched those against
[Kima](https://geo-kima.org), a gazetteer of Hebrew-script place names (c. 48,000)
carrying Wikidata and GeoNames identifiers and coordinates. **That matching is now
finished: 99.7% of records (10,743 of 10,773) carry a place with coordinates**,
resolving to 165 authority places, each with a Wikidata QID.

Every match was checked by hand, which corrected 26 wrong ones — Hebrew אלטונה
(Altona) had resolved to **Altoona, Kansas**, and, less obviously, פירט (Fürth) to a
moshav in Israel, for 406 records. That second kind is worth flagging if you do any
transliteration-based matching: the normalisation that raises recall also
manufactures false positives, and a coordinate check cannot see them, because the
wrong answer is somewhere plausible.

**I have also written the converter and it runs**: BHB becomes a `source_libraries`
row, with `place_mappings` holding the Hebrew string against the canonical place,
emitting your load-file shape with the UNIQUE and foreign-key constraints asserted.
I took the column names from what `05_generate_load_files.py` reads, since the
curated CSVs are LFS pointers I could not inspect — so the shape is an inference
from your code and may need correcting.

The contribution worth most to the group is probably not the Hebrew books as such
but the **Hebrew-script variants for places the reference dataset already contains**
— Prague, Kraków, Lublin, Fürth — so the shared authority can resolve names no
Latin-script gazetteer covers. It runs both ways: the same checking turned up two
Kima records missing identifiers and a Kima GeoNames id pointing at Lübeck,
**Australia**, which I will hand back to the Kima team.

**Three things I would like to check before January** — the first two for Péter or
Elizaveta, since they concern the reference dataset rather than my data:

1. **Delivery.** Would you prefer a pull request of load CSVs, a SQL dump, or an
   importer in the manner of your `src/importer_marcxml.py`? That last is the
   closest precedent, BHB being MARC, but it is more work on your side to review.
2. **Namespacing.** `place_mappings.raw_string` appears to be UNIQUE across all
   source libraries, so a bare Hebrew string such as `ווארשא` could collide with
   another project's row. I currently prefix `BHB:`, but it should follow whatever
   convention you already have.
3. **Hebrew-script variants**: added to the existing authority entries, or kept as a
   parallel mapping table? Reversible now and awkward later, which is why I ask.

**One question for the group.** BHB's largest imprint places are Venice, Amsterdam,
Istanbul and Thessaloniki: Jewish print geography does not respect the Action's
boundaries, and Central European Hebrew printing (Prague, Kraków, Lublin, Fürth,
Dyhernfurth, Zholkva) is a subset of a wider network. Whether to filter to the
Action's remit or carry the whole set and let the comparison speak seems worth
deciding together rather than by me in advance. It is also the research question I
would bring: do the places of Hebrew and Yiddish printing coincide with the general
centres of print in the dataset, or form a distinct geography — and where do the two
meet, in printers, presses, or towns active in both?

Working notes and code are at https://github.com/sinairusinek/hebraica-bibliodata.
Looking forward to Göttingen.

Best wishes,
Sinai

---
Dr. Sinai Rusinek
Project lead and DH consultant, Elijah Lab, University of Haifa
