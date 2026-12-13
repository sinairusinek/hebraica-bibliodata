"""Convert the BHB pre-1800 slice to cost-biblio-ds load shape.

Target: ULB-Darmstadt/cost-biblio-ds (PostgreSQL). Schema read from the public
repo's src/models.py, not guessed -- see docs/target-schema.md.

OUTPUT, and why this shape
--------------------------
Their own `scripts/05_generate_load_files.py` reads a curated CSV and writes the
load files. Rather than write `places_authority.csv` directly and bypass their
pipeline, this script emits BOTH:

  data/cost/places_final.csv      their CURATED input shape -- feeds their
                                  05_generate_load_files.py unchanged
  data/cost/places_authority.csv  the load file their script would produce
  data/cost/places_mapping.csv    ditto
  data/cost/bibliographic_records.csv
  data/cost/source_libraries.csv

Emitting the curated file means BHB enters by their pipeline, with their local-id
assignment, rather than around it. The two load files are emitted as well so the
result can be inspected and diffed without running their repo. Their grouping
logic is reimplemented here EXACTLY as their script does it -- group by
wikidata_id, sort keys, assign local ids from 1 -- so the two agree.

Column names are taken from what their script actually reads: raw_string,
norm_string, candidate_id, candidate_label, geonames_id, latitude, longitude,
country_qid.

THE FIVE CONSTRAINTS THAT BREAK A NAIVE LOAD (all verified in their models.py)
-----------------------------------------------------------------------------
1. `authority_places.wikidata_id` is UNIQUE, but several BHB place strings share
   one QID (Venice/Vnice, Thessaloniki/Tessaloniki). ONE row per QID; the several
   raw strings go to place_mappings. Measured here, not assumed.
2. `authority_places.geonames_id` is UNIQUE and some places have none. Written as
   an EMPTY FIELD, which their writer turns into None -> SQL NULL. Never '':
   Postgres permits many NULLs under UNIQUE but only one empty string.
3. `place_mappings.raw_string` is UNIQUE across ALL source libraries, so a bare
   `ווארשא` could collide with another project's row. Namespaced `BHB:<string>`
   by default; `--no-namespace` turns that off. THIS IS A DECISION FOR THE
   MAINTAINERS -- the flag is there so it can be changed in one place.
4. `language` is String(20) and SINGULAR; 1,829 BHB records are multilingual.
   The first 041 $a goes in the column and ALL codes are kept in
   `language_all` (not a target column -- carry it in raw_data or propose a
   record_language_association table).
5. `publication_date` is a real Date. BHB dates are often approximate
   (`[תק"ס 1800, בערך]`). A Date is emitted ONLY when the year is certain:
   008 year is 4 digits, is not 'uuuu'/'????', and 260 $c carries no
   approximation marker (בערך, ?, circa, ca.). Otherwise the field is EMPTY and
   the verbatim string is kept in publication_date_string. Nothing is fabricated;
   no day/month is ever invented -- a certain year becomes YYYY-01-01 and is
   flagged `date_is_year_only` so a consumer is not misled.

FALSE IMPRINTS are EXCLUDED by default (14 records NLI flags as having a
falsified place or date; ~5 are not pre-1800 at all). `--include-false` keeps
them, always carrying the `imprint_suspect` note. Never load them silently.

COUNTRY_QID is derived from Wikidata P17, and that needs care: P17 returns the
full HISTORICAL sequence of states, so Chufut-Kale lists seven (Crimean Khanate,
Russian Empire, USSR...). Statements carrying an end time (P582) are dropped and
rank=preferred wins, which leaves exactly one country for 154 of 158 QIDs. The
remaining 3 are genuinely contested or duplicated (Crimea: Ukraine/Russia) and
are left EMPTY with a note rather than resolved by a coin flip.

PLACE OF PUBLICATION uses 260 $a (the transcribed imprint) for
`place_of_publication`, per the target schema, while the place AUTHORITY link is
resolved from 951 $a (NLI's normalised toponym) via places_probe.tsv. Those are
deliberately different fields: 951 is what matches a gazetteer, 260 $a is what
the book says.

Usage:
  python3 scripts/convert_to_cost.py                  # writes data/cost/
  python3 scripts/convert_to_cost.py --include-false
  python3 scripts/convert_to_cost.py --no-namespace
  python3 scripts/convert_to_cost.py --refresh-countries   # re-query Wikidata
"""

import argparse
import csv
import gzip
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BHB = ROOT / "data" / "raw" / "bhb_new_le1800.jsonl.gz"
PROBE = ROOT / "data" / "derived" / "places_probe.tsv"
FALSE = ROOT / "data" / "derived" / "false_imprints.tsv"
COUNTRIES = ROOT / "data" / "curated" / "country_qids.json"
OUT = ROOT / "data" / "cost"

QID = re.compile(r"Q\d+")
API = "https://www.wikidata.org/w/api.php"
UA = "hebraica-bibliodata/1.0 (place reconciliation; keyless API use)"

SOURCE_CODE = "BHB"
SOURCE_NAME = "Bibliography of the Hebrew Book"
SOURCE_SITE = "https://www.nli.org.il/en/discover/hebrew-bibliography"

# Markers that make a year uncertain. בערך = "approximately".
APPROX = re.compile(r"בערך|\?|\bca\.|\bcirca\b|\bc\.\s*\d", re.I)


def subfields(field):
    d = {}
    for pair in field.get("subfields", []):
        if len(pair) >= 2:
            d.setdefault(pair[0], []).append(pair[1])
    return d


def get(rec, tag, code):
    """All values of one subfield, in record order."""
    out = []
    for f in rec["marc"]["datafields"]:
        if f.get("tag") == tag:
            out += subfields(f).get(code, [])
    return out


def first(rec, tag, code):
    v = get(rec, tag, code)
    return v[0].strip() if v else ""


def raw_key(heb, rom):
    """The BHB place string, as BOTH scripts together.

    MUST NOT be the romanised form alone. `place_mappings.raw_string` is UNIQUE,
    and NLI normalisation errors make one romanised form point at two towns:
    `קושטא` (Istanbul) is normalised to romanised "Izmir" in 3 records while
    `אזמיר` (İzmir, Q35997) uses the same romanisation for 65 -- see
    docs/place-match-residue.md §5. Keyed on rom alone, those two collide and
    the load fails on the UNIQUE constraint. The Hebrew+romanised pair is what
    actually identifies a BHB place, and 951 carries both by design.
    """
    h, r = (heb or "").strip(), (rom or "").strip()
    return f"{h} / {r}" if h and r else (h or r)


def clean(s):
    """Drop MARC's trailing ISBD punctuation, keep the text."""
    return re.sub(r"\s+", " ", (s or "")).strip(" /:;,.=").strip()


def certain_year(year_008, date_260c):
    """A 4-digit year with no approximation marker, else ''.

    Deliberately strict: publication_date is a real Date column, and a wrong
    date is worse than a missing one. See docs/target-schema.md §5.
    """
    y = str(year_008 or "").strip()   # year_008 arrives as an int
    if not re.fullmatch(r"\d{4}", y):
        return ""
    if y == "0000":
        return ""
    if APPROX.search(date_260c or ""):
        return ""
    return y


def load_probe():
    """(heb, rom) and rom -> the probe row, for the place authority link."""
    by_pair, by_rom, by_heb = {}, {}, {}
    with open(PROBE, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            if not QID.fullmatch((r["wikidata"] or "").strip()):
                continue
            by_pair[(r["bhb_place_heb"], r["bhb_place_rom"])] = r
            if r["bhb_place_rom"]:
                by_rom.setdefault(r["bhb_place_rom"], r)
            if r["bhb_place_heb"]:
                by_heb.setdefault(r["bhb_place_heb"], r)
    return by_pair, by_rom, by_heb


def false_imprints():
    if not FALSE.exists():
        return {}
    with open(FALSE, encoding="utf-8", newline="") as fh:
        return {r["bhb_001"]: r["note"]
                for r in csv.DictReader(fh, delimiter="\t") if r.get("bhb_001")}


def fetch_countries(qids):
    """QID -> country QID via P17, dropping ended states. See the docstring."""
    out = {}
    ids = sorted(qids)
    for i in range(0, len(ids), 50):
        ch = ids[i:i + 50]
        print(f"  wikidata P17 {i + 1}-{i + len(ch)} of {len(ids)}",
              file=sys.stderr)
        q = urllib.parse.urlencode({
            "action": "wbgetentities", "ids": "|".join(ch),
            "props": "claims", "format": "json"})
        req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as fh:
            ents = json.load(fh).get("entities", {})
        for qid, e in ents.items():
            cur = []
            for x in (e.get("claims") or {}).get("P17", []):
                ms = x["mainsnak"]
                if not ms.get("datavalue"):
                    continue
                cid = ms["datavalue"]["value"].get("id")
                if not cid or "P582" in (x.get("qualifiers") or {}):
                    continue      # P582 = end time, i.e. a former state
                cur.append((x.get("rank") == "preferred", cid))
            pref = [c for p, c in cur if p]
            vals = pref or [c for _, c in cur]
            uniq = list(dict.fromkeys(vals))
            out[qid] = uniq[0] if len(uniq) == 1 else ""
        time.sleep(0.2)
    return out


def countries(qids, refresh):
    if COUNTRIES.exists() and not refresh:
        cached = json.loads(COUNTRIES.read_text(encoding="utf-8"))
        if set(qids) <= set(cached):
            return cached
    got = fetch_countries(qids)
    COUNTRIES.parent.mkdir(parents=True, exist_ok=True)
    COUNTRIES.write_text(json.dumps(got, indent=1, sort_keys=True),
                         encoding="utf-8")
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-false", action="store_true",
                    help="keep the 14 falsified imprints (flagged, never silent)")
    ap.add_argument("--no-namespace", action="store_true",
                    help="do not prefix place_mappings.raw_string with 'BHB:'")
    ap.add_argument("--refresh-countries", action="store_true")
    ap.add_argument("-o", "--out", default="data/cost")
    a = ap.parse_args()

    outdir = ROOT / a.out
    outdir.mkdir(parents=True, exist_ok=True)
    by_pair, by_rom, by_heb = load_probe()
    bad = false_imprints()
    stat = Counter()

    # ---- pass 1: records, and which raw place strings occur -------------
    records, raw_for_qid = [], defaultdict(set)
    for line in gzip.open(BHB, "rt", encoding="utf-8"):
        rec = json.loads(line)
        stat["read"] += 1
        alma = str(rec.get("alma_mms_id_bhb") or "")
        note = bad.get(alma, "")
        if note and not a.include_false:
            stat["excluded_false_imprint"] += 1
            continue

        p951 = get(rec, "951", "a")
        heb = rom = ""
        for v in p951:
            if re.search(r"[א-ת]", v):
                heb = heb or v.strip()
            elif v.strip():
                rom = rom or v.strip()
        pr = (by_pair.get((heb, rom)) or by_rom.get(rom) or by_heb.get(heb)
              or {})
        qid = (pr.get("wikidata") or "").strip()
        if qid:
            stat["place_resolved"] += 1
            # The raw string that will carry the mapping: the normalised 951
            # romanised form, falling back to Hebrew when there is none.
            raw_for_qid[qid].add(raw_key(heb, rom))
        else:
            stat["place_unresolved"] += 1

        langs = [v.strip() for v in get(rec, "041", "a") if v.strip()]
        if len(langs) > 1:
            stat["multilingual"] += 1
        date_c = clean(first(rec, "260", "c"))
        year = certain_year(rec.get("year_008"), date_c)
        if year:
            stat["date_certain"] += 1
        else:
            stat["date_uncertain"] += 1

        # 260 $b is the OLD $f: the PRINTER. See scripts/extract_imprint.py.
        printer = clean(first(rec, "260", "b")) or clean(first(rec, "260", "f"))

        records.append({
            "identifier": (rec.get("bhb_id") or alma or "")[:100],
            "source_library_code": SOURCE_CODE,
            "title": clean(first(rec, "245", "a")),
            "subtitle": clean(first(rec, "245", "b")),
            "place_of_publication": clean(first(rec, "260", "a")),
            "publication_date": f"{year}-01-01" if year else "",
            "date_is_year_only": "1" if year else "",
            "publication_date_string": date_c[:100],
            "other_publication_info": printer,
            "language": (langs[0] if langs else "")[:20],
            "language_all": ";".join(langs),
            "edition": clean(first(rec, "250", "a")),
            "type_of_piece": (rec["marc"]["leader"] or " " * 8)[6:8].strip(),
            "place_wikidata_id": qid,
            "place_raw_string": raw_key(heb, rom),
            "nli_mms_id": str(rec.get("nli_mms_id") or ""),
            "alma_mms_id_bhb": alma,
            "imprint_suspect": note,
        })

    # ---- pass 2: the place authority, ONE ROW PER QID -------------------
    qids = sorted(raw_for_qid)
    cq = countries(set(qids), a.refresh_countries)
    probe_by_qid = {}
    with open(PROBE, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            q = (r["wikidata"] or "").strip()
            if QID.fullmatch(q):
                probe_by_qid.setdefault(q, r)

    def ns(s):
        return s if a.no_namespace else f"{SOURCE_CODE}:{s}"

    curated = []
    for q in qids:
        p = probe_by_qid.get(q, {})
        gn = (p.get("geonames") or "").strip()
        if gn in ("NULL", "0"):
            gn = ""
        for raw in sorted(raw_for_qid[q]):
            curated.append({
                "raw_string": ns(raw),
                "norm_string": p.get("kima_rom", ""),
                "candidate_id": q,
                "candidate_label": re.sub(r"\s*\(.*?\)\s*", "",
                                          p.get("kima_rom", "")).strip(),
                "geonames_id": gn,
                "latitude": (p.get("lat") or "").strip(),
                "longitude": (p.get("lon") or "").strip(),
                "country_qid": cq.get(q, ""),
                "kima_id": p.get("kima_id", ""),
            })

    # Their 05_generate_load_files.py grouping, reproduced exactly.
    groups = defaultdict(list)
    for row in curated:
        groups[row["candidate_id"]].append(row)
    authority, mapping = [], []
    local = 1
    for key in sorted(groups):
        g = groups[key]
        f0 = g[0]
        authority.append({
            "id": local,
            "wikidata_id": key,
            "geonames_id": f0["geonames_id"],     # empty -> None -> SQL NULL
            "latitude": f0["latitude"],
            "longitude": f0["longitude"],
            "country_qid": f0["country_qid"],
            "preferred_name_en": f0["candidate_label"] or f0["norm_string"],
        })
        for row in g:
            mapping.append({"raw_string": row["raw_string"], "place_id": local})
        local += 1
    qid_to_local = {r["wikidata_id"]: r["id"] for r in authority}
    for r in records:
        r["place_id"] = qid_to_local.get(r["place_wikidata_id"], "")

    def write(name, rows, fields):
        p = outdir / name
        with open(p, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"  {p.relative_to(ROOT)}  {len(rows)} rows", file=sys.stderr)

    write("places_final.csv", curated,
          ["raw_string", "norm_string", "candidate_id", "candidate_label",
           "geonames_id", "latitude", "longitude", "country_qid", "kima_id"])
    write("places_authority.csv", authority,
          ["id", "wikidata_id", "geonames_id", "latitude", "longitude",
           "country_qid", "preferred_name_en"])
    write("places_mapping.csv", mapping, ["raw_string", "place_id"])
    write("bibliographic_records.csv", records,
          ["identifier", "source_library_code", "title", "subtitle",
           "place_of_publication", "place_id", "publication_date",
           "date_is_year_only", "publication_date_string",
           "other_publication_info", "language", "language_all", "edition",
           "type_of_piece", "nli_mms_id", "alma_mms_id_bhb",
           "imprint_suspect"])
    write("source_libraries.csv",
          [{"name": SOURCE_NAME, "code": SOURCE_CODE, "website": SOURCE_SITE,
            "description": "Hebrew-script imprints printed before 1800 "
                           "(Hebrew, Yiddish, Ladino and other Jewish "
                           "languages), National Library of Israel."}],
          ["name", "code", "description", "website"])

    shared = {q: len(v) for q, v in raw_for_qid.items() if len(v) > 1}
    nogn = sum(1 for r in authority if not r["geonames_id"])
    nocq = sum(1 for r in authority if not r["country_qid"])
    print("\nstats", file=sys.stderr)
    for k in ("read", "excluded_false_imprint", "place_resolved",
              "place_unresolved", "multilingual", "date_certain",
              "date_uncertain"):
        print(f"  {k:<24} {stat[k]:>6}", file=sys.stderr)
    print(f"  {'authority rows (QIDs)':<24} {len(authority):>6}", file=sys.stderr)
    print(f"  {'mapping rows':<24} {len(mapping):>6}", file=sys.stderr)
    print(f"  {'QIDs with >1 raw string':<24} {len(shared):>6}", file=sys.stderr)
    print(f"  {'geonames_id NULL':<24} {nogn:>6}", file=sys.stderr)
    print(f"  {'country_qid empty':<24} {nocq:>6}", file=sys.stderr)
    if not a.include_false:
        print("\n14 falsified imprints EXCLUDED; --include-false keeps them.",
              file=sys.stderr)


if __name__ == "__main__":
    main()
