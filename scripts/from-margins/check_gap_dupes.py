"""Estimate duplicate editions within the printed-edition gap (BOOK/SHEET/PAMPHLET).

APPROXIMATE: dedup key is (normalised 245$a title, 008 year). The harvest did not
capture place (260$a), so this key:
  - OVER-merges: same title+year in two different towns -> counted as one
  - UNDER-merges: romanised/truncated title variants of one edition -> counted as two
Treat the numbers as a first estimate; a precise dedup needs place (re-harvest).

Usage:  python3 BHB/scripts/check_gap_dupes.py
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[2]
TSV = ROOT / "BHB" / "nli_gap.tsv"
PRINT = {"BOOK", "SHEET", "PAMPHLET"}


def norm(t):
    return re.sub(r"[\s\[\](){}?.:;,\"'־\-]", "", t or "")


def main():
    g = [r for r in csv.DictReader(open(TSV, encoding="utf-8"), delimiter="\t")
         if r["rec_type_999"] in PRINT]
    groups = defaultdict(list)
    for r in g:
        groups[(norm(r["title"]), r["year"])].append(r)

    dups = {k: v for k, v in groups.items() if len(v) > 1}
    in_dup = sum(len(v) for v in dups.values())

    print(f"printed-edition gap records : {len(g):,}")
    print(f"distinct (title, year) keys : {len(groups):,}   <- approx. distinct editions")
    print(f"keys with >1 record         : {len(dups):,}")
    print(f"records inside a dup group  : {in_dup:,}")
    print(f"excess (records - distinct) : {len(g) - len(groups):,}   <- likely duplicate records")
    print()
    print("largest candidate-duplicate groups:")
    for (title, year), v in sorted(dups.items(), key=lambda kv: -len(kv[1]))[:12]:
        types = "/".join(sorted({r["rec_type_999"] for r in v}))
        print(f"  {len(v)}x  year={year or '?':4}  [{types}]  {v[0]['title'][:52]}")


if __name__ == "__main__":
    main()
