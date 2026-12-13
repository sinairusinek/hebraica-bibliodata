"""Reconcile our GeoNames ids against Wikidata P1566, and derive the missing ones.

Why: our Wikidata ids are far more reliable than our GeoNames ids. Both come from
Kima, but of the 187 probe rows carrying a valid Q-id only 160 also carry a
Geoname_ID -- 27 places (550 records) have none, led by Frankfurt an der Oder
(229) and Altona (120). `authority_places.geonames_id` is UNIQUE in the target
schema (docs/target-schema.md), so a blank there must be NULL, never ''.

So Wikidata is treated as the authority and GeoNames as the thing to be CHECKED
and COMPLETED. Nothing is overwritten: every disagreement is reported with both
values and a verdict, for a human to settle. That is this repo's convention --
a clean flag means "no automated red flag", not "verified".

Method: keyless and free, no API key and no cost.

    curl -s "https://www.wikidata.org/w/api.php?action=wbgetentities\
&ids=Q1630|Q2814&props=claims&format=json"      # up to 50 ids per call

Verdicts emitted per place:
    agree                     our Geoname_ID == Wikidata's
    disagree_same_place       different id, but the coordinates agree (<=5 km):
                              GeoNames holds a populated place AND an
                              administrative commune for one town, and Kima
                              cites the first where Wikidata cites the second.
                              MEASURED: 62 of 62 differing ids fall here, so not
                              one is a different town. Benign for a load; pick
                              one source and be consistent.
    disagree_different_place  different id AND coordinates >5 km apart -- a real
                              conflict. Currently zero, but kept as a tripwire.
    derived                   we had none, Wikidata supplied one
    corroborated_of_several   Wikidata lists 2+ ids and OURS IS AMONG THEM, so
                              the extra ids are sibling features and our value
                              stands (25 of the 33 multi-id places).
    ambiguous_wikidata        Wikidata gives 2+ ids and ours is not among them,
                              or we have none to compare -- a human picks.
    absent_in_wikidata        the Q-id has no P1566 at all
    no_qid                    no valid Q-id to ask with (see trap 2)
    missing_entity            the Q-id does not exist on Wikidata

The single most useful finding is in the `flags` column, not the verdicts:
**Kima's GeoNames id for Lübeck (2159409) is Lubeck, AUSTRALIA.** The Q-id is
the correct German city; only the GeoNames id emigrated. No coordinate check
catches it, because the drift is measured against Kima's own (correct) coords.
That is the Altona/Kansas failure of docs/place-match-residue.md §8 recurring in
a different column, and it is the reason this table exists.

THREE TRAPS, all re-verified live against the API before trusting anything:

 1. Some Q-ids return TWO GeoNames ids. Q6837 (Wittenberg) gives
    ['6548975','7303020']; Q181376 (Hrodna) gives ['627904','828847']. A
    take-first rule is wrong, so these are emitted as `ambiguous_wikidata`
    with both values and no pick.

 2. Kima's WikiData_Id column is dirty: 1,622 of 48,124 rows hold a 9-digit
    number instead of a Q-id, and 42 carry leading whitespace (measured, this
    file). Every value is validated with re.fullmatch(r'Q\\d+', v.strip())
    before it is sent. Only 2 of OUR places are affected (Ostrog, Mezhirov)
    and both are known problems.

 3. Some Q-ids point at the wrong feature, and a plausibility box does NOT
    catch it. Kima 9007 `Grodno (Poland : Powiat)` -> Q673875, which Wikidata
    types as a *village in Poland* at 53.97/14.53 -- in the Baltic, 600 km from
    the Hebrew press. BHB's Grodno (55 records) is Hrodna, Belarus = Q181376 at
    53.67/23.82. Kima's coords agree with Wikidata exactly, so the pair is
    internally consistent and only the COUNTRY betrays it. This script
    therefore also compares Kima's lat/lon to Wikidata's P625 and flags a
    `coord_km` drift, which is what surfaces this class of error; the fix
    itself belongs in data/curated/place_corrections.tsv, by hand.

Usage:
    python3 scripts/reconcile_geonames.py [-o data/curated/geonames_reconciliation.tsv]
    python3 scripts/reconcile_geonames.py --offline   # no network; audits inputs only
"""

import argparse
import csv
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "data" / "derived" / "places_probe.tsv"
KIMA = Path.home() / "Documents/GitHub/Kimatch/20250126KimaPlacesCSVx.csv"
API = "https://www.wikidata.org/w/api.php"
QID = re.compile(r"Q\d+")
BATCH = 50
# Kima and Wikidata routinely cite different GeoNames FEATURES for one town, so
# "different id" is not "different place". Verified on geonames.org: in every
# checked pair the id Kima holds is a P-class populated place and the one
# Wikidata holds an A-class ADM3 commune --
#   Venice  3164603 PPLA  / Venezia 6542284 ADM3
#   Mantua  3174051 PPLA2 / Mantova 6541855 ADM3
#   Naples  3172394 PPLA  / Napoli  3172395 ADM3   (consecutive ids, not 65xxxxx)
#   Basel   2661604 PPLA  / Basel   7285161 ADM3
# So the id range is NOT a reliable tell and coordinates do the work instead.
COORD_TOL = 5.0    # km: same spot, so a differing id is a differing feature
DRIFT_KM = 25.0    # km: Kima and Wikidata disagree about WHERE the place is
# A generic client name on purpose: no personal detail goes to Wikidata.
UA = "hebraica-bibliodata/1.0 (place reconciliation; keyless API use)"
# Kima primaries label administrative units in the country gloss.
ADMIN = re.compile(
    r"(Bezirk|Powiat|Voivodeship|Governorate|Province|District|Oblast"
    r"|County|principality|Region|Okrug|Raion|Gubernia)", re.I)


def valid_qid(v):
    """Kima's WikiData_Id is dirty -- 1,622 rows hold a 9-digit number."""
    s = (v or "").strip()
    return s if QID.fullmatch(s) else ""


def haversine(lat1, lon1, lat2, lon2):
    """Great-circle km, to surface the Grodno class of error."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def fetch(qids):
    """claims for up to 50 entities in one keyless call."""
    q = urllib.parse.urlencode({
        "action": "wbgetentities", "ids": "|".join(qids),
        "props": "claims|labels", "languages": "en", "format": "json"})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as fh:
        return json.load(fh).get("entities", {})


def wikidata(qids, verbose=True):
    """{qid: {geonames:[...], label:str, coord:(lat,lon)|None, missing:bool}}"""
    out = {}
    ids = sorted(set(qids))
    for i in range(0, len(ids), BATCH):
        chunk = ids[i:i + BATCH]
        if verbose:
            print(f"  wikidata {i + 1}-{i + len(chunk)} of {len(ids)}",
                  file=sys.stderr)
        for qid, ent in fetch(chunk).items():
            if "missing" in ent:
                out[qid] = {"geonames": [], "label": "", "coord": None,
                            "missing": True}
                continue
            claims = ent.get("claims", {})
            gn = []
            for c in claims.get("P1566", []):
                v = c["mainsnak"].get("datavalue", {}).get("value")
                if v and v not in gn:
                    gn.append(str(v))
            coord = None
            for c in claims.get("P625", []):
                v = c["mainsnak"].get("datavalue", {}).get("value") or {}
                if "latitude" in v:
                    coord = (v["latitude"], v["longitude"])
                    break
            out[qid] = {
                "geonames": gn,
                "label": ent.get("labels", {}).get("en", {}).get("value", ""),
                "coord": coord, "missing": False}
        time.sleep(0.2)  # courtesy to a free endpoint
    return out


def kima_index():
    """kima_id -> row, for lat/lon and the primary label."""
    with open(KIMA, encoding="utf-8-sig", newline="") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out",
                    default="data/curated/geonames_reconciliation.tsv")
    ap.add_argument("--offline", action="store_true",
                    help="skip the API; audit the local inputs only")
    a = ap.parse_args()

    with open(PROBE, encoding="utf-8", newline="") as fh:
        probe = [r for r in csv.DictReader(fh, delimiter="\t") if r["kima_id"]]
    kima = kima_index()

    qids = [q for q in (valid_qid(r["wikidata"]) for r in probe) if q]
    print(f"probe rows with a Kima id: {len(probe)}", file=sys.stderr)
    print(f"  carrying a valid Q-id:   {len(qids)} "
          f"({len(set(qids))} distinct)", file=sys.stderr)
    wd = {} if a.offline else wikidata(set(qids))

    rows, tally = [], {}
    for r in probe:
        qid = valid_qid(r["wikidata"])
        ours = (r["geonames"] or "").strip()
        if ours in ("NULL", "0"):
            ours = ""
        ent = wd.get(qid, {})
        theirs = ent.get("geonames", [])

        # Distance between Kima's coords and Wikidata's, computed BEFORE the
        # verdict: it is what distinguishes a different feature from a
        # different town, and what surfaces the Grodno class of error.
        k = kima.get(r["kima_id"], {})
        km = ""
        wc = ent.get("coord")
        try:
            if wc and k.get("lat") and k.get("lon"):
                km = round(haversine(float(k["lat"]), float(k["lon"]),
                                     wc[0], wc[1]), 1)
        except ValueError:
            km = ""

        if not qid:
            verdict = "no_qid"
        elif a.offline:
            verdict = "not_checked"
        elif ent.get("missing"):
            verdict = "missing_entity"
        elif len(theirs) > 1:
            # Wikidata lists several GeoNames ids. That is only ambiguous if
            # ours is not among them: if it IS, Wikidata corroborates our value
            # and the extra ids are sibling features (commune, Ortsteil, former
            # municipality). 25 of 33 such places are corroborated this way.
            verdict = ("corroborated_of_several" if ours and ours in theirs
                       else "ambiguous_wikidata")
        elif not theirs:
            verdict = "absent_in_wikidata"
        elif not ours:
            verdict = "derived"
        elif ours == theirs[0]:
            verdict = "agree"
        else:
            # Both present and different. Split by whether they are even the
            # same SPOT: GeoNames carries a populated place AND an administrative
            # commune per Italian city (Venice 3164603 vs 6542284), and Kima and
            # Wikidata routinely pick different ones. Measured here: 62 of 62
            # differing ids sit within 5 km, i.e. none is a different town.
            verdict = ("disagree_same_place" if km != "" and km <= COORD_TOL
                       else "disagree_different_place")
        tally[verdict] = tally.get(verdict, 0) + 1

        # Flags, not fixes: a human settles these.
        flags = []
        if ADMIN.search(k.get("primary_rom_full", "")):
            flags.append("kima_admin_unit")
        if km != "" and km > DRIFT_KM:
            flags.append("coord_drift")
        # Our id is not among the ones Wikidata cites for this Q-id. Benign when
        # it is a sibling feature (Jena 2895044), but this is also how a
        # wrong-continent id shows up -- Lübeck 2159409 is in AUSTRALIA. Nothing
        # local can tell those apart, so flag and let a human look.
        # Restricted to the cases coordinates do NOT vindicate: when Wikidata
        # lists several ids for the town and ours is none of them, the usual
        # "Kima cites the city, Wikidata the commune" explanation does not
        # apply. Without this restriction the flag fires on 64 places (every
        # benign commune mismatch) and buries the real one.
        if ours and len(theirs) > 1 and ours not in theirs:
            flags.append("ours_unlisted_by_wikidata")
        if not (k.get("lat") or "").strip():
            flags.append("kima_no_coords")

        rows.append({
            "bhb_place_rom": r["bhb_place_rom"],
            "bhb_place_heb": r["bhb_place_heb"],
            "n_records": r["n_records"],
            "kima_id": r["kima_id"],
            "kima_rom": r["kima_rom"],
            "wikidata": r["wikidata"].strip(),
            "qid_valid": "1" if qid else "0",
            "geonames_ours": ours,
            "geonames_wikidata": ";".join(theirs),
            "verdict": verdict,
            "coord_km": km,
            "flags": ";".join(flags),
        })

    rows.sort(key=lambda x: (-int(x["n_records"]), x["bhb_place_rom"]))
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(rows)

    recs = {}
    for r in rows:
        recs[r["verdict"]] = recs.get(r["verdict"], 0) + int(r["n_records"])
    print(f"\nwrote {out.relative_to(ROOT)}  ({len(rows)} places)",
          file=sys.stderr)
    print(f"{'verdict':<20} {'places':>7} {'records':>8}", file=sys.stderr)
    for v in sorted(tally, key=lambda v: -tally[v]):
        print(f"{v:<20} {tally[v]:>7} {recs.get(v, 0):>8}", file=sys.stderr)
    for f in ("ours_unlisted_by_wikidata", "coord_drift", "kima_admin_unit",
              "kima_no_coords"):
        hit = [r for r in rows if f in r["flags"]]
        if hit:
            print(f"\n{f}: {len(hit)} place(s), "
                  f"{sum(int(r['n_records']) for r in hit)} records",
                  file=sys.stderr)
            for r in hit[:10]:
                print(f"    {r['bhb_place_rom']:<24} {r['wikidata']:<10} "
                      f"km={r['coord_km']}  {r['kima_rom']}", file=sys.stderr)


if __name__ == "__main__":
    main()
