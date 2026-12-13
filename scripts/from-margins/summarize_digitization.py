"""Summarise BHB/nli_digitization.tsv (from fetch_nli_digitization.py).

Reports the numbers §2.1 needs and the inputs for the availability charts:
  - mapping confidence (confirmed / likely / suspect) -> the looseness figure
  - place agreement as a secondary check
  - digital availability TIERS (NLI scan / external only / none) -> donut
  - external providers, de-overlapped by record and counted (overlap) -> bar
  - records that failed to resolve (numberOfRecords != 1) and fetch errors

Usage:  python3 BHB/scripts/summarize_digitization.py
"""

import csv
import sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[2]
TSV = ROOT / "BHB" / "nli_digitization.tsv"

# map a raw Alma AVE $n label (usually Hebrew) to a canonical provider name
PROVIDERS = [
    ("HebrewBooks", ["היברובוקס", "hebrewbooks", "hebrew books"]),
    ("Otzar HaHochma", ["אוצר החכמה", "otzar"]),
    ("Google", ["google", "גוגל"]),
    ("Kotar", ["כותר", "kotar"]),
    ("JPress / historical press", ["עיתונות", "jpress"]),
]


def classify_providers(cell):
    found = set()
    low = (cell or "").lower()
    for name, keys in PROVIDERS:
        if any(k.lower() in low for k in keys):
            found.add(name)
    if (cell or "").strip() and not found:
        found.add("other/unlabelled")
    return found


def num(x):
    return int(x) if str(x).strip().lstrip("-").isdigit() else 0


def main():
    rows = list(csv.DictReader(open(TSV, encoding="utf-8"), delimiter="\t"))
    n = len(rows)
    errors = [r for r in rows if (r.get("notes") or "").startswith("ERROR")]
    unresolved = [r for r in rows if r.get("numberOfRecords") not in ("1", "") and r not in errors]
    ok = [r for r in rows if r not in errors]

    print(f"rows: {n:,}   fetch errors: {len(errors):,}   "
          f"unresolved (numberOfRecords!=1): {len(unresolved):,}\n")

    print("== MAPPING CONFIDENCE (BHB link vs the NLI record it points at) ==")
    conf = Counter(r.get("map_confidence", "") or "(blank)" for r in ok)
    for k in ("confirmed", "likely", "suspect"):
        c = conf.get(k, 0)
        print(f"   {k:10} {c:6,}  ({100*c/max(len(ok),1):5.1f}%)")
    loose = conf.get("likely", 0) + conf.get("suspect", 0)
    print(f"   --> not-exact (likely+suspect): {loose:,} ({100*loose/max(len(ok),1):.1f}%)")
    print(f"   place_differ (secondary check): "
          f"{sum(1 for r in ok if r.get('place_check')=='place_differ'):,}\n")

    print("== DIGITAL AVAILABILITY TIERS (mutually exclusive) ==")
    tiers = Counter()
    for r in ok:
        if num(r.get("has_inhouse_scan")) or num(r.get("n_avd")):
            tiers["NLI scan (Rosetta)"] += 1
        elif num(r.get("n_ave")):
            tiers["external only"] += 1
        else:
            tiers["no digital copy"] += 1
    for k in ("NLI scan (Rosetta)", "external only", "no digital copy"):
        print(f"   {k:22} {tiers[k]:6,}  ({100*tiers[k]/max(len(ok),1):5.1f}%)")
    any_digital = tiers["NLI scan (Rosetta)"] + tiers["external only"]
    print(f"   --> any digital copy: {any_digital:,} ({100*any_digital/max(len(ok),1):.1f}%)\n")

    print("== EXTERNAL PROVIDERS (records may appear under >1 -- counts overlap) ==")
    prov = Counter()
    for r in ok:
        for p in classify_providers(r.get("external_providers")):
            prov[p] += 1
    for p, c in prov.most_common():
        print(f"   {p:24} {c:6,}")

    print(f"\n== IIIF ==\n   records with an IIIF manifest URL: "
          f"{sum(1 for r in ok if (r.get('iiif_manifest') or '').strip()):,}")

    print("\n== 590 digitization-note flags (free text, sampled) ==")
    goog = sum(1 for r in ok if "google" in (r.get("notes") or "").lower())
    print(f"   notes mentioning Google: {goog:,}")


if __name__ == "__main__":
    main()
