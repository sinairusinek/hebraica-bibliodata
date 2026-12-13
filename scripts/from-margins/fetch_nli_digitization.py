"""Fetch NLI digitization / holdings status for each pre-1800 BHB record via the
Ex Libris Alma SRU endpoint (NO API KEY REQUIRED).

RUN THIS LOCALLY (needs real network; it will not run inside a sandbox).

For every MMS id in BHB/bhb_new_le1800.jsonl.gz it queries:
  https://nli.alma.exlibrisgroup.com/view/sru/972NNL_INST
      ?version=1.2&operation=searchRetrieve&recordSchema=marcxml
      &query=alma.mms_id=<MMS>

and extracts the availability fields Alma exposes:
  AVA -> physical holding   (library/collection/shelfmark; incl. microfilm surrogates)
  AVD -> in-house digital   ($c REMOTE_REPRESENTATION, $d Rosetta = NLI's own scan)
  AVE -> external online     (provider named in $n; raw $u is NOT in SRU)
  590 -> digitization notes  (provenance / intent, e.g. "suggested to Google")

Emits BHB/nli_digitization.tsv, one row per record:
  bhb_id  mms_id  n_ava  n_avd  n_ave  has_inhouse_scan  external_providers  notes

Field semantics were verified against live records (e.g. 990011634910205171).
CAVEATS baked into the output, not hidden:
  * AVE carries provider label only, not the click-through URL (needs Alma REST/Primo + key).
  * AVD presence = a digital representation is LINKED; confirm it is THIS edition's
    scan before treating it as definitive (representations can be loosely attached).

Usage:
    python3 BHB/scripts/fetch_nli_digitization.py                # all
    python3 BHB/scripts/fetch_nli_digitization.py --limit 50     # smoke test first
    python3 BHB/scripts/fetch_nli_digitization.py --resume       # skip done rows
"""

import argparse
import csv
import gzip
import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "BHB" / "bhb_new_le1800.jsonl.gz"
OUT = ROOT / "BHB" / "nli_digitization.tsv"

SRU = ("https://nli.alma.exlibrisgroup.com/view/sru/972NNL_INST"
       "?version=1.2&operation=searchRetrieve&recordSchema=marcxml"
       "&query=alma.mms_id={mms}")

# Alma's AVA/AVE/AVD arrive as datafields in the MARC namespace.
MARC_NS = "http://www.loc.gov/MARC21/slim"


def subfields(df):
    out = {}
    for sf in df.findall(f"{{{MARC_NS}}}subfield"):
        out.setdefault(sf.get("code"), []).append(sf.text or "")
    return out


def iiif_manifest(mms):
    """IIIF manifest URL, derivable from the MMS id with no extra request.
    Aleph number = MMS digits 3-11 (drop '99' prefix and '0205171' suffix).
    Only meaningful when a scan actually exists (AVD present)."""
    if not (mms.startswith("99") and mms.endswith("0205171") and len(mms) == 18):
        return ""
    aleph9 = mms[2:11]
    return f"http://iiif.nli.org.il/IIIFv21/DOCID/NNL_ALEPH{aleph9}/manifest"


def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    # numberOfRecords lives in the SRU namespace; just find it by localname
    nrec = None
    for el in root.iter():
        if el.tag.endswith("numberOfRecords"):
            nrec = el.text
            break
    ava = avd = ave = 0
    providers, notes = [], []
    nli_year = nli_place = ""
    for cf in root.iter(f"{{{MARC_NS}}}controlfield"):
        if cf.get("tag") == "008" and cf.text and len(cf.text) >= 11:
            if cf.text[7:11].isdigit():
                nli_year = cf.text[7:11]
    for df in root.iter(f"{{{MARC_NS}}}datafield"):
        tag = df.get("tag")
        if tag in ("260", "264") and not nli_place:
            sf = subfields(df)
            if sf.get("a"):
                nli_place = sf["a"][0]
        elif tag == "AVA":
            ava += 1
        elif tag == "AVD":
            avd += 1
        elif tag == "AVE":
            ave += 1
            sf = subfields(df)
            providers += [p.strip() for p in sf.get("n", []) if p.strip()]
        elif tag == "590":
            sf = subfields(df)
            notes += [a.strip() for a in sf.get("a", []) if a.strip()]
    return {
        "numberOfRecords": nrec,
        "n_ava": ava, "n_avd": avd, "n_ave": ave,
        "has_inhouse_scan": int(avd > 0),
        "nli_year": nli_year,
        "nli_place": nli_place,
        "external_providers": " || ".join(dict.fromkeys(providers)),
        "notes": " || ".join(dict.fromkeys(notes)),
    }


def place_key(s):
    """Loose place comparison across brackets/punctuation. Script/transliteration
    variants are NOT reconciled here -- year is the primary confidence signal;
    place agreement is a weaker secondary check."""
    return re.sub(r"[\s\[\](){}?.:;,]", "", s or "")


def mapping_confidence(bhb_year, nli_year, bhb_place, nli_place):
    """How well the BHB record agrees with the NLI record its link points at.
      confirmed  -- same year
      likely     -- year off by 1 (common on inferred/bracketed early dates)
      suspect    -- year differs by >1, or NLI year missing
    Place agreement is reported separately, not folded into the year verdict."""
    if not nli_year or not str(bhb_year).isdigit():
        return "suspect", ""
    delta = abs(int(nli_year) - int(bhb_year))
    verdict = "confirmed" if delta == 0 else ("likely" if delta == 1 else "suspect")
    pk_b, pk_n = place_key(bhb_place), place_key(nli_place)
    place = "" if not (pk_b and pk_n) else ("place_agree" if (pk_b in pk_n or pk_n in pk_b) else "place_differ")
    return verdict, place


def fetch(mms, tries=3):
    """HTTP via curl -- macOS system Python's SSL stalls on the TLS handshake;
    curl uses Secure Transport and is reliable. Passing the URL as argv (not
    through a shell) means the & separators need no quoting."""
    url = SRU.format(mms=mms)
    for attempt in range(tries):
        p = subprocess.run(
            ["curl", "-sS", "--max-time", "45", "-A", "MARGINS-research/1.0", url],
            capture_output=True)
        if p.returncode == 0 and b"<" in p.stdout:
            return p.stdout
        if attempt == tries - 1:
            raise RuntimeError(f"curl failed for {mms}: rc={p.returncode} {p.stderr[:200]!r}")
        time.sleep(2 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--sleep", type=float, default=0.3, help="seconds between requests")
    args = ap.parse_args()

    def bhb_place(rec):
        for df in rec.get("marc", {}).get("datafields", []):
            if df["tag"] == "260":
                for c, v in df["subfields"]:
                    if c == "a":
                        return v
        return ""

    ids = []
    for line in gzip.open(SRC, "rt", encoding="utf-8"):
        r = json.loads(line)
        if r.get("nli_mms_id"):
            ids.append((r["bhb_id"], r["nli_mms_id"], r.get("year_008"), bhb_place(r)))
    if args.limit:
        ids = ids[:args.limit]

    done = set()
    if args.resume and OUT.exists():
        with open(OUT, encoding="utf-8") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                done.add(row["mms_id"])

    cols = ["bhb_id", "mms_id", "numberOfRecords", "bhb_year", "nli_year",
            "map_confidence", "place_check", "n_ava", "n_avd", "n_ave",
            "has_inhouse_scan", "iiif_manifest", "external_providers", "notes"]
    mode = "a" if (args.resume and OUT.exists()) else "w"
    with open(OUT, mode, newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        if mode == "w":
            w.writeheader()
        for i, (bhb, mms, byear, bplace) in enumerate(ids, 1):
            if mms in done:
                continue
            try:
                rec = parse(fetch(mms))
                conf, place = mapping_confidence(byear, rec["nli_year"], bplace, rec["nli_place"])
                rec.update(bhb_id=bhb, mms_id=mms, bhb_year=byear,
                           map_confidence=conf, place_check=place,
                           iiif_manifest=iiif_manifest(mms) if rec["n_avd"] else "")
            except Exception as e:
                rec = {c: "" for c in cols}
                rec.update(bhb_id=bhb, mms_id=mms, bhb_year=byear, notes=f"ERROR: {e}")
            w.writerow(rec)
            if i % 100 == 0:
                fh.flush()
                print(f"{i:,}/{len(ids):,}  last={mms} scan={rec.get('has_inhouse_scan')} "
                      f"ext={rec.get('external_providers','')[:30]}")
            time.sleep(args.sleep)
    print(f"done -> {OUT}")


if __name__ == "__main__":
    main()
