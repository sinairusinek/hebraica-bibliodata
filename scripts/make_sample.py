"""Emit a small, readable sample of BHB pre-1800 records in cost-biblio-ds shape.

For the hackathon organisers: shows the fields, the two scripts, and the Kima
place link, without shipping the whole dataset.

Usage:  python3 scripts/make_sample.py -n 200 -o data/derived/bhb_sample.tsv
"""

import argparse
import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
KIMA = Path.home() / "Documents/GitHub/Kimatch/20250126KimaPlacesCSVx.csv"
LATIN = re.compile(r"[A-Za-z]")


def base(s):
    return re.sub(r"\s*\(.*?\)\s*", "", s or "").strip().lower()


def sub(df, tag, code):
    for f in df:
        if f["tag"] == tag:
            for c, v in f["subfields"]:
                if c == code:
                    return v.strip()
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=200)
    ap.add_argument("-o", "--out", default="data/derived/bhb_sample.tsv")
    a = ap.parse_args()

    krom, kheb = defaultdict(list), defaultdict(list)
    for row in csv.DictReader(open(KIMA, encoding="utf-8")):
        if row.get("primary_rom_full"):
            krom[base(row["primary_rom_full"])].append(row)
        if row.get("primary_heb_full"):
            kheb[base(row["primary_heb_full"])].append(row)

    rows = []
    for line in gzip.open(BHB, "rt", encoding="utf-8"):
        rec = json.loads(line)
        df = rec["marc"]["datafields"]
        n951 = [v.strip() for f in df if f["tag"] == "951"
                for c, v in f["subfields"] if c == "a" and v.strip()]
        heb = next((v for v in n951 if not LATIN.search(v)), "")
        rom = next((v for v in n951 if LATIN.search(v)), "")
        k = (krom.get(base(rom)) or kheb.get(base(heb)) or [{}])[0]

        rows.append({
            "bhb_id": rec.get("bhb_id", ""),
            "nli_mms_id": rec.get("nli_mms_id", ""),
            "title_hebrew": sub(df, "245", "a"),
            "author": sub(df, "100", "a"),
            "place_imprint_raw": sub(df, "260", "a"),
            "place_normalised_heb": heb,
            "place_normalised_rom": rom,
            "printer_or_publisher": sub(df, "260", "b"),
            "date_string": sub(df, "260", "c"),
            "year": rec.get("year_008", ""),
            "language_041a": sub(df, "041", "a"),
            "kima_id": k.get("id", ""),
            "wikidata_id": k.get("WikiData_Id", ""),
            "geonames_id": k.get("Geoname_ID", ""),
            "latitude": k.get("lat", ""),
            "longitude": k.get("lon", ""),
        })
        if len(rows) >= a.n:
            break

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    linked = sum(1 for r in rows if r["wikidata_id"])
    print(f"wrote {len(rows)} rows -> {out}  ({linked} with a Wikidata QID)")


if __name__ == "__main__":
    main()
