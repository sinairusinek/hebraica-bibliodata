# Email to the hackathon organisers — SENT

**Sent:** 13 December 2026, 18:55 UTC (deadline was 15 December)
**To:** Joëlle Weis · **Cc:** Péter Király, Kerstin Manninger
**Subject:** Göttingen Hackathon — data sample and description (Hebrew-script imprints, pre-1800)
**Attached:** `data/derived/bhb_sample.tsv` (200 rows, 199 with a Wikidata QID)

Awaiting answers to the four questions below — in particular **delivery shape** and
**`raw_string` namespacing**, which block the converter's final form (Task 3 of
`docs/next-session-prompt.md`).

Revising this draft is what surfaced the four wrong place matches, Fürth among them
at 406 records; see `docs/place-match-residue.md` §10.

---

**SENT 13 December 2026, 18:55 UTC** to Joëlle Weis, cc Péter Király and Kerstin
Manninger, with `bhb_sample.tsv` attached.
[Thread](https://mail.google.com/mail/?authuser=sinai.rusinek@gmail.com#all/thread-a:r-6559639300025121647)

Sinai cut the draft further before sending — from ~780 words to ~430. What went is
worth remembering for the next one: the whole place-matching error-class passage
(Altona→Kansas, Fürth→moshav), which was the author explaining his method to someone
who had asked for a data sample; the MARC language-code caveat, a January detail;
and the converter's separate paragraph, folded into the structure one. The scope
question became a plain fourth list item instead of a section.

Text as sent:

---

Dear Joëlle,

Following the 3 December meeting, here is the sample and description of the
data I would bring to Göttingen. I am cc'ing Péter and Kerstin, as part of
this concerns the reference dataset and its place authority.

**What it is.** The Bibliography of the Hebrew Book (BHB), exported from the
National Library of Israel's Alma in 2025 and filtered to imprint dates up
to 1800: **10,774 records** of books printed in Hebrew script — Hebrew
(10,645) and Yiddish (841), but also Ladino (292), Judeo-Italian,
Judeo-Greek and Karaim.

The attached sample is 200 records with the fields I would contribute: a
BHB identifier, an NLI Alma MMS id where one exists (8,862 of 10,774),
title and author in Hebrew script, the imprint as transcribed, a printer or
publisher statement, the date as printed (often in Hebrew letters)
alongside a normalised year, and a language code. The full set is MARC, and
I can supply it in whatever shape suits. I have already written the
converter: BHB becomes a source_libraries row, with place_mappings holding
the Hebrew string against the canonical place, emitting your load-file
shape with the UNIQUE and foreign-key constraints asserted. I took the
column names from what 05_generate_load_files.py reads, since the curated
CSVs are LFS pointers I could not inspect — so the shape is an inference
from your code and may need correcting.

**Places:** I have matched those against [Kima](https://geo-kima.org/), a
gazetteer of Hebrew-script place names (c. 48,000) carrying Wikidata and
GeoNames identifiers and coordinates. 99.7% of records (10,743 of 10,773)
carry a place with coordinates, resolving to 165 authority places, each
with a Wikidata QID.

**Three things I would like to check before January** — the first two for
Péter or Elizaveta, since they concern the reference dataset rather than my
data:

1. **Delivery.** Would you prefer a pull request of load CSVs, a SQL dump,
   or an importer in the manner of your src/importer_marcxml.py? That last
   is the closest precedent, BHB being MARC, but it is more work on your side
   to review.
2. **Namespacing.** place_mappings.raw_string appears to be UNIQUE across
   all source libraries, so a bare Hebrew string such as ווארשא could
   collide with another project's row. I currently prefix BHB:, but it
   should follow whatever convention you already have.
3. **Hebrew-script variants**: added to the existing authority entries, or
   kept as a parallel mapping table? Reversible now and awkward later, which
   is why I ask.
4. BHB's largest imprint places are Venice, Amsterdam, Istanbul and
   Thessaloniki and Central European Hebrew printing (Prague, Kraków, Lublin,
   Fürth, Dyhernfurth, Zholkva) is a subset of a wider network. Should I
   filter to the Action's remit or carry the whole set?

In the time before the Hackathon I hope to do some clustering and
resolution work on the printers/publishers.
Working notes and code are at
https://github.com/sinairusinek/hebraica-bibliodata. Looking forward to
Göttingen.

Best wishes,
Sinai
