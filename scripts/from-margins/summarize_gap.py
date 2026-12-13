"""Characterise the NLI-not-in-BHB gap from harvest_nli_gap.py output.

Corpus definition (set by the PI): "printed in Hebrew letters", regardless of
language, WITH Christian Hebraica included. That is a SCRIPT criterion, which
MARC does not cleanly encode -- so the language-code query (heb/yid/lad/jrb/jpr
in 041) is a deliberate PROXY, inclusive of Christian Hebraica by design. The
whole gap counts; the language split below is descriptive stratification, not a
filter.

One limit stated, not hidden:
  * "Hebrew in the record" is NOT a valid script test -- Hebrew appears in
    cataloguers' notes (provenance etc.) on Latin-script books, and titles are
    sometimes romanized with no 880 to recover. Script-level curation of the
    Latin-primary boundary stratum (Christian Hebraica with/without Hebrew type)
    is project work, not a metadata query.

Yiddish under-count: NOT a concern for NLI. Verified via SRU that NLI codes all
Yiddish as MARC `yid` (ISO 639-3 yih/ydd return 0) and keeps a separate, genuinely
German `ger` population (3,846 pre-1800 print). So the `yid` filter is complete;
no Yiddish is hiding under `ger`.

Usage:  python3 BHB/scripts/summarize_gap.py
"""

import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAP = ROOT / "BHB" / "nli_gap.tsv"
ALL = ROOT / "BHB" / "nli_all_pre1800.tsv"

HEB_SCRIPT = {"heb", "yid", "lad", "jrb", "jpr"}


def load(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def century(y):
    return (int(y) - 1) // 100 + 1 if y.isdigit() else None


def main():
    gap = load(GAP)
    print(f"GAP (NLI not in BHB) -- ALL IN SCOPE per corpus definition: {len(gap):,}\n")

    prim = Counter(r["primary_lang_008"] or "(blank)" for r in gap)
    heb_primary = [r for r in gap if r["primary_lang_008"] in HEB_SCRIPT]
    christian_hebraica = [r for r in gap if r["primary_lang_008"] not in HEB_SCRIPT
                          and r["primary_lang_008"]]

    print("Stratification by PRIMARY language (008/35-37) -- descriptive, NOT a filter:")
    for lang, n in prim.most_common(15):
        tag = "  <- Hebrew-script primary" if lang in HEB_SCRIPT else "  (Hebrew-using, non-Hebrew primary)"
        print(f"   {lang:8} {n:5,}{tag}")

    print(f"\n  Hebrew-script primary          : {len(heb_primary):,}")
    print(f"  Christian Hebraica etc. (INCL) : {len(christian_hebraica):,}"
          f"  (Latin/German/... using Hebrew type; in scope per PI)")

    print("\nWhole gap by century:")
    cent = Counter(century(r["year"]) for r in gap)
    for c in sorted(x for x in cent if x):
        print(f"   {c}th: {cent[c]:,}")

    non_heb_only = [r for r in heb_primary if r["primary_lang_008"] != "heb"]
    print(f"\nYiddish/Ladino-only slice (BHB excludes these structurally): "
          f"{len(non_heb_only):,}")
    yl = Counter(r["primary_lang_008"] for r in non_heb_only)
    for lang, n in yl.most_common():
        print(f"   {lang}: {n:,}")

    # record-type sanity: everything should be leader06=a
    lt = Counter(r["leader06"] for r in gap)
    print(f"\nLeader/06 in gap (should all be 'a'=print): {dict(lt)}")


if __name__ == "__main__":
    main()
