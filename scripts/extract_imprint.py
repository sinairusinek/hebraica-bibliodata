"""Extract place, PRINTER and date from BHB MARC 260, honouring the $f -> $b trap.

Needed for `bibliographic_records.other_publication_info` in the cost-biblio-ds
target (docs/target-schema.md). Not done anywhere else in this repo.

THE TRAP, AND WHY $b IS THE PRINTER HERE
----------------------------------------
In the 2025 Alma export the old manufacturer subfield `260 $f` migrated into the
publisher slot `260 $b`. A naive `260$b -> publisher` mapping therefore
**relabels printers as publishers**. Measured in the Margins merge report
(docs/BHB_merge_report_margins.md), comparing the new export field-by-field
against the old one:

    new 260$b == old 260$f  : 10,333     <-- the manufacturer slot
    new 260$b == old 260$b  :    304
    other / unclear         :     30

So ~97% of the $b values in this file are the old $f. This script writes them to
a **printer** column, never a publisher one.

Two independent confirmations from the data itself, since the merge report is a
secondary source:

 1. 7,484 of 10,669 $b values (70.1%) literally begin with `דפוס` ("press of")
    or `בדפוס`/`בבית`. That is a printer's imprint statement, not a publisher.
 2. A further 1,813 (17.0%) are the null marker `חסר שם מדפיס` -- "printer's
    name is missing". NLI's own wording names the PRINTER as the thing absent.

What does NOT confirm it: diffing against NLI's live records. Checked 30 via the
keyless IIIF endpoint -- NLI's current Alma records carry **no $f at all**, so
there is nothing to diff against, and their $b has since been edited
independently (brackets expanded, and in several cases a printer replaced by
`[מוציא לאור לא ידוע]`, "publisher unknown"). The migration is only visible
against the OLD BHB export, which is what the merge report measured. Do not try
to re-verify this against today's NLI and conclude the trap is not real.

$f survives on only 4 fields in this slice; it is read into the same printer
column, since it is the same semantic slot.

NULL MARKERS are mapped to empty, not kept as text, so counts of "named printer"
are not inflated:
    חסר שם מדפיס            printer's name missing   (1,813)
    מוציא לאור לא ידוע      publisher unknown
    חסר מקום דפוס           place of printing missing
    ס.ל. / s.l. / s.n.

Columns: bhb_id, alma_mms_id_bhb, nli_mms_id, place_260a, printer_260b (CAUTION: old $f),
printer_260f, date_260c, year_008, printer_normalised, printer_is_null_marker,
n_260_fields, imprint_suspect.

`imprint_suspect` carries over data/derived/false_imprints.tsv: 14 records whose
place or date NLI flags as falsified, ~5 of which are not pre-1800 at all. Same
pattern as scripts/make_sample.py.

105 records carry TWO 260 fields (dual imprints). Both are emitted, one row each,
with n_260_fields=2, so a consumer can decide; nothing is silently dropped.
Row count reconciles exactly: 10,774 records + 105 second fields = 10,879 rows.

WHAT THIS SCRIPT DOES NOT DO: cluster printers into authorities. The 2,976
distinct normalised strings are catalogue forms, not entities. `Bragadina` (160)
and `Bragadin` (114) are one Venetian press under an Italian inflection
(*stamperia Bragadina*), and Hebrew forms vary by patronymic and place epithet
(`יצחק מפרוסטיץ` ~ `יצחק בן אהרן מפרוסטיץ`). Deduplicating them is a separate
entity-resolution job -- see skills/entity-matching -- and is deliberately NOT
attempted here, because a wrong merge is worse than none. Treat the count of
2,976 as an upper bound on presses, not a figure to quote.

Usage:  python3 scripts/extract_imprint.py [-o data/derived/imprints.tsv]
"""

import argparse
import csv
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
FALSE = ROOT / "data" / "derived" / "false_imprints.tsv"

# NLI's "this is absent" wordings. Mapped to empty rather than kept as a name.
NULL_MARKERS = (
    "חסר שם מדפיס",        # printer's name is missing
    "מוציא לאור לא ידוע",  # publisher unknown
    "חסר שם מוציא לאור",   # publisher's name is missing
    "חסר מקום דפוס",       # place of printing is missing
    "חסר תאריך",           # date is missing
)
NULL_LATIN = re.compile(r"^\[?\s*(s\.\s*[lnd]\.|sine\s+loco|sine\s+nomine)", re.I)
# Printer-statement openers, stripped to leave the name itself.
OPENERS = re.compile(
    r"^\s*(?:ב?דפוס(?:ו)?\s+(?:של\s+)?|בבית\s+(?:דפוס\s+)?|בית\s+דפוס\s+"
    r"|מדפיס\s+|על\s+ידי\s+|ע\"י\s+)")


def subfields(field):
    """{code: [values]} from the [code, value] pair list."""
    d = {}
    for pair in field.get("subfields", []):
        if len(pair) >= 2:
            d.setdefault(pair[0], []).append(pair[1])
    return d


def is_null_marker(s):
    t = (s or "").strip().strip("[]() .,:;")
    if not t:
        return False
    return any(m in t for m in NULL_MARKERS) or bool(NULL_LATIN.match(t))


def normalise(s):
    """Strip MARC punctuation and the printer-statement opener.

    'דפוס יהודה ליב בר אלכסנדר,' -> 'יהודה ליב בר אלכסנדר'
    Brackets are REMOVED but what they contained is KEPT: NLI uses them for
    editorial expansion of a name, not for doubt about it.
    """
    t = (s or "").strip()
    t = re.sub(r"[\[\]]", "", t)
    t = t.strip(" .,:;()")
    t = OPENERS.sub("", t)
    return re.sub(r"\s+", " ", t).strip(" .,:;")


def false_imprints():
    """alma_mms_id_bhb -> NLI's falsification note. place-match-residue.md §7.

    Keyed on `bhb_001`, which is BHB's controlfield 001 = `alma_mms_id_bhb`
    (994599939208422) -- NOT `bhb_id` (308591), a different namespace. Same key
    as scripts/make_sample.py.
    """
    if not FALSE.exists():
        return {}
    with open(FALSE, encoding="utf-8", newline="") as fh:
        return {r["bhb_001"]: r["note"]
                for r in csv.DictReader(fh, delimiter="\t") if r.get("bhb_001")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default="data/derived/imprints.tsv")
    a = ap.parse_args()

    bad = false_imprints()
    rows = []
    stat = Counter()
    for line in gzip.open(BHB, "rt", encoding="utf-8"):
        rec = json.loads(line)
        f260 = [f for f in rec["marc"]["datafields"] if f.get("tag") == "260"]
        stat["records"] += 1
        if not f260:
            stat["no_260"] += 1
        for f in f260:
            d = subfields(f)
            b = " ".join(d.get("b", [])).strip()
            ff = " ".join(d.get("f", [])).strip()
            raw = b or ff            # same semantic slot; $f survives on 4
            if ff:
                stat["has_260f"] += 1
            null = is_null_marker(raw)
            name = "" if null else normalise(raw)
            bid = str(rec.get("bhb_id") or "")
            mms = str(rec.get("nli_mms_id") or "")
            alma = str(rec.get("alma_mms_id_bhb") or "")
            stat["fields"] += 1
            if name:
                stat["named_printer"] += 1
            elif null:
                stat["null_marker"] += 1
            else:
                stat["no_printer"] += 1
            rows.append({
                "bhb_id": bid,
                "alma_mms_id_bhb": alma,
                "nli_mms_id": mms,
                "place_260a": " ".join(d.get("a", [])).strip(),
                "printer_260b": b,
                "printer_260f": ff,
                "date_260c": " ".join(d.get("c", [])).strip(),
                "year_008": rec.get("year_008") or "",
                "printer_normalised": name,
                "printer_is_null_marker": "1" if null else "0",
                "n_260_fields": len(f260),
                "imprint_suspect": bad.get(alma, ""),
            })

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(rows)

    distinct = len({r["printer_normalised"] for r in rows
                    if r["printer_normalised"]})
    print(f"wrote {out.relative_to(ROOT)}  ({len(rows)} rows)", file=sys.stderr)
    for k in ("records", "no_260", "fields", "has_260f", "named_printer",
              "null_marker", "no_printer"):
        print(f"  {k:<16} {stat[k]:>6}", file=sys.stderr)
    print(f"  {'distinct printers':<16} {distinct:>6}", file=sys.stderr)
    print(f"  {'imprint_suspect':<16} "
          f"{sum(1 for r in rows if r['imprint_suspect']):>6}", file=sys.stderr)
    print("\nREMINDER: printer_260b holds the OLD 260$f (manufacturer). Map it to "
          "a PRINTER slot, never a publisher one.", file=sys.stderr)


if __name__ == "__main__":
    main()
