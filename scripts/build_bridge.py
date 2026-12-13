"""Build the bhb_id <-> Alma MMS <-> NLI Aleph (ULI) doc_number bridge.

Why: the inherited DiJeSt / BHB-Kima sheets (107,979 rows, already carrying Kima
ids) join on an NLI **ULI doc_number** from the old Aleph catalogue, while
everything in data/raw/ keys on bhb_id or the Alma MMS id. Without a bridge the
two halves cannot be combined and the Kima links have to be recomputed.

The bridge is DERIVED, not looked up. NLI's Alma records keep the legacy Aleph
number in MARC 035 as `(IsJJNL)<9 digits>NNL01-Aleph`, and those 9 digits are the
middle of the MMS id:

    99 <9-digit Aleph doc_number> 0205171
       990018499160205171  ->  001849916      (verified against NLI 035)

So no network call is needed, which matters: the old ULI Aleph endpoint
(uli.nli.org.il ... local_base=MBI01) is DEAD -- it returns HTTP 404.

Coverage, stated rather than assumed:
  - 10,774 records all carry bhb_id + BHB's own Alma id (alma_mms_id_bhb)
  - 8,862 carry an NLI catalogue MMS id (nli_mms_id); 1,912 do not
  - of those, 8,469 (95.6%) match 99<9>0205171 and yield a doc_number
  - 393 are a different MMS family (997...5171): created natively in Alma, so
    they never had an Aleph doc_number and none can be derived

The join is MANY-TO-ONE, not 1:1: 8,469 rows carry only 8,271 distinct
doc_numbers, because 175 doc_numbers are shared by 2+ BHB records (multi-volume
sets, or editions BHB separates and NLI merges). Deduplicate on uli_doc_number
before joining to a DiJeSt row, or the join will fan out.

Verify a row against NLI directly:
  curl -s https://iiif.nli.org.il/IIIFv21/marc/bib/<mms_id> | grep IsJJNL

Usage:  python3 scripts/build_bridge.py -o data/curated/id_bridge.tsv
"""

import argparse
import csv
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
MMS = re.compile(r"99(\d{9})0205171")


def aleph_doc_number(mms_id):
    """The legacy ULI/Aleph doc_number embedded in an NLI Alma MMS id, or ''."""
    m = MMS.fullmatch(mms_id or "")
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default="data/curated/id_bridge.tsv")
    a = ap.parse_args()

    rows, stats = [], {"total": 0, "with_nli": 0, "with_doc": 0, "alma_native": 0}
    for line in gzip.open(BHB, "rt", encoding="utf-8"):
        r = json.loads(line)
        stats["total"] += 1
        mms = r.get("nli_mms_id") or ""
        doc = aleph_doc_number(mms)
        if mms:
            stats["with_nli"] += 1
            if doc:
                stats["with_doc"] += 1
            else:
                stats["alma_native"] += 1
        rows.append({
            "bhb_id": r.get("bhb_id", ""),
            "bhb_alma_mms_id": r.get("alma_mms_id_bhb", ""),
            "nli_mms_id": mms,
            "uli_doc_number": doc,
            "uli_035_form": f"(IsJJNL){doc}NNL01-Aleph" if doc else "",
            "year_008": r.get("year_008", ""),
            "note": "" if doc else ("no NLI record" if not mms
                                    else "Alma-native MMS; no Aleph doc_number exists"),
        })

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(rows)

    t = stats["total"]
    print(f"records                    : {t}")
    print(f"with an NLI MMS id         : {stats['with_nli']}")
    print(f"  -> ULI doc_number derived: {stats['with_doc']} "
          f"({100*stats['with_doc']/t:.1f}% of all records)")
    print(f"  -> Alma-native, no doc_no: {stats['alma_native']}")
    print(f"no NLI record at all       : {t - stats['with_nli']}")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
