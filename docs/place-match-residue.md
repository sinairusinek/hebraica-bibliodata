# Why exact matching misses, and what the real ceiling is

Last updated 2026-12-13. Companion to `scripts/profile_places.py`.

The probe reports **82.3%** of records matched on exact name. That number is a
property of the *string comparison*, not of Kima's coverage. Every one of the 45
unmatched pairs resolves to a place that is **already in Kima, with a QID**.

## 1. Thessaloniki: the largest single miss

**363 records** (357 `שלוניקי`/Thessaloniki + 5 `Tessaloniki` + 1 with no Hebrew
form). It was the biggest unmatched place in the probe, and it is a pure string
artifact — two independent failures at once:

| axis | BHB `951 $a` | Kima id 103 |
|---|---|---|
| romanised | `Thessaloniki` | `Thessalonikē (Greece)` |
| Hebrew | `שלוניקי` | `סלוניקי (יוון)` |

- The romanised forms differ by the **macron on ē** (ALA-LC for eta).
  **6,146 Kima places — 12.8% — carry diacritics** in `primary_rom_full` and are
  unreachable by byte equality.
- The Hebrew forms differ by **ש (shin) vs ס (samekh)**. Both are attested
  spellings of Salonica.

Kima 103 = `Q17151`, GeoNames `734077`. Nothing needed donating.

## 2. The fix, measured

Folding applied in `scripts/profile_places.py --fold` (see that script):

| strategy | places | records | coverage |
|---|--:|--:|--:|
| exact (byte equality) | 163/208 | 8,870 | **82.3%** |
| + strip diacritics, punctuation, case | 172/208 | 9,021 | 83.7% |
| + Hebrew consonantal fold | 197/208 | 10,155 | **94.3%** |

The Hebrew fold carries the gain (+10.6 points) because BHB and Kima differ
mainly in ***matres lectionis*** — the optional vowel letters א/ה/ו/י — and in
final-form letters (ך/ם/ן/ף/ץ). Neither is a different name.

## 3. The 11 remaining misses are all resolvable by hand

None is a gap in Kima. Three causes:

**(a) Kima holds a qualified or merged modern name**

| BHB | records | Kima | QID |
|---|--:|---|---|
| Sulzbach | 228 | זולצבך-רוזנברג / Sulzbach-Rosenberg (6096) | Q503633 |
| Offenbach | 122 | אופנבך אם מיין / Offenbach am Main (8408) | Q3042 |
| Wandsbeck | 29 | ונדזבק / Wandsbek (1691) | Q1833 |

**(b) Kima holds the modern official name; BHB the German/Yiddish exonym**

| BHB | records | Kima | QID |
|---|--:|---|---|
| Dyhernfurth | 198 | ברזג דולני / Brzeg Dolny (573) | Q995429 |
| Danzig | 2 | גדנסק / Gdańsk (920) | Q1792 |
| Poryck | 8 | פבליבקה / Pavlivka (1651) | Q4341611 |
| Linkoeping | 1 | לינקופינג / Linköping (6457) | Q25413 |

**These are NOT donation candidates.** Checking Kima's 150k-row *variant* table
(not just place primaries) shows Kima already holds the Hebrew-script forms,
including BHB's exact spellings — `דירנפורט`, `דנציג`, `פוריצק`, `שלוניקי` are all
there, contributed by NLI/NILA (`SourceId` 2 and 4). BHB and Kima draw on the same
cataloguing tradition.

**38 of the 45 misses (1,851 of 1,903 records) resolve against variants Kima
already holds** — so a plain variant lookup beats the folding above and is safer,
since it needs no aggressive consonantal collapse. Only 2 places looked absent from Kima,
and **checking NLI's MARC retired both**: Wekelsdorf is a dual imprint whose
`[פראג]` BHB truncated away (→ Kima 638, Q1085), and "Belozerka 1796" is an
imprint NLI flags as **falsified** (`מקום הדפוס והתאריך מזוייפים`), really
Russia-Poland c. 1830 and outside the pre-1800 scope.

**Not one place in this dataset is missing from Kima.** See
[data/donations/README.md](../data/donations/README.md).

**(c) Not a place at all** — `S. l.` / `חסר מקום דפוס` (3) and `Russia-Poland`
(26): 29 records, correctly unmatchable.

## 3a. Prefer variant lookup to folding

`fold_heb` is a candidate *generator*, not proof: it strips א/ה/ו/י and merges
ש/ס, which also merges genuinely different names. Matching against Kima's existing
variant strings resolves nearly the same records with no such risk. Treat `--fold`
as a diagnostic for how much the gazetteer already covers, and use variants for
production matching.

## 4. The ceiling

    (10,773 - 29) / 10,773 = 99.7%

Everything except "no place of printing" and one country-level value resolves to
an existing Kima place carrying a QID. **82.3% was a floor set by byte equality.**

## 5. 208 is 197

Collapsing the 208 pairs on a folded romanised form gives **197** distinct
places. The 11 duplicates are NLI normalisation inconsistencies, and three are
outright errors worth reporting upstream:

| normalised to | should be | records |
|---|---|--:|
| `קושטא` → Izmir | Istanbul | 3 |
| `מנטובה` → Italy | Mantua | 1 |
| `סביונטה` → Riva | Sabbioneta | 1 |

The rest are casing (`Frankfort on the main`), a stray comma (`גרמניה,`), a
variant (`Tessaloniki`, `Dyhernfurt`), or a blank Hebrew form.

Two of the 197 are **not towns**: `Italy` (48 records) and `Germany` (29).
Country-level imprints should be excluded from a place-of-printing analysis.

## 6. Consequence for the probe

`951 $a` holds **at most one place per record** (verified: 0 records have a
second), so taking `[0]` discards nothing. The 961 distinct `260 $a` spellings
are press spellings of the same 197 places, not additional places — confirmed by
checking every raw spelling that maps to more than one normalised value: all 33
are normalisation noise, not genuine ambiguity.

---

## 7. Falsified imprints: `951` propagates the lie

Checking the two "new place" candidates against NLI turned up a scope problem.
**14 pre-1800 records carry an imprint place or date that NLI flags as falsified**
(`data/derived/false_imprints.tsv`), and the normalised `951 $a` repeats the
fake rather than the true place:

| `951` says | NLI note says | records |
|---|---|--:|
| Belozerka 1796 | place *and* date false; Russia-Poland **c. 1830** | 1 |
| Offenbach 1729 | title page says Amsterdam; really **Offenbach** | 1 |
| Sulzbach 1791 | title page false; really **Dyhernfurth 1798** | 1 |
| Sulzbach 1797 | date probably false; really **early 19th c.** | 3 |
| Venice 1587/1626 | false title pages; really **Mantua 1676** | 2 |
| Zholkva 1782 | forged year; really **1802** | 1 |
| Russia-Poland c.1800 | title page says Zholkva, "probably not printed there" | 1 |
| Hanau 1629 | title page gives **Basel** (false) | 1 |
| Amsterdam 1714/1736/1699 | forged title pages or printer name | 3 |

Two consequences:

1. **At least ~5 of these are not pre-1800 at all** (Belozerka c. 1830, three
   Sulzbach c. 1800s, Zholkva 1802). The 10,774 count is a *catalogued* pre-1800
   figure, not a true one.
2. For a place-of-printing analysis the `951` value is **wrong, not merely
   imprecise**, in the cases where the real town is known and different
   (Offenbach↔Amsterdam, Sulzbach↔Dyhernfurth, Venice↔Mantua).

These are few enough to handle by hand, but they should be flagged in any
geography built from this dataset rather than silently plotted.

---

## 8. 418 records get a WRONG match from exact name alone

The 82.3% figure counts a match as a success whether or not it is the right
place. Adding only a geographic plausibility box (lat 27–62, lon −11–45) shows
**418 records (3.9%) whose sole exact match is implausible**:

| BHB `951` | exact match lands on | records | correct Kima place |
|---|---|--:|---|
| Frankfort on the Oder | …(Germany : **Bezirk**) 81164 | 229 | **10341** Q4024 |
| Altona | **Altoona (Kan.)** 85245 | 120 | **82677** Hamburg-Altona, Q1630 |
| Halle | …(Germany : **Bezirk**) 12450 | 27 | **7281** Halle an der Saale, Q2814 |
| Breslau | …(**Ecclesiastical principality**) 18843 | 17 | **951** Wrocław, Q1799 |
| Mezhirov | Mezhirov (Ukr.) — lat/lon absent | 17 | — |
| Hanover | **Hanover (N.H.)** 7852 | 2 | **979** Hannover, Q1715 |
| Brunswick | **Brunswick (Me.)** 10090 | 1 | **6796** Braunschweig, Q2773 |

Two failure modes, neither caught by string comparison:

1. **Homograph on another continent.** `אלטונה` matches Altoona, Kansas before
   Hamburg-Altona; `Hanover` matches New Hampshire; `Brunswick` matches Maine.
2. **Administrative unit instead of the town.** Kima holds both a *Bezirk* and a
   city for Frankfurt an der Oder, Halle and Breslau. The district rows often
   carry no coordinates at all, so they are useless for a map even when "matched".

**All 418 are recoverable** — every one has a correct Kima place under a different
romanisation (`Breslau`→`Wrocław`, `Hanover`→`Hannover`). Nothing here needs
donating.

### Fixed, not just flagged

`data/curated/place_corrections.tsv` maps each wrong target to the right one.
Both `profile_places.py` and `make_sample.py` load it and apply the override
*before* the name lookup, so **396 of the 418 records now resolve to the correct
town with a QID and real coordinates**:

| was | now | QID | records |
|---|---|---|--:|
| Frankfurt a.d. Oder *Bezirk* (no coords) | Frankfurt an der Oder 10341 | Q4024 | 229 |
| **Altoona, Kansas** | Hamburg-Altona 82677 | Q1630 | 120 |
| Halle *Bezirk* (no coords) | Halle an der Saale 7281 | Q2814 | 27 |
| Breslau principality (US coords) | Wrocław 951 | Q1799 | 17 |
| **Hanover, New Hampshire** | Hannover 979 | Q1715 | 2 |
| **Brunswick, Maine** | Braunschweig 6796 | Q2773 | 1 |

Verified afterwards: no row in `places_probe.tsv` points at Kansas, Maine or New
Hampshire, and the probe's QID count rises 187 → 189.

**The 22 not fixed** are all `Mezhirov` (17 records) and singletons. Kima *has*
the right Ukrainian place (88897 `מזירוב / Mezhirov`) but it carries **no QID and
no coordinates**, so there is nothing to point at. This is the one place in the
dataset where Kima's record is genuinely incomplete — a candidate for donating
coordinates, not a name.

**Implication for the 82.3%:** it measured *string agreement*, not correctness.
Rows that still cannot be resolved are marked `IMPLAUSIBLE_PLACE_MATCH` and emit
no coordinate, rather than a false one.

---

## 9. Addendum (2026-12-13, later session): the residue is now resolved

The 11 misses of §3 and the wrong matches of §8 are **fixed in the data**, not
only documented. `data/curated/place_corrections.tsv` now carries **22 rows**,
each verified against Kima for name *and* QID, and each keyed on BHB's actual
`951` values.

| | before | after |
|---|--:|--:|
| record coverage | 94.3% | **99.7%** (10,743/10,773) |
| rows outside the plausibility box | 418 records | **0** |
| probe rows with a valid QID | 187 | **198** (165 distinct) |

**Nine further wrong matches were found** that §8's plausibility box did not
catch, and they matter because three are new failure modes:

- **A plausible homograph in the wrong country.** `Grodno` matched `Q673875`, a
  real Polish *village* named Grodno at 53.97/14.53 — in the Baltic, 600 km from
  the Hebrew press. Kima's coordinates agree with Wikidata *exactly*, so the pair
  is internally consistent and **only the country betrays it**. A lat/lon box
  passes it; so does a coordinate-drift check. The press is Hrodna, Belarus
  (Kima 882, `Q181376`).
- **`fold_heb` false positives**, exactly as §3a warns: `טינגן`→Tianjin **China**,
  `קושטא`→Key West **Florida**, `קליוה`→Hekla **Iceland** (a volcano). Three of
  the nine. This is the concrete argument for preferring variant lookup to the
  consonantal fold in production.
- **Homographs among the no-QID rows**, which survived because there was no QID
  to check: `Koenigsberg`→Kongsberg **Norway**, `Oxford`→Oxford **Ohio**,
  `Ostrog`→Ostra **Italy**, `Guadalajara`→Guadalajara **Mexico**,
  `Chufut Kale`→Kala **Mali** (lat −4.7, the Congo basin).

Two process notes worth keeping:

1. **A Kima id must be verified before it is written into a correction.** A first
   draft of the Grodno row pointed at Kima 1241, which is **Chichi Island,
   Japan** — the same class of error the row was fixing. Every target is now
   checked programmatically for name and QID before the file is written.
2. **`raw_string` must be BHB's own text.** Two correction rows initially carried
   Hebrew forms written by hand (`צופוט קלה` where BHB has `קלה`, `אוסטרוג` where
   BHB has `אוסטרה`). The Kima targets were right, but the key is BHB's string,
   and it now feeds `place_mappings.raw_string`. All rows are audited against the
   raw `951` of every record.

### The one place where the romanised form is not a safe key

`place_mappings.raw_string` is UNIQUE, and keying it on the romanised form alone
**collides**: NLI normalises `קושטא` (Istanbul) to romanised `Izmir` in 3 records,
while `אזמיר` (İzmir, `Q35997`) carries the same romanisation for 65. One string,
two towns. `scripts/convert_to_cost.py` keys on the Hebrew + romanised **pair**,
which is what actually identifies a BHB place — `951` supplies both by design.
This is §5's normalisation error becoming a load-time failure.

## 10. Folding has its own error class: the plausibility box cannot see it

Found 2026-12-13 while regenerating the hackathon sample, *after* §9 declared the
residue resolved. Folding buys coverage (82.3% → 99.7%, §4) but introduces
collisions of its own, and the geographic check that caught the §8 errors is
**blind to them**.

`--fold` strips diacritics and Hebrew matres lectionis. That makes **פירט**
(Fürth) collide with **פורת** (Porat, a moshav in Israel), and the match was taken:

| BHB `951` | folded onto | records | correct target |
|---|---|--:|---|
| `פירט` Fuerth | Porat (Israel) `Q2776285` | **406** | Kima 167, Fürth `Q3075` |
| `קיטן` Koethen | Kutno (Poland) `Q202160` | 5 | Kima 490, Köthen `Q1796771` |
| `אדריאנופולי` Adrianople | Dronfield (England) `Q2499345` | 4 | Kima 736, Edirne `Q43387` |
| `קופיל` Kopyl | Cappel (Germany) `Q31928448` | 1 | Kima 22494, Kapyl `Q200950` |

Fürth is the **third-largest place in the corpus**. It was wrong in the committed
load files for two sessions.

**Why the §8 guard missed it.** The plausibility box is lat 27–62, lon −11–45.
**Israel is inside it** (32.3, 34.9), as are Poland, England and Lower Saxony. A
box drawn to catch Altona→Kansas and Guadalajara→Mexico cannot catch a fold
collision that lands in Europe or the Levant. Geographic plausibility only ever
excluded *continental* errors.

**What would have caught it**, and should be the check from here:

1. **A folded match deserves more scrutiny than an exact one**, because byte
   equality no longer vouches for it. 29 places matched only after folding; 4
   were wrong — a **14% error rate within that set**, against ~0 among exact
   matches. (The probe now shows 25 `fold_*` rows, because the 4 corrected ones
   read `corrected`; 29 is the pre-correction denominator.)
   Audit folded matches by hand, highest `n_records` first.
2. **Compare the match's country to the press's expected region.** Every error
   here crosses a national border; none crosses the box.
3. The probe's `ambiguous` column is **not** this signal — it is set on nearly
   every row, including plain `exact` matches, so it flags nothing.

Corrections are rows 23–26 of `data/curated/place_corrections.tsv`; the probe now
reports all four as `corrected`. Wekelsdorf also folds wrongly (→ Kalsdorf,
Austria) but is **not** corrected here: it is the withdrawn truncation case of
§7 / the donations README, and belongs to Prague.

### The sample generator was re-deriving place matching

The same check exposed a second bug. `make_sample.py` resolved places itself with
plain name equality instead of reading the probe, so the sample blanked
Thessaloniki, Frankfurt am Main and Dyhernfurth — places whose QIDs were present
in `data/cost/`. The sample therefore **understated coverage**: 167/200 rows with
a QID where the data supports 199/200. It now reads `places_probe.tsv` as the
authority. **Do not re-derive place matching in a second script** — regenerate the
probe (with `--fold`) and read it.
