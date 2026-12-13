"""Harvest NLI's printed pre-1800 Hebrew-script books+broadsides via Alma SRU,
then subtract the records already in BHB to find the GAP: what NLI holds that
BHB does not list.

RUN LOCALLY (needs real network).

Scope (decided with the PI):
  - printed books + broadsides; manuscripts / archival EXCLUDED
  - Hebrew-script languages broad: heb, yid, lad, jrb, jpr (Yiddish/Ladino-only
    imprints are WANTED -- BHB excludes them, so they are the interesting gap)
  - 008 publication date 1470-1800

Two passes:
  1. SRU searchRetrieve over the whole result set, paging by startRecord, to
     collect every matching NLI MMS id (+ minimal descriptive fields).
  2. Subtract the 8,862 MMS ids that BHB already points at
     (from BHB/bhb_new_le1800.jsonl.gz, field nli_mms_id), AND flag any NLI
     record carrying a native BHB marker. Remainder = candidate NLI-not-in-BHB.

Emits:
  BHB/nli_all_pre1800.tsv   -- every harvested NLI record (mms, year, title, lang, in_bhb)
  BHB/nli_gap.tsv           -- the subset NOT in BHB (the corpus-expansion candidates)

Verified query (numberOfRecords = 12,217, confirmed live):
  alma.type_of_record=a
  AND (alma.language=heb OR yid OR lad OR jrb OR jpr)
  AND alma.main_pub_date>=1470 AND alma.main_pub_date<=1800

Two verified constraints baked in below:
  * type_of_record=a (Leader/06 print language material) is what excludes
    manuscripts. The materialType / mms_material_type indexes SILENTLY inflate
    to 1.8-3.9M -- do NOT use them.
  * Alma caps retrieval at the first 10,000 records per query (diagnostic
    200835). heb alone (11,457) already exceeds it, so we PARTITION by decade
    and dedupe by MMS id.
  * CAVEAT surfaced, not hidden: alma.language reads 041, so the set includes
    some Christian-Hebraica (a Latin book with heb in 041 matches). We extract
    008/35-37 (primary language) into `primary_lang_008` so records can be
    kept/dropped on primary language downstream rather than silently.
"""

import argparse
import csv
import gzip
import json
import subprocess
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BHB_JSONL = ROOT / "BHB" / "bhb_new_le1800.jsonl.gz"
OUT_ALL = ROOT / "BHB" / "nli_all_pre1800.tsv"
OUT_GAP = ROOT / "BHB" / "nli_gap.tsv"

MARC_NS = "http://www.loc.gov/MARC21/slim"
SRU_BASE = "https://nli.alma.exlibrisgroup.com/view/sru/972NNL_INST"

HEB_SCRIPT_LANGS = ["heb", "yid", "lad", "jrb", "jpr"]
LANG_OR = "(" + " OR ".join(f"alma.language={c}" for c in HEB_SCRIPT_LANGS) + ")"

def query_for(lo, hi):
    return (f"alma.type_of_record=a AND {LANG_OR} "
            f"AND alma.main_pub_date>={lo} AND alma.main_pub_date<={hi}")

# Partition the 1470-1800 window into decades so no single query exceeds Alma's
# 10,000-record retrieval ceiling; dedupe by MMS id across partitions.
PARTITIONS = [(d, d + 9) for d in range(1470, 1800, 10)] + [(1800, 1800)]
PAGE = 50  # Alma's documented per-request cap


def primary_lang_008(f008):
    """008/35-37 = primary language of the item (distinct from 041, which lists
    all languages present). This is the field that says what the book actually
    IS, so it separates Hebrew-script imprints from Christian-Hebraica."""
    return f008[35:38] if len(f008) >= 38 else ""


def sru_page(query, start, tries=3):
    params = {
        "version": "1.2", "operation": "searchRetrieve",
        "recordSchema": "marcxml", "maximumRecords": str(PAGE),
        "startRecord": str(start), "query": query,
    }
    url = SRU_BASE + "?" + urllib.parse.urlencode(params)
    for attempt in range(tries):
        p = subprocess.run(
            ["curl", "-sS", "--max-time", "60", "-A", "MARGINS-research/1.0", url],
            capture_output=True)
        if p.returncode == 0 and b"<" in p.stdout:
            return p.stdout
        if attempt == tries - 1:
            raise RuntimeError(f"curl failed: rc={p.returncode} {p.stderr[:200]!r}")
        time.sleep(2 * (attempt + 1))


def text(el):
    return (el.text or "") if el is not None else ""


def first_sub(rec, tag, code):
    for df in rec.findall(f"{{{MARC_NS}}}datafield"):
        if df.get("tag") == tag:
            for sf in df.findall(f"{{{MARC_NS}}}subfield"):
                if sf.get("code") == code:
                    return sf.text or ""
    return ""


def bhb_marker(rec):
    """Native BHB cross-reference on the NLI record, if any (024 $2=bhb, or an
    035 with a BHB prefix). Returns the BHB id or ''."""
    for df in rec.findall(f"{{{MARC_NS}}}datafield"):
        if df.get("tag") in ("024", "035"):
            subs = {sf.get("code"): (sf.text or "") for sf in df.findall(f"{{{MARC_NS}}}subfield")}
            if df.get("tag") == "024" and subs.get("2", "").lower() == "bhb":
                return subs.get("a", "")
            if df.get("tag") == "035" and "(BHB)" in subs.get("a", ""):
                return subs["a"].split("(BHB)")[-1]
    return ""


def parse_page(xml_bytes):
    root = ET.fromstring(xml_bytes)
    nrec = None
    for el in root.iter():
        if el.tag.endswith("numberOfRecords"):
            nrec = int(el.text)
            break
    out = []
    for rec in root.iter(f"{{{MARC_NS}}}record"):
        mms = ""
        for cf in rec.findall(f"{{{MARC_NS}}}controlfield"):
            if cf.get("tag") == "001":
                mms = cf.text or ""
        f008 = ""
        for cf in rec.findall(f"{{{MARC_NS}}}controlfield"):
            if cf.get("tag") == "008":
                f008 = cf.text or ""
        year = f008[7:11] if len(f008) >= 11 and f008[7:11].isdigit() else ""
        leader = text(rec.find(f"{{{MARC_NS}}}leader"))
        out.append({
            "mms_id": mms,
            "leader06": leader[6:7] if len(leader) > 6 else "",
            "leader07": leader[7:8] if len(leader) > 7 else "",
            "year": year,
            "primary_lang_008": primary_lang_008(f008),
            "lang_041": first_sub(rec, "041", "a"),
            # NLI local record-type: BOOK vs SHEET (broadside); 906 flags EPHEMERA.
            # This is the reliable broadside discriminator -- 300/655/007 are absent.
            "rec_type_999": first_sub(rec, "999", "a"),
            "cat_906": first_sub(rec, "906", "a"),
            "title": first_sub(rec, "245", "a")[:80],
            "bhb_marker": bhb_marker(rec),
        })
    return nrec, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="stop after N records (smoke test)")
    ap.add_argument("--sleep", type=float, default=0.3)
    args = ap.parse_args()

    bhb_mms = set()
    for line in gzip.open(BHB_JSONL, "rt", encoding="utf-8"):
        r = json.loads(line)
        if r.get("nli_mms_id"):
            bhb_mms.add(r["nli_mms_id"])
    print(f"BHB points at {len(bhb_mms):,} NLI MMS ids (the mapped set to subtract)")

    seen, rows = set(), []
    grand_total = 0
    for lo, hi in PARTITIONS:
        q = query_for(lo, hi)
        start, total = 1, None
        while True:
            nrec, page = parse_page(sru_page(q, start))
            if total is None:
                total = nrec
                grand_total += total
                if total > 10000:
                    print(f"  !! {lo}-{hi}: {total:,} > 10000 ceiling -- partition finer")
            if not page:
                break
            for r in page:
                if r["mms_id"] and r["mms_id"] not in seen:
                    seen.add(r["mms_id"])
                    rows.append(r)
            start += PAGE
            if start > total:
                break
            time.sleep(args.sleep)
        print(f"  {lo}-{hi}: {total:,} hits | cumulative unique {len(rows):,}")
        if args.limit and len(rows) >= args.limit:
            break
    print(f"\nsum of partition counts (pre-dedup) = {grand_total:,}; unique MMS = {len(rows):,}")

    for r in rows:
        r["in_bhb"] = int(r["mms_id"] in bhb_mms or bool(r["bhb_marker"]))

    cols = ["mms_id", "in_bhb", "year", "leader06", "leader07",
            "primary_lang_008", "lang_041", "rec_type_999", "cat_906",
            "bhb_marker", "title"]
    with open(OUT_ALL, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    gap = [r for r in rows if not r["in_bhb"]]
    with open(OUT_GAP, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter="\t")
        w.writeheader()
        w.writerows(gap)

    print(f"\nharvested {len(rows):,} NLI records; {len(rows)-len(gap):,} already in BHB; "
          f"GAP = {len(gap):,} not in BHB")
    print(f"  -> {OUT_ALL}")
    print(f"  -> {OUT_GAP}")


if __name__ == "__main__":
    main()
