"""Profile the languages of BHB pre-1800 imprints, from 008/35-37 and 041.

Reports, for the 10,774-record pre-1800 slice:
  - the primary language (008 bytes 35-37)
  - every language in 041 $a (a record may be multilingual: heb + yid)
  - BHB's own local codes, which are NOT valid MARC and all mean
    "language X written in Hebrew letters" (jit, jgk, jbu, jtu, hgr, hpv, ...)
  - a place x language cross-tab, so the Ladino/Judeo-Turkish presses of
    Salonica, Constantinople, Izmir and Livorno are visible as such

Why this exists: the README used to name only the exotic code-less Jewish
languages and omitted Ladino, which is both one of the three largest and one of
the four with a real MARC code (heb, yid, lad, jrb). Counts quoted in prose
should come from the data, not from a sibling repo's notes.

CAVEAT: 041/008 undercount the Judeo-languages by design. NLI gives no language
code to Judeo-Italian, Judeo-Greek, Western Yiddish or Judeo-Provencal; such a
book is coded as the co-territorial language (ita, gre, ger) or as heb. So `lad`
here is a FLOOR for Ladino, and `ger`/`ita` counts include Hebrew-letter text.
See docs/variant-languages.md for the detection heuristics.

Usage:  python3 scripts/profile_languages.py [-o data/derived/languages.tsv]
"""

import argparse
import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
LATIN = re.compile(r"[A-Za-z]")

# ISO 639-2 codes that exist in MARC, plus BHB's local additions.
MARC_JEWISH = {
    "heb": "Hebrew",
    "yid": "Yiddish",
    "lad": "Ladino (Judeo-Spanish)",
    "jrb": "Judeo-Arabic",
    "jpr": "Judeo-Persian",
}
# BHB local codes: "language X in Hebrew letters". Not valid MARC.
BHB_LOCAL = {
    "jit": "Judeo-Italian",
    "jgk": "Judeo-Greek (Yevanic)",
    "jbu": "Judeo-Bukharic (Judeo-Tajik)",
    "jtu": "Judeo-Turkish",
    "hgr": "Georgian in Hebrew letters",
    "hpv": "Judeo-Provencal",
    "ghb": "German in Hebrew letters",
    "rbb": "typo for jrb (Judeo-Arabic)",
}
OTHER = {
    "ger": "German", "ita": "Italian", "lat": "Latin", "gre": "Greek (modern)",
    "pol": "Polish", "fre": "French", "eng": "English", "dut": "Dutch",
    "spa": "Spanish", "ara": "Arabic", "arc": "Aramaic", "rus": "Russian",
    "tur": "Turkish", "hun": "Hungarian", "cze": "Czech", "por": "Portuguese",
    "grc": "Greek, Ancient", "syr": "Syriac", "sam": "Samaritan Aramaic",
    "per": "Persian", "eth": "Ethiopic", "dan": "Danish", "swe": "Swedish",
    "slv": "Slovenian", "pro": "Provencal, Old", "fra": "French (non-MARC: use fre)",
    "kar": "Karelian (non-MARC here: BHB means KARAIM, see note)",
    "gem": "Germanic (other)", "geb": "non-MARC; German in Hebrew letters (cf. ghb)",
    "hta": "non-MARC; unidentified", "d??": "corrupt 008 byte-range",
}
NAMES = {**MARC_JEWISH, **BHB_LOCAL, **OTHER}


def label(code):
    if code in MARC_JEWISH:
        return NAMES[code], "MARC (Jewish)"
    if code in BHB_LOCAL:
        return NAMES[code], "BHB local (Hebrew letters)"
    return NAMES.get(code, "?"), "MARC (other)"


def read(path):
    for line in gzip.open(path, "rt", encoding="utf-8"):
        rec = json.loads(line)
        m = rec["marc"]
        f008 = m.get("controlfields", {}).get("008", "")
        primary = f008[35:38].strip().lower() if len(f008) >= 38 else ""
        langs, place = [], ""
        for f in m["datafields"]:
            if f["tag"] == "041":
                langs += [v.strip().lower() for c, v in f["subfields"]
                          if c == "a" and v.strip()]
            if f["tag"] == "951" and not place:
                rom = [v.strip() for c, v in f["subfields"]
                       if c == "a" and v.strip() and LATIN.search(v)]
                place = rom[0] if rom else ""
        yield primary, langs, place


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=None)
    a = ap.parse_args()

    prim, any_lang, by_place = Counter(), Counter(), defaultdict(Counter)
    n = multi = no041 = 0
    for primary, langs, place in read(BHB):
        n += 1
        if primary:
            prim[primary] += 1
        codes = set(langs) or ({primary} if primary else set())
        if not langs:
            no041 += 1
        if len(set(langs)) > 1:
            multi += 1
        for c in codes:
            any_lang[c] += 1
            if place:
                by_place[place][c] += 1

    print(f"records: {n}   multilingual (041 has >1 code): {multi}   no 041: {no041}\n")

    print("PRIMARY language (008/35-37):")
    for c, ct in prim.most_common():
        nm, kind = label(c)
        print(f"  {c:4} {ct:6}  {nm:28} {kind}")

    print("\nANY language (041 $a, or 008 where 041 absent):")
    rows = []
    for c, ct in any_lang.most_common():
        nm, kind = label(c)
        print(f"  {c:4} {ct:6} ({100*ct/n:5.1f}%)  {nm:28} {kind}")
        rows.append({"code": c, "name": nm, "kind": kind,
                     "n_any": ct, "n_primary": prim.get(c, 0),
                     "pct_any": f"{100*ct/n:.2f}"})

    jew = sum(ct for c, ct in any_lang.items() if c in MARC_JEWISH or c in BHB_LOCAL)
    print(f"\nrecords touching a Jewish language code: {jew}")
    print("NOTE: a floor. Judeo-Italian/Greek/Provencal and Western Yiddish are\n"
          "      often coded as the co-territorial language (ita/gre/ger) or heb.")

    print("\nLadino (lad) by place:")
    for p, cc in sorted(by_place.items(), key=lambda x: -x[1]["lad"]):
        if cc["lad"]:
            print(f"  {p:28} {cc['lad']:5}")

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
