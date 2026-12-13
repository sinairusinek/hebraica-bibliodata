"""Stream the Alma MARCXML export of BHB into lossless JSONL.

Design rule: LOSSLESS. Every datafield/subfield in the source is preserved,
including tags we don't yet understand. Nothing is dropped, nothing is
flattened into a pipe-joined string (that was a lossy feature of the old TSV).
Downstream code selects; this script does not.

Key: `bhb_id` = 035 $a (BHB)nnnnnn, leading zeros stripped.
     This joins to the OLD TSV's 9-digit `id` with .lstrip("0").
     Verified: 10,769 / 10,787 of the old pre-1800 ids resolve (99.8%).

Usage:
    python3 BHB/scripts/extract_new_xml.py                 # whole file
    python3 BHB/scripts/extract_new_xml.py --max-year 1800 # Margins window
"""

import argparse
import gzip
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
BHB_DIR = HERE.parent
XML = BHB_DIR / "BIBLIOGRAPHIC_14219630490008422_14219630470008422_1.xml"


def parse_008_year(f008):
    """008/07-10 = date1. Returns int or None. Note: BHB carries a handful of
    Hebrew-calendar years here (5xxx) -- callers must range-check, not trust."""
    if not f008 or len(f008) < 11:
        return None
    m = re.match(r"\d{4}$", f008[7:11])
    return int(f008[7:11]) if m else None


def record_to_dict(el):
    rec = {"controlfields": {}, "datafields": []}
    for cf in el.findall("controlfield"):
        rec["controlfields"][cf.get("tag")] = cf.text
    leader = el.findtext("leader")
    if leader:
        rec["leader"] = leader
    for df in el.findall("datafield"):
        rec["datafields"].append({
            "tag": df.get("tag"),
            "ind1": df.get("ind1"),
            "ind2": df.get("ind2"),
            # list of [code, value] -- order preserved, repeats preserved
            "subfields": [[sf.get("code"), sf.text or ""] for sf in df.findall("subfield")],
        })
    return rec


def derive(rec):
    """A few convenience keys. These are ADDITIVE -- the raw fields stay intact."""
    out = {}
    dfs = rec["datafields"]

    def first(tag, code):
        for df in dfs:
            if df["tag"] == tag:
                for c, v in df["subfields"]:
                    if c == code:
                        return v
        return None

    for df in dfs:
        if df["tag"] == "035":
            for c, v in df["subfields"]:
                if c != "a":
                    continue
                m = re.match(r"\(BHB\)(\d+)", v)
                if m:
                    out["bhb_id"] = m.group(1).lstrip("0")
                m = re.match(r"\(NLI\)(\d+)", v)
                if m:
                    out["nli_mms_id"] = m.group(1)

    # 991 $k carries the same NLI MMS id; keep both so we can verify they agree.
    for df in dfs:
        if df["tag"] == "991":
            for c, v in df["subfields"]:
                if c == "k":
                    out["nli_mms_id_991"] = v

    out["alma_mms_id_bhb"] = rec["controlfields"].get("001")
    out["year_008"] = parse_008_year(rec["controlfields"].get("008"))
    out["bhb_900"] = first("900", "a")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-year", type=int, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    suffix = f"_le{args.max_year}" if args.max_year else "_all"
    out_path = Path(args.out) if args.out else BHB_DIR / f"bhb_new{suffix}.jsonl.gz"

    n = kept = 0
    with gzip.open(out_path, "wt", encoding="utf-8") as fh:
        for _, el in ET.iterparse(XML, events=("end",)):
            if el.tag != "record":
                continue
            n += 1
            rec = record_to_dict(el)
            d = derive(rec)
            el.clear()
            if args.max_year is not None:
                y = d["year_008"]
                if y is None or y > args.max_year:
                    continue
            kept += 1
            fh.write(json.dumps({**d, "marc": rec}, ensure_ascii=False) + "\n")

    print(f"read {n:,} records; wrote {kept:,} -> {out_path}")


if __name__ == "__main__":
    main()
