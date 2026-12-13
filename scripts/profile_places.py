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
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
KIMA = Path.home() / "Documents/GitHub/Kimatch/20250126KimaPlacesCSVx.csv"
CORR = ROOT / "data" / "curated" / "place_corrections.tsv"

LATIN = re.compile(r"[A-Za-z]")


def base(s):
    """Kima primaries carry a country gloss: 'Vercelli (Italy)' -> 'vercelli'."""
    return re.sub(r"\s*\(.*?\)\s*", "", s or "").strip().lower()


def fold_rom(s):
    """Drop diacritics and non-alphanumerics: 'Thessalonikē' -> 'thessaloniki'.

    12.8% of Kima places (6,146) carry diacritics in primary_rom_full (ALA-LC),
    so byte equality cannot reach them. See docs/place-match-residue.md.
    """
    s = "".join(c for c in unicodedata.normalize("NFD", base(s))
                if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s)


FINALS = {"\u05da": "\u05db", "\u05dd": "\u05de", "\u05df": "\u05e0",
          "\u05e3": "\u05e4", "\u05e5": "\u05e6"}


def fold_heb(s):
    """Consonantal skeleton: strip matres lectionis and normalise finals.

    BHB and Kima differ mainly in the optional vowel letters alef/he/vav/yod
    and in shin~samekh (שלוניקי ~ סלוניקי). Dropping them matches 25 more
    places. AGGRESSIVE: use only as a candidate generator, never as proof --
    it will also merge genuinely different names, so hits need checking.
    """
    s = re.sub(r"[^\u05d0-\u05ea]", "", base(s))
    s = "".join(FINALS.get(c, c) for c in s)
    for a, b in (("\u05e9", "\u05e1"), ("\u05d8", "\u05ea")):
        s = s.replace(a, b)
    return re.sub(r"[\u05d0\u05d4\u05d5\u05d9]", "", s)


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


def corrections():
    """Curated overrides where exact name match picks the wrong Kima place.

    396 records are affected: Altona -> Altoona KANSAS, Breslau -> an
    ecclesiastical principality with US coordinates, Frankfurt/Halle -> a Bezirk
    with no coordinates at all. See docs/place-match-residue.md §8.

    Keyed on the romanised form OR the Hebrew one: some BHB pairs carry no
    romanised value at all (קושטא, matched to Key West by the Hebrew fold), so a
    rom-only key could not reach them.
    """
    if not CORR.exists():
        return {}
    fix = {}
    with open(CORR, encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            for k in (r["bhb_place_rom"], r.get("bhb_place_heb", "")):
                if k.strip():
                    fix[k.strip()] = r["correct_kima_id"]
    return fix


def kima_index(path):
    rom, heb = defaultdict(list), defaultdict(list)
    frm, fhb = defaultdict(list), defaultdict(list)
    rom["__by_id__"] = {}
    for row in csv.DictReader(open(path, encoding="utf-8")):
        rom["__by_id__"][row["id"]] = row
        if row.get("primary_rom_full"):
            rom[base(row["primary_rom_full"])].append(row)
            frm[fold_rom(row["primary_rom_full"])].append(row)
        if row.get("primary_heb_full"):
            heb[base(row["primary_heb_full"])].append(row)
            k = fold_heb(row["primary_heb_full"])
            if k:
                fhb[k].append(row)
    return rom, heb, frm, fhb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--fold", action="store_true",
                    help="also try diacritic-folded romanised and consonantal "
                         "Hebrew keys (82.3%% -> 94.3%%); marks how each matched")
    a = ap.parse_args()

    pairs = bhb_places(BHB)
    krom, kheb, kfrom, kfheb = kima_index(KIMA)
    by_id = krom.pop("__by_id__")
    fix = corrections()

    rows, hit, qid, recs_hit, recs = [], 0, 0, 0, 0
    for (h, l), ct in pairs.most_common():
        recs += ct
        key = l if l in fix else (h if h in fix else None)
        if key and fix[key] in by_id:
            m, how = [by_id[fix[key]]], "corrected"
        else:
            m = krom.get(base(l)) or kheb.get(base(h))
            how = "exact" if m else ""
        if not m and a.fold:
            m = kfrom.get(fold_rom(l))
            how = "fold_rom" if m else how
            if not m and fold_heb(h):
                m = kfheb.get(fold_heb(h))
                how = "fold_heb" if m else how
        k = m[0] if m else {}
        if m:
            hit += 1
            recs_hit += ct
            if k.get("WikiData_Id"):
                qid += 1
        rows.append({
            "bhb_place_heb": h, "bhb_place_rom": l, "n_records": ct,
            "matched": int(bool(m)), "how": how,
            "ambiguous": int(len(m) > 1) if m else 0,
            "kima_id": k.get("id", ""), "kima_rom": k.get("primary_rom_full", ""),
            "wikidata": k.get("WikiData_Id", ""), "geonames": k.get("Geoname_ID", ""),
            "lat": k.get("lat", ""), "lon": k.get("lon", ""),
        })

    ncorr = sum(r["n_records"] for r in rows if r["how"] == "corrected")
    print(f"distinct place pairs : {len(pairs)}")
    print(f"curated corrections  : {sum(1 for r in rows if r['how']=='corrected')} places, {ncorr} records")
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
