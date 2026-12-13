"""Profile BHB pre-1800 imprint places and probe exact-name coverage against Kima.

Reads the lossless BHB JSONL and reports, per distinct normalised place:
  - the BHB 951 $a forms (Hebrew and romanised; 951 is NLI's normalised toponym)
  - whether an exact (paren-stripped, lowercased) name hits Kima
  - whether that Kima place carries a WikiData_Id

This is a PROBE, not the matcher. Exact name matching is the floor; the real run
goes through the kimatch cascade (phonetic + variants + parent-first hierarchy),
which is what should resolve the German spelling variants this probe misses.

Why 951 and not 260$a: 260$a is the transcribed imprint, with brackets,
punctuation and press-specific spellings (ויניציאה, [ויניציאה], ויניציאה.).
951 is already normalised and supplied in BOTH scripts, collapsing 10,773
records to ~208 distinct place pairs.

Usage:  python3 scripts/profile_places.py [-o data/derived/places_probe.tsv]
"""

import argparse
import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
KIMA = Path.home() / "Documents/GitHub/Kimatch/20250126KimaPlacesCSVx.csv"

LATIN = re.compile(r"[A-Za-z]")


def base(s):
    """Kima primaries carry a country gloss: 'Vercelli (Italy)' -> 'vercelli'."""
    return re.sub(r"\s*\(.*?\)\s*", "", s or "").strip().lower()


def bhb_places(path):
    """(hebrew, romanised) -> record count, from all 951 $a in each record."""
    pairs = Counter()
    for line in gzip.open(path, "rt", encoding="utf-8"):
        rec = json.loads(line)
        vals = []
        for f in rec["marc"]["datafields"]:
            if f["tag"] == "951":
                vals += [v.strip() for c, v in f["subfields"] if c == "a" and v.strip()]
        heb = [v for v in vals if not LATIN.search(v)]
        rom = [v for v in vals if LATIN.search(v)]
        if heb or rom:
            pairs[(heb[0] if heb else "", rom[0] if rom else "")] += 1
    return pairs


def kima_index(path):
    rom, heb = defaultdict(list), defaultdict(list)
    for row in csv.DictReader(open(path, encoding="utf-8")):
        if row.get("primary_rom_full"):
            rom[base(row["primary_rom_full"])].append(row)
        if row.get("primary_heb_full"):
            heb[base(row["primary_heb_full"])].append(row)
    return rom, heb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=None)
    a = ap.parse_args()

    pairs = bhb_places(BHB)
    krom, kheb = kima_index(KIMA)

    rows, hit, qid, recs_hit, recs = [], 0, 0, 0, 0
    for (h, l), ct in pairs.most_common():
        recs += ct
        m = krom.get(base(l)) or kheb.get(base(h))
        k = m[0] if m else {}
        if m:
            hit += 1
            recs_hit += ct
            if k.get("WikiData_Id"):
                qid += 1
        rows.append({
            "bhb_place_heb": h, "bhb_place_rom": l, "n_records": ct,
            "matched": int(bool(m)), "ambiguous": int(len(m) > 1) if m else 0,
            "kima_id": k.get("id", ""), "kima_rom": k.get("primary_rom_full", ""),
            "wikidata": k.get("WikiData_Id", ""), "geonames": k.get("Geoname_ID", ""),
            "lat": k.get("lat", ""), "lon": k.get("lon", ""),
        })

    print(f"distinct place pairs : {len(pairs)}")
    print(f"exact name match     : {hit}/{len(pairs)}  ({qid} carry a WikiData QID)")
    print(f"record coverage      : {recs_hit}/{recs} = {100*recs_hit/recs:.1f}%")
    print(f"\nunmatched, by records affected (-> kimatch cascade):")
    for r in rows:
        if not r["matched"]:
            print(f"  {r['n_records']:5d}  {r['bhb_place_rom']!r:28} {r['bhb_place_heb']}")

    if a.out:
        out = ROOT / a.out
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
            w.writeheader()
            w.writerows(rows)
        print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
