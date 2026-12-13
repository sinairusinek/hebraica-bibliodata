#!/usr/bin/env python3
"""Match JTS printed records to NLI (language harvests + BHB, which carries NLI ids).

Keys, strongest first:
  nli_id    JTS 035 "(NLI)…" or an NLI system number in 035
  bhb_id    510 "Bibliography of the Hebrew Book" $c (UB Basel cites it)
  oclc      shared (OCoLC) number
  title+yr  normalised Hebrew title (JTS 880/245, NLI/BHB 245), same 008 year,
            token overlap >= 0.6 on the first 6 significant words
Reports overlap, and what each side adds (structured translation signals, vocab hits).

    python3 -I survey/match_catalogues.py --out private/match/jts_nli.tsv
"""
import argparse
import difflib
import unicodedata
import collections
import csv
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from analyse_marc import analyse  # noqa: E402
from vocab_scan import STRUCT, info, load, norm  # noqa: E402

BHB = os.path.expanduser("~/Documents/GitHub/Margins/BHB/bhb_new_le1800.jsonl.gz")
STOP = {"ספר", "והוא", "הוא", "עם", "על", "של", "את", "כל", "אשר", "וגם", "ועוד", "חלק", "סדר", "די", "דאס", "איין", "דער", "און", "אונ'", "מיט"}


def toks(s):
    s = norm(s)
    s = re.sub(r"[^א-תA-Za-z0-9 ]", " ", s.replace('"', "").replace("'", ""))
    return [t for t in s.split() if t not in STOP and len(t) > 1][:6]


def hebrew_title(rec):
    t245, t880 = "", ""
    for f in rec["fields"]:
        if not isinstance(f[3], list):
            continue
        if f[0] == "245":
            t245 = " ".join(v for c, v in f[3] if c in "ab")
        elif f[0] == "880" and any(c == "6" and v.startswith("245") for c, v in f[3]):
            t880 = " ".join(v for c, v in f[3] if c in "ab")
    return t880 if re.search(r"[א-ת]", t880) else t245


def bhb_ids(rec):
    out = set()
    for f in rec["fields"]:
        if f[0] == "510" and isinstance(f[3], list) and any("Hebrew Book" in v for c, v in f[3] if c == "a"):
            out |= {v.strip().lstrip("0") for c, v in f[3] if c == "c" and v.strip().isdigit()}
            # K10plus puts the number in $a: "Bibliography of the Hebrew Book 000175364"
            out |= {m.lstrip("0") for c, v in f[3] if c == "a" for m in re.findall(r"Hebrew Book\D*(\d{4,})", v)}
    return out


def ids(rec):
    oclc, nli = set(), set()
    for f in rec["fields"]:
        if f[0] == "035" and isinstance(f[3], list):
            for c, v in f[3]:
                if c != "a":
                    continue
                m = re.match(r"\((OCoLC|NLI|IsJJNL)\)\D*(\d+)", v)
                if not m:
                    continue
                if m.group(1) == "OCoLC":
                    oclc.add(m.group(2).lstrip("0"))
                elif m.group(1) == "NLI":
                    nli.add(m.group(2))
                else:  # NLI Aleph system number → MMS
                    nli.add("99" + m.group(2).zfill(9)[-9:] + "0205171")
    return oclc, nli


HEB2SK = {"ב": "b", "ג": "g", "ד": "d", "ז": "z", "ח": "x", "ט": "t", "כ": "k", "ך": "k", "ל": "l", "מ": "m", "ם": "m",
          "נ": "n", "ן": "n", "ס": "s", "פ": "p", "ף": "p", "צ": "ts", "ץ": "ts", "ק": "k", "ר": "r", "ש": "s", "ת": "t"}


def skel_heb(s):
    """Consonant skeleton of a Hebrew-script title: vowel letters (א ה ו י ע) dropped, similar sounds merged."""
    s = norm(s)
    return "".join(HEB2SK.get(ch, "") for ch in s)


def skel_lat(s):
    """Same skeleton from an ALA-LC / YIVO romanisation."""
    s = s.lower().replace("ḥ", "x").replace("kh", "k").replace("sh", "s").replace("ch", "x")
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    s = s.replace("ph", "p").replace("f", "p").replace("v", "b").replace("w", "b").replace("q", "k").replace("c", "k").replace("j", "g")
    return "".join(ch for ch in s if ch in "bgdzxtklmnsprx")


def skel(title):
    return skel_heb(title) if re.search(r"[\u05d0-\u05ea]", title) else skel_lat(title)


HEBNUM = {"א": 1, "ב": 2, "ג": 3, "ד": 4, "ה": 5, "ו": 6, "ז": 7, "ח": 8, "ט": 9, "י": 10, "כ": 20, "ך": 20, "ל": 30, "מ": 40,
          "ם": 40, "נ": 50, "ן": 50, "ס": 60, "ע": 70, "פ": 80, "ף": 80, "צ": 90, "ץ": 90, "ק": 100, "ר": 200, "ש": 300, "ת": 400}


def year_of(rec):
    """Best-guess Gregorian year. Repairs JTS's RTL-reversed digits (0871 → 1780) and reads Hebrew-letter years (תק"מ → 1780).
    Returns (year:int|None, how:str)."""
    f008 = next((f[3] for f in rec["fields"] if f[0] == "008" and isinstance(f[3], str)), "")
    d1 = f008[7:11]
    if d1.isdigit() and 1450 <= int(d1) <= 1950:
        return int(d1), "008"
    imp = " ".join(v for f in rec["fields"] if f[0] in ("260", "264") and isinstance(f[3], list) for c, v in f[3] if c == "c")
    for tok in [d1, f008[11:15]] + re.findall(r"\d{4}", imp):
        if tok.isdigit() and 1450 <= int(tok[::-1]) <= 1950:
            return int(tok[::-1]), "reversed"
    for tok in re.findall(r"\d{4}", imp):
        if 1450 <= int(tok) <= 1950:
            return int(tok), "imprint"
    m = re.search(r'(?<![\u05d0-\u05ea])(ת[\u05d0-\u05ea"\'״׳]{1,5})(?![\u05d0-\u05ea])', imp)
    if m:
        v = sum(HEBNUM.get(ch, 0) for ch in m.group(1))
        if 200 <= v <= 800:
            return 5000 + v - 3760, "hebrew-letters"
    return None, "none"


def jacc(a, b):
    a, b = set(a), set(b)
    return len(a & b) / max(1, len(a | b))


def build_nli_index(vocab_path, skip=("nli_ger", "nli_und", "nli_mul", "nli_gmh", "nli_ut_jrb")):
    """NLI side: language harvests + BHB (BHB keyed by NLI MMS where it has one). Returns nli, by_year, by_oclc, by_bhb, vocab."""
    strong = {"explicit", "bilingual", "catalogue"}
    vocab = {}
    for r in csv.DictReader(open(vocab_path), delimiter="\t"):
        vocab[(r["source"], r["id"])] = bool(set(r["classes"].split(";")) & strong)

    # NLI side: language harvests + BHB (keyed by NLI MMS where BHB has one)
    nli = {}
    for p in sorted(glob.glob("private/harvest/nli_*_pre1800.jsonl")):
        src = os.path.basename(p).replace("_pre1800.jsonl", "")
        if src in skip:
            continue
        for rec in load(p):
            d = info(rec)
            if d["type"] != "print" or rec["mms_id"] in nli:
                continue
            sig, _ = analyse(rec)
            oclc, _ = ids(rec)
            nli[rec["mms_id"]] = {"src": src, "year": d["date"], "toks": toks(hebrew_title(rec)), "sk": skel_heb(hebrew_title(rec))[:24], "oclc": oclc, "title": hebrew_title(rec)[:100],
                                  "struct": bool(sig & STRUCT), "vocab": vocab.get((src, rec["mms_id"]), False), "bhb": False}
    by_bhb = {}
    for rec in load(BHB):
        mid = rec["mms_id"]
        by_bhb[str(rec.get("bhb_id", "")).lstrip("0")] = mid
        d = info(rec)
        sig, _ = analyse(rec)
        e = nli.get(mid)
        v = vocab.get(("bhb", mid), False)
        if e:
            e["bhb"] = True
            e["struct"] |= bool(sig & STRUCT)
            e["vocab"] |= v
        else:
            nli[mid] = {"src": "bhb", "year": d["date"], "toks": toks(hebrew_title(rec)), "sk": skel_heb(hebrew_title(rec))[:24], "oclc": set(), "title": hebrew_title(rec)[:100],
                        "struct": bool(sig & STRUCT), "vocab": v, "bhb": True}
    by_year = collections.defaultdict(list)
    by_oclc = {}
    for k, e in nli.items():
        by_year[e["year"]].append(k)
        for o in e["oclc"]:
            by_oclc[o] = k

    return nli, by_year, by_oclc, by_bhb, vocab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--vocab", default="private/vocab/hits_v4.tsv")
    ap.add_argument("--side", default="jts", help="harvest prefix of the catalogue to match against NLI (jts, uva)")
    ap.add_argument("--files", nargs="*", help="match these JSONL files instead of the --side language harvests (e.g. e-rara)")
    a = ap.parse_args()
    nli, by_year, by_oclc, by_bhb, vocab = build_nli_index(a.vocab)

    rows = []
    for p in a.files or sorted(glob.glob(f"private/harvest/{a.side}_*_pre1800.jsonl")):
        src = os.path.basename(p).replace("_pre1800.jsonl", "").replace(".jsonl", "")
        if not a.files and src.split("_")[-1] not in ("yid", "lad", "jrb", "jpr"):
            continue
        for rec in load(p):
            d = info(rec)
            if d["type"] != "print":
                continue
            sig, _ = analyse(rec)
            oclc, nids = ids(rec)
            t = toks(hebrew_title(rec))
            yr, yhow = year_of(rec)
            d["date"] = str(yr) if yr else d["date"]
            how, hit, score = "none", "", 0.0
            if yr and yr > 1800:
                how = "post-1800"
            for b in (bhb_ids(rec) if how == "none" else []):
                if b in by_bhb:
                    how, hit, score = "bhb_510", by_bhb[b], 1.0
                    break
            for n in (nids if how == "none" and not hit else []):
                if n in nli:
                    how, hit, score = "nli_id", n, 1.0
                    break
            if not hit and how == "none":
                for o in oclc:
                    if o in by_oclc:
                        how, hit, score = "oclc", by_oclc[o], 1.0
                        break
            if not hit and how == "none" and t:
                best = max(((jacc(t, nli[k]["toks"]), k) for k in by_year.get(d["date"], [])), default=(0, ""))
                if best[0] >= 0.6:
                    how, hit, score = "title+year", best[1], round(best[0], 2)
            if not hit and how == "none" and d["date"].isdigit():
                sk = skel(hebrew_title(rec))[:24]
                if len(sk) >= 6:
                    y = int(d["date"])
                    pool = [k for yy in (y - 1, y, y + 1) for k in by_year.get(str(yy), [])]
                    best = max(((difflib.SequenceMatcher(None, sk, nli[k]["sk"]).ratio(), k) for k in pool if nli[k]["sk"]), default=(0, ""))
                    if best[0] >= 0.8:
                        how, hit, score = "skeleton+year", best[1], round(best[0], 2)
            e = nli.get(hit, {})
            rows.append({
                "jts_src": src, "jts_id": rec["mms_id"], "year": d["date"], "year_how": yhow, "lang008": d["lang008"], "title": hebrew_title(rec)[:120],
                "how": how, "score": score, "nli_id": hit, "nli_src": e.get("src", ""), "in_bhb": int(e.get("bhb", False)),
                "jts_struct": int(bool(sig & STRUCT)), "jts_vocab": int(vocab.get((src, rec["mms_id"]), False)),
                "nli_struct": int(e.get("struct", False)), "nli_vocab": int(e.get("vocab", False)),
            })
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(rows)

    c = collections.Counter(r["how"] for r in rows)
    print(f"{a.side.upper()} printed records: {len(rows)}; matched: {sum(v for k, v in c.items() if k not in ('none', 'post-1800'))}  {dict(c)}")
    print(f"  {a.side.upper()} dates: repaired", sum(1 for r in rows if r["year_how"] in ("reversed", "imprint", "hebrew-letters")), dict(collections.Counter(r["year_how"] for r in rows)))
    m = [r for r in rows if r["how"] not in ("none", "post-1800")]
    print("  matched to NLI language harvest:", sum(1 for r in m if r["nli_src"] != "bhb"), "| only via BHB:", sum(1 for r in m if r["nli_src"] == "bhb"))
    jc = lambda r: r["jts_struct"] or r["jts_vocab"]
    nc = lambda r: r["nli_struct"] or r["nli_vocab"]
    print(f"  matched pairs — candidate on {a.side.upper()} only:", sum(1 for r in m if jc(r) and not nc(r)),
          "| NLI side only:", sum(1 for r in m if nc(r) and not jc(r)), "| both:", sum(1 for r in m if jc(r) and nc(r)),
          "| neither:", sum(1 for r in m if not jc(r) and not nc(r)))
    print(f"  structured on {a.side.upper()} but not on NLI side:", sum(1 for r in m if r["jts_struct"] and not r["nli_struct"]))
    u = [r for r in rows if r["how"] == "none"]
    print(f"  unmatched {a.side.upper()} printed:", len(u), "of which candidates:", sum(1 for r in u if jc(r)))


if __name__ == "__main__":
    main()
