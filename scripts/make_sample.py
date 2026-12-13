"""Emit a small, readable sample of BHB pre-1800 records in cost-biblio-ds shape.

For the hackathon organisers: shows the fields, the two scripts, and the Kima
place link, without shipping the whole dataset.

Each row carries `imprint_suspect`: NLI flags 14 pre-1800 records whose imprint
PLACE or DATE is falsified, and the normalised 951 repeats the fake (Offenbach
printed as "Amsterdam", Mantua 1676 as "Venice 1587", Belozerka really c. 1830).
See docs/place-match-residue.md §7. Never plot those rows silently.

Sampling is a STRIDE across the file, not the first n records: BHB is ordered so
that a head slice is dominated by a few presses.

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
FALSE = ROOT / "data" / "derived" / "false_imprints.tsv"
PROBE = ROOT / "data" / "derived" / "places_probe.tsv"
CORR = ROOT / "data" / "curated" / "place_corrections.tsv"
LATIN = re.compile(r"[A-Za-z]")

# Kima targets outside a plausible box for a pre-1800 Hebrew press are matching
# errors, not places: exact name match alone sent Altona -> Altona, KANSAS.
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = 27.0, 62.0, -11.0, 45.0


def plausible(k):
    try:
        la, lo = float(k.get("lat")), float(k.get("lon"))
    except (TypeError, ValueError):
        return False
    return LAT_MIN <= la <= LAT_MAX and LON_MIN <= lo <= LON_MAX


def corrections():
    """bhb romanised place -> the right Kima id, where exact match picks a wrong one.

    Exact name matching sends Altona to Altoona, KANSAS and Breslau to an
    ecclesiastical principality carrying US coordinates. These are curated
    overrides, applied before the name lookup. See docs/place-match-residue.md §8.
    """
    if not CORR.exists():
        return {}
    with open(CORR, encoding="utf-8") as fh:
        return {r["bhb_place_rom"]: r for r in csv.DictReader(fh, delimiter="\t")}


def probe_places():
    """(heb, rom) -> the probe's resolved place, as profile_places.py --fold left it.

    The probe is the authority for place resolution; this script must not
    re-derive it. Plain name equality here resolves fewer places than the probe
    does, because the probe folds diacritics and Hebrew matres lectionis -- so
    re-deriving understated coverage (Thessaloniki, Frankfurt am Main and
    Dyhernfurth came through blank while the load files had their QIDs).

    Regenerate the probe with --fold; without the flag it loses the fold matches
    and this lookup silently returns fewer places.
    """
    if not PROBE.exists():
        return {}
    with open(PROBE, encoding="utf-8") as fh:
        return {(r["bhb_place_heb"], r["bhb_place_rom"]): r
                for r in csv.DictReader(fh, delimiter="\t")
                if r.get("kima_id")}


def false_imprints():
    """bhb 001 -> note, for records whose imprint place/date NLI calls forged."""
    if not FALSE.exists():
        return {}
    with open(FALSE, encoding="utf-8") as fh:
        return {r["bhb_001"]: r["note"]
                for r in csv.DictReader(fh, delimiter="\t") if r.get("bhb_001")}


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
    ap.add_argument("--head", action="store_true",
                    help="take the first n records instead of a stride (not "
                         "representative; BHB is clustered by press)")
    a = ap.parse_args()

    bad = false_imprints()
    fix = corrections()
    probe = probe_places()

    krom, kheb, by_id = defaultdict(list), defaultdict(list), {}
    for row in csv.DictReader(open(KIMA, encoding="utf-8")):
        by_id[row["id"]] = row
        if row.get("primary_rom_full"):
            krom[base(row["primary_rom_full"])].append(row)
        if row.get("primary_heb_full"):
            kheb[base(row["primary_heb_full"])].append(row)

    all_recs = [json.loads(l) for l in gzip.open(BHB, "rt", encoding="utf-8")]
    if a.head:
        picked = all_recs[:a.n]
    else:
        step = max(1, len(all_recs) // a.n)
        picked = all_recs[::step][:a.n]

    rows = []
    for rec in picked:
        df = rec["marc"]["datafields"]
        n951 = [v.strip() for f in df if f["tag"] == "951"
                for c, v in f["subfields"] if c == "a" and v.strip()]
        heb = next((v for v in n951 if not LATIN.search(v)), "")
        rom = next((v for v in n951 if LATIN.search(v)), "")
        corrected = ""
        if rom in fix:
            k = by_id.get(fix[rom]["correct_kima_id"], {})
            suspect_place = not k
            corrected = f"CORRECTED from {fix[rom]['wrong_kima_name']}"
        elif (heb, rom) in probe:
            # the probe is the authority: it folds diacritics and matres
            # lectionis, which plain name equality here does not. Without this
            # the sample silently blanked Thessaloniki, Frankfurt am Main and
            # Dyhernfurth, understating coverage against the real dataset.
            pr = probe[(heb, rom)]
            k = by_id.get(pr["kima_id"], {})
            suspect_place = not k
            if pr["how"].startswith("fold"):
                corrected = f"matched by folding -> {pr['kima_rom']}"
        else:
            cands = krom.get(base(rom)) or kheb.get(base(heb)) or []
            ok = [c for c in cands if plausible(c)]
            k = ok[0] if ok else {}
            # a name hit outside the box is a false positive, not a location
            suspect_place = bool(cands) and not ok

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
            "imprint_suspect": ("FALSE_IMPRINT: " + bad[rec["marc"]["controlfields"]["001"]][:120])
                               if rec["marc"]["controlfields"].get("001") in bad
                               else ("IMPLAUSIBLE_PLACE_MATCH" if suspect_place else ""),
            "place_note": corrected,
        })

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    linked = sum(1 for r in rows if r["wikidata_id"])
    flagged = sum(1 for r in rows if r["imprint_suspect"])
    print(f"wrote {len(rows)} rows -> {out}  ({linked} with a Wikidata QID)")
    fixed = sum(1 for r in rows if r["place_note"])
    print(f"imprint_suspect flagged: {flagged}   place corrections applied: {fixed}")
    for r in rows:
        if r["imprint_suspect"]:
            print(f"  {r['bhb_id']}  {r['place_normalised_rom']:22} {r['imprint_suspect'][:70]}")


if __name__ == "__main__":
    main()
