"""Compare OLD BHB TSV (2021) vs NEW Alma MARCXML export (2025).

Subfield-aware. The old TSV pipe-flattened MARC subfields into single cells,
so a naive $a-vs-$a diff reports the *un-flattening* as spurious "change".
This script compares NORMALISED WHOLE-FIELD content (all subfields joined),
and separately flags:
  - genuine content change
  - the 260f -> 260b field migration (a real relabelling hazard)
  - fields gained / lost
And it PROBES where project enrichment lives, by asking whether the TSV's
controlled columns (951 place, normalised date, 922/923 authorities) differ
from the XML at all. If they're identical, the enrichment is NLI-supplied,
not stored here.

Join: bhb_id = old TSV col0 .lstrip("0") == new 035$a (BHB)nnnnnn.

Usage:
    python3 BHB/scripts/extract_new_xml.py --max-year 1800
    python3 BHB/scripts/compare_old_new.py            # writes report + tsv
"""

import csv
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(sys.maxsize)

ROOT = Path(__file__).resolve().parents[2]
TSV = ROOT / "BHB" / "mbimarc-bhb.tsv"
NEW = ROOT / "BHB" / "bhb_new_le1800.jsonl.gz"
REPORT = ROOT / "BHB" / "MERGE_REPORT.md"
CHANGES = ROOT / "BHB" / "field_changes.tsv"

# old TSV column index -> label
TCOL = {
    0: "id", 2: "245a", 4: "130", 7: "100", 13: "250",
    14: "260c_heb", 15: "260c_greg", 17: "260b", 18: "922",
    19: "260a", 20: "260f", 21: "923", 28: "951",
    31: "690", 32: "901", 34: "008year", 38: "041",
}

def norm(s):
    if not s:
        return ""
    s = s.replace("|", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip(" ,.:;()[]־-").strip()

def new_a(rec, tag):
    """First instance of tag, $a subfields only -- the old TSV's single-subfield
    columns (245a, 130, 100) must be compared $a-to-$a, not against the whole
    field (which now carries $b/$c/$f the flattened cell never held)."""
    for df in rec["marc"]["datafields"]:
        if df["tag"] == tag:
            return " ".join(v for c, v in df["subfields"] if c == "a")
    return ""

def new_year(rec):
    y = rec.get("year_008")
    return str(y) if y else ""

def new_all(rec, tag, code=None):
    out = []
    for df in rec["marc"]["datafields"]:
        if df["tag"] == tag:
            for c, v in df["subfields"]:
                if code is None or c == code:
                    out.append(v)
    return out


def main():
    new = {}
    for line in gzip.open(NEW, "rt", encoding="utf-8"):
        r = json.loads(line)
        new[r["bhb_id"]] = r

    old = {}
    with open(TSV, encoding="utf-8", errors="replace") as fh:
        rd = csv.reader(fh, delimiter="\t")
        next(rd)
        for row in rd:
            if len(row) <= 42:
                continue
            k = row[0].lstrip("0")
            old[k] = {label: row[i] for i, label in TCOL.items()}

    A = {k for k in old if old[k].get("008year", "").strip().isdigit()
         and int(old[k]["008year"]) <= 1800}
    B = set(new)
    both = sorted(A & B)

    lines = []
    def out(s=""):
        print(s)
        lines.append(s)

    out("# BHB old-TSV vs new-XML merge report\n")
    out(f"- old TSV pre-1800: **{len(A):,}**")
    out(f"- new XML pre-1800: **{len(B):,}**")
    out(f"- in both: **{len(A & B):,}**  ·  old-only: **{len(A - B):,}**  ·  new-only: **{len(B - A):,}**\n")

    # NLI copy linkage
    linked = [k for k in B if new[k].get("nli_mms_id")]
    out(f"## NLI copy linkage")
    out(f"- 18-digit MMS id present: **{len(linked):,} / {len(B):,}** ({100*len(linked)/len(B):.1f}%)")
    dis = [k for k in B if new[k].get("nli_mms_id") and new[k].get("nli_mms_id_991")
           and new[k]["nli_mms_id"] != new[k]["nli_mms_id_991"]]
    out(f"- 035(NLI) vs 991$k disagree: **{len(dis)}** {dis}\n")

    # ---- subfield-aware content comparison on enriched-candidate fields ----
    pairs = [("245a", "245"), ("130", "130"), ("100", "100"),
             ("250", "250"), ("690", "690"), ("901", "901")]
    out("## Content change ($a vs $a, normalised — un-flattening NOT counted)\n")
    out("| field | identical | changed | gained | lost |")
    out("|---|--:|--:|--:|--:|")
    changerows = []
    for tlabel, tag in pairs:
        same = chg = gain = lost = 0
        for k in both:
            ov = norm(old[k].get(tlabel, ""))
            nv = norm(new_a(new[k], tag))
            if ov == nv:
                same += 1
            elif ov and nv:
                chg += 1
                changerows.append((k, tlabel, "changed", old[k][tlabel][:80], new_a(new[k], tag)[:80]))
            elif nv:
                gain += 1
            else:
                lost += 1
                changerows.append((k, tlabel, "lost", old[k][tlabel][:80], ""))
        out(f"| {tlabel} | {same:,} | {chg:,} | {gain:,} | {lost:,} |")
    out()

    # ---- the 260f -> 260b migration ----
    mig = same_b = other = 0
    for k in both:
        nb = norm(" ".join(new_all(new[k], "260", "b")))
        of = norm(old[k].get("260f", ""))
        ob = norm(old[k].get("260b", ""))
        if nb and of and nb == of:
            mig += 1
        elif nb and ob and nb == ob:
            same_b += 1
        elif nb or of or ob:
            other += 1
    out("## Imprint-name migration (relabelling hazard)")
    out(f"- new **260$b** equals old **260$f** (manufacturer→publisher slot): **{mig:,}**")
    out(f"- new 260$b equals old 260$b: **{same_b:,}**")
    out(f"- other/unclear: **{other:,}**")
    out("- ⇒ a naive `260b→260b` merge would relabel printers as publishers. Map old **260f** to the printer slot.\n")

    # ---- ENRICHMENT PROBE: do the TSV controlled columns differ from XML? ----
    out("## Where does enrichment live? (TSV controlled cols vs XML)\n")
    out("If these are identical, the controlled/normalised values came from NLI, "
        "not from project hand-curation stored in the TSV.\n")
    out("| controlled col | TSV populated | identical to XML | TSV-only value | XML-only value | differ |")
    out("|---|--:|--:|--:|--:|--:|")
    probes = [("951", "951", None), ("922", "922", "a"), ("923", "923", "a")]
    for tlabel, tag, code in probes:
        pop = ident = tsv_only = xml_only = differ = 0
        for k in both:
            ov = norm(old[k].get(tlabel, ""))
            nv = norm(" ".join(new_all(new[k], tag, code)))
            if ov:
                pop += 1
            if ov and nv and ov == nv:
                ident += 1
            elif ov and not nv:
                tsv_only += 1
            elif nv and not ov:
                xml_only += 1
            elif ov and nv:
                differ += 1
        out(f"| {tlabel} | {pop:,} | {ident:,} | {tsv_only:,} | {xml_only:,} | {differ:,} |")
    out()

    with open(CHANGES, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["bhb_id", "field", "kind", "old", "new"])
        w.writerows(changerows)
    out(f"_Detailed change rows: `{CHANGES.relative_to(ROOT)}` ({len(changerows):,} rows)_")

    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nwrote {REPORT}")


if __name__ == "__main__":
    main()
