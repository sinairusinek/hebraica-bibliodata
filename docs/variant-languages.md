# Language of Kima variant names

How to assign a language to the variant names of a Kima place: what data we have, what the
language codes in Kima's attestations mean, and how to detect Jewish languages that the
catalogue codes don't mark.

Status: **investigation**. No classifier has been built yet. Last updated 2026-11-18.

This file is the reference point for work in other repos (Kimatch, NLI-Update-Reports,
matching-core and others). Update it when findings change.

---

## 1. The problem

Each Kima place has variant names (150,018 variants for 48,124 places). A variant has no language
field. Its **attestations** (235,867) each carry a `language` code, but that code is the
language of the **source record** (the book or catalogue entry the name was taken from), not the
language of the name itself.

> Example: ווארשא (Warsaw) is attested in a record tagged `arc` (Aramaic). The book is in
> Aramaic; the spelling of the place name is a Hebrew/Yiddish form.

So an attestation's language is evidence about the name's language, not the answer.

---

## 2. Data and access

| Data | Where | Access |
|---|---|---|
| Places (48k): names in Hebrew, Latin and Arabic script, external IDs, coordinates | [20250126KimaPlacesCSVx.csv](../20250126KimaPlacesCSVx.csv) | local |
| Variants (150k): `Id, primary_heb_full, variant, PlaceId, SourceId` | [Kima-Variants-20250929.tsv](../Kima-Variants-20250929.tsv) | local; **no language column, no attestations** |
| Attestations (236k) | Kima API | keyless for single records and for the first 50 of any listing; **the full set needs an API key or a database export** |
| NLI catalogue (MARC) | NLI IIIF endpoint | keyless (§2.2) |
| BHB records | old Aleph catalogue (`uli.nli.org.il … local_base=MBI01`) | **dead (HTTP 404)** as of 2026-11 |

### 2.1 Kima API

Base: `https://data.geo-kima.org/api/` · Swagger: `…/api/swagger/ui`. Read-only; there are no
write endpoints. Client code: [kimatch/data/kima_api.py](../kimatch/data/kima_api.py). More notes:
[skills/kimatch/references/kima-api.md](../skills/kimatch/references/kima-api.md).

- `GET /Details/Sources` lists the 9 sources: 1 BHB (Bibliography of the Hebrew Book),
  2 NLI (catalogue), 3 OMILAB (historical newspapers), 4 NILA (NLI authority files), 5 Academy (Maagarim),
  6 SHEBANQ, 7 HaMapah, 8 Kima, 9 WikiData.
- `GET /Attestations/{id}` returns one attestation, keyless.
- Listings: `/Attestations/{page}/{size}/{sourceId}/{sort}/{filter}`, plus `/Attestations/Place/{placeId}/…`
  and `/Attestations/Variant/{variantId}/…`.
  - `sort` must be `att` (attested) or `dte` (date) followed by `asc` or `dsc`, e.g. `attasc`.
    Any other value gives "Sort column … is unknown". The earlier note that these endpoints
    were broken came from using `hebasc`.
  - `filter` is `none`, or `att|<text>` for a contains match on the attested form.
    **You cannot filter by language.**
  - **Without a key (or an Origin/Referer header), only page 1 with size ≤ 50 is served.** Larger
    pages, or page 2 and beyond, return "Unauthorized to get more then the first 50 objects".
    Jerusalem alone has 69,332 attestations.
- Attestation fields: `Id, attested, name_in_text, language, attestation_start,
  attestation_end, attestation_chronology, uncertain_chronology, approximate_chronology,
  original_id, attestation_url, SourceId, PlaceId, VariantId`.
- Live JSON uses PascalCase (`SourceId`, `PlaceId`), unlike the lowercase names in the Swagger schema.

Tomer has a full Kima API download, cached by his `kima_sync_names` script. Direct access
for this project (an API key or a database export) is being arranged with Gili.

### 2.2 NLI catalogue (keyless)

- **MARC by record id:** `https://iiif.nli.org.il/IIIFv21/marc/bib/<MMS id>` (authority records:
  `…/marc/authority/<id>`). There is also an OAI-PMH endpoint:
  `…/view/oai/972NNL_INST/request?verb=GetRecord&metadataPrefix=marc21`. Fetch-and-cache code
  exists in `NLI-Update-Reports/app/analyze_dups.py`.
- **Converting a Kima `original_id` to an NLI record id** (source 2, NLI): the Aleph system number
  is 9 digits, and the MMS id is `99` + Aleph + `0205171`.
  Example: `000908801` → `990009088010205171`.
- **BHB `original_id`s (source 1) are not NLI Aleph numbers.** The same number opens an
  unrelated NLI record. There is no working BHB lookup at the moment.
- **Searching:** Primo VE's public search works with a guest token:
  `https://nli.primo.exlibrisgroup.com/primaws/rest/pub/institution/972NNL_INST/guestJwt?isGuest=true&lang=en&viewId=972NNL_INST:NLI`,
  then `…/pnxs?q=any,contains,<term>&qInclude=facet_lang,exact,<code>&vid=972NNL_INST:NLI&tab=LibraryCatalog&scope=MyInstitution&inst=972NNL_INST`.
  It needs a real search word (`*` returns nothing). **Rare or invalid codes disappear from the
  language filter:** `sam` returns 0 even though Samaritan records exist. So the search cannot
  prove a code is absent.

---

## 3. Language code lists

| List | File | Notes |
|---|---|---|
| LoC MARC Code List for Languages (516 codes, incl. obsolete) | [data/reference/loc_marc_languages.tsv](../data/reference/loc_marc_languages.tsv) | from https://www.loc.gov/standards/codelists/languages.xml; the full fallback list |
| NLI language value list (~250 codes, names in Hebrew, English, Arabic) | [data/reference/nli_languages.tsv](../data/reference/nli_languages.tsv) | from Yael Gherman (NLI). A subset of LoC, useful for Hebrew/Arabic display names |

Quirks in the NLI list:
- פרסית (Persian) is mapped to both `ira` and `per`.
- `gre` appears twice.
- `tai` (Tai languages) is labelled תאילנדית (Thai).
- The source file had stray values in a sixth column (Latvian: `FALSE`; Russian: an extra Arabic spelling). These were dropped.

ISO 639-3 (SIL) was also checked. It doesn't help: where the problem codes exist there, they are
unrelated languages, e.g. `jbu` is Jukun Takum, a language of Nigeria.

---

## 4. What the language codes in Kima's attestations mean

Counts and examples come from Tomer's sheets: `for_sinai.xlsx` (Drive
`1g7cH2vhl_DCFB3lK-2tYsZG3dUHtOycV`) and `kima_language_codes.xlsx` (Drive
`1qt_5dVwrgw8YSU3ssE660QNFdUN3_RHH`, sheet "Examples").

### 4.1 Codes in neither list (or suspicious ones)

**From NLI (source 2), checked against the current MARC records:**

| Code | Attestations | Current NLI record | Verdict |
|---|---|---|---|
| `sam` | 2 | 041 `$a heb $a sam`: a Samaritan prayer book (Holon 1958) and *Tibat Marqe* | **Genuine.** Samaritan Aramaic is a valid LoC code, absent from the NLI list. Keep it. |
| `mic` | 1 | 041 `$a heb $a mic`: a Children's Day booklet from Kefar Masaryk | **A cataloguing error in the NLI record**, which Kima copied faithfully |
| `grb` | 8 | Now only `heb` (one record also `yid`); `grb` no longer appears. All are prayer books translated into German in Hebrew letters (Vienna 1810, Fürth 1848, Prague 1860) | Probably an **old local code for German in Hebrew script**, later removed from the records |
| `null` | 67 | `heb` | The value was lost when imported into Kima. Hebrew is the right value. |

**From BHB (source 1).** BHB uses its own codes for Jewish languages and for other languages
written in Hebrew letters. These were confirmed on 2026-11-18 from the BHB MARC dump for books printed up to 1800:
`~/Documents/GitHub/Margins/BHB/bhb_new_le1800.jsonl.gz`. It has 10,774 records with fields `bhb_id` and `nli_mms_id`
(82% have an NLI id). **Kima's BHB `original_id` = `bhb_id`.** The dump came from the triaspora session.

| Code | Kima attestations | Meaning | Evidence (BHB record) |
|---|---|---|---|
| `ghb` | 139 | **German in Hebrew letters** | 546 "German; Hebrew alphabet" (184866, Berlin 1788; this record now has `ger` in 041) |
| `geb` | 4 | **German in Hebrew letters** (variant of `ghb`) | 151190, Vienna 1791: Friedländer's German translation of *Avot* "באותיות … [צו"ר]" (in *tsene-rene* letters) |
| `jit` | 6 | **Judeo-Italian** | 48 BHB records; 546 "שיר באיטלקית-יהודית" (a poem in Judeo-Italian; 119004, Venice 1740) |
| `jgk` | – | **Judeo-Greek** | 182197, Constantinople 1547 Pentateuch: Greek translation "באותיות מרובעות" (in square Hebrew letters) |
| `kar` | 4 | **Karaim**, which clashes with LoC `kar` = Karen | 149274, Chufut-Kale 1734: "עברית וקראימית" (Hebrew and Karaim) |
| `hta` | 1 | **Karaite Tatar in Hebrew letters** | 311571, Chufut-Kale 1747: "תרגום לטאטארית-קראית … באותיות עבריות" (a translation into Karaite Tatar, in Hebrew letters) |
| `hpv` | 1 | **Judeo-Provençal** (bilingual Hebrew–Provençal piyyutim) | 312720, Avignon 1765: "פיוטים … בפרובנסלית-יהודית (דו-לשוניים)" (piyyutim in Judeo-Provençal, bilingual); 041 also has `pro` |
| `fra` | 1 | French (ISO 639-2/T form of `fre`) | 202723, Livorno 1778 |
| `jbu` | 27 | **Judeo-Bukharic** (Judeo-Tajik) | 334034 Samarkand 1929, 302163 Vilna 1895, 139239 Jerusalem 1890: "תג'יכית-יהודית (בוכארית) באותיות עבריות" (Judeo-Tajik, i.e. Bukharic, in Hebrew letters) |
| `jtu` | – | **Judeo-Turkish** (Turkish in Hebrew letters) | 318271, Constantinople c.1920: "בתורכית, באותיות רש"י" (in Turkish, in Rashi letters); 201933 "מקצתו בתורכית-יהודית" (partly in Judeo-Turkish) |
| `hgr` | – | **Georgian in Hebrew letters** (Judeo-Georgian), *not* Greek | 314321, Jerusalem 1892: "עברית וגרוזינית באותיות עבריות" (Hebrew and Georgian in Hebrew letters) |
| `rbb` | – | typo for `jrb` (Judeo-Arabic) | 329373, Tunis c.1900: 041 `jrb`, note "בערבית, באותיות עבריות" (in Arabic, in Hebrew letters) |

Correction to `hpv`: Kima's one example (159110, Jerusalem 1956) is **Old French** piyyutim "באותיות
עבריות" (in Hebrew letters). So `hpv` = **French or Provençal in Hebrew letters**, not Provençal only.
All 4 `geb` examples carry the note "באותיות צו"ר" (in *tsene-rene* letters), which may be what separates `geb` from `ghb`.

**Full BHB export** (all dates, about 110k records):
`~/Documents/GitHub/Margins/BHB/BIBLIOGRAPHIC_14219630490008422_14219630470008422_1.xml` (353 MB MARCXML).
The bhb_id is in 035 as `(BHB)nnnnnn`, the NLI MMS id in 035 as `(NLI)99…` and in 991. Older table: `Margins/BHB/mbimarc-bhb.tsv`.
Language counts in 008 (per the triaspora session): heb 96,867 · yid 4,245 · lad 2,803 · jrb 1,193 · unfilled 1,103 ·
ghb 62 · jbu 31 · jpr 13 · jit 13 · hta 10 · tat 4 · kar 4 · mar 4 · mal 4 · jtu/jgk/hpv/hgr/rbb 1 each.
Probably miscodings or obsolete codes in 041: thb, esp, cro, ser, slo, gem, let, eth, jgr.

**Pattern:** every BHB local code means "language X written in Hebrew letters". Every Kima example has
now been checked against its BHB record.

**Recommendation:** keep these as distinct values with proper names. Don't collapse them to the
co-territorial LoC code (`ghb` → `ger`), because that loses exactly the distinctions this project cares about.

### 4.2 How Kima derived the codes (observed)

- **Kima seems to create one attestation per language in the record.** That's why Or Yehuda's
  multilingual 2005 municipal publications appear under ger, fre, ita, spa, dut, por and tur.
- **Kima's codes are not always in the current NLI record.** The Amsterdam 1793 book tagged `por`, and
  the three `grb` books, now have only `heb` in 041. So Kima's values came from an older or different export of these records.

---

## 5. Jewish languages without their own code

NLI's MARC records give **no language code** to Judeo-Italian, Judeo-Greek, Western
Yiddish/Judeo-German, Judeo-Provençal and others. Such a book is coded as the co-territorial language
(`ita`, `gre`, `ger`) or as `heb`. Only some Jewish languages have codes of their own: `yid`, `lad`, `jrb`, `jpr`.

### 5.1 What the records show

8 records checked (§4.1 plus Tomer's examples). Every one has 008 language = `heb`. The actual
language shows up in the free-text fields:

| Record | 041 | What reveals it |
|---|---|---|
| Offenbach Haggadah, 1800 (001353999) | heb, ger | 500 "נדפס עברית ואשכנזית באותיות צו"ר" (printed in Hebrew and Ashkenazic in the Yiddish *tsene-rene* typeface). The subtitle (245 $b) is itself German in Hebrew letters: "אינס דייטשי איבר זעצט אונד מיט נוטצליכה אנמערקונגן" |
| Vienna 1810 (001851649) | heb | 546 "עברית וגרמנית באותיות עבריות" (Hebrew and German in Hebrew letters) |
| Fürth 1848 (002760570) | heb | 500 "התרגום באותיות צו"ר" (the translation is in *tsene-rene* type); 245 "מתורגם אשכנזית" (translated into Ashkenazic) |
| Prague 1860 (001361364) | heb, yid | 546 "התרגום לגרמנית באותיות עבריות" (the German translation is in Hebrew letters) |
| Gorizia 1852 (001845426) | heb | 546 "Text in Hebrew and Italian"; 500 "עמוד מול עמוד" (facing pages); 246 an Italian title in Latin letters, so **ordinary Italian, not Judeo-Italian** |
| Genoa 1895 (002243498), Amsterdam 1793 (001326530), Altdorf 1697 (001838615) | heb + ita / – / lat | "עברית ו… עמוד מול עמוד" (Hebrew and … on facing pages): the second language is in its own script |

(The numbers are Aleph system numbers; to fetch the record, convert them as in §2.2.)

### 5.2 Detection signals, strongest first

1. **Script notes in 500/546:** patterns such as `באותיות עבריות`, `באותיות צו"ר`, `בכתב עברי`,
   `in Hebrew characters/script`, `Judeo-…`, `טייטש`. A co-territorial language plus "in Hebrew letters"
   means Judeo-X. "צו"ר" (the *tsene-rene* typeface) specifically marks Western Yiddish / *Ivri-Taytsh*.
   This is reliable but depends on the cataloguer having written the note.
   More S1 phrases and pitfalls, from the triaspora session (`~/triaspora/survey/vocab_scan.py`, `TERMS`):
   - **More markers:** BHB 546 "German; Hebrew alphabet"; "[לאדינו]" in square brackets inside 245;
     Rashi-letter notes "באותיות רש"י" (used for Ladino and Judeo-Turkish); Yiddish verbs alongside טייטש
     (גבראכט, גשטעלט, גימאכט, גיליגט); "מיט טייטש" (with teytsh); "פון לשון הקודש אויף טייטש" (from the Holy Tongue into teytsh).
   - **Normalise first:** strip niqqud and unfold ײ/װ/ױ into their letters.
   - **"Copied", not "translated":** bare נעתק/העתקה mostly means copied. Count it only when followed by מלשון or ללשון (from/into the language of).
   - **תרגום:** it also catches the Aramaic Targum, and "תרגום לאטיני" (Latin translation) in Christian-Hebraist editions.
   - **ל"א:** it also matches Hebrew years such as של"א. Match only בל"א with word boundaries.
   - **Fields to skip:** 581, 510 and 591 notes. Genizah 581 notes about a translation refer to the modern edition.
2. **Counter-signal:** "עמוד מול עמוד" (facing pages), "Text in Hebrew and X", or a 246 title in
   that language in Latin letters, means the second language is in its own script. **Not a Judeo-language.**
3. **Identifying the language of Hebrew-script text** in 245/246/260. German, Italian, Spanish or
   Greek function words in Hebrew letters (e.g. אונד, מיט, איבר, דער / דילה, פער, קון / דיל, לוס, קי)
   mean a Jewish language. A small word list or a character n-gram model trained on known samples
   would catch cases where nobody wrote a note.
4. **Place, date and 041 as a prior** (only flags candidates, never decides): ger + German lands + before ~1850
   → Western Yiddish or Judeo-German; ita + Italy → Judeo-Italian; gre + Corfu or Ioannina →
   Judeo-Greek; Provence or the Comtat Venaissin → Judeo-Provençal.

### 5.3 What the signals can't do

- **Tell Western Yiddish from German in Hebrew letters.** The notes don't distinguish them. It's a
  philological judgment; date (before or after the Haskalah) and spelling help.
- **Tell us the language of the name.** These signals identify the language of the book. The spelling
  of the variant itself is separate evidence, e.g. "אופיבאך" (Offenbach) uses א as a vowel, a Yiddish-style spelling.

### 5.4 Prototype results (2026-11-18)

Script: [scripts/detect_judeo_languages.py](../scripts/detect_judeo_languages.py). Input: the **130
NLI-sourced records** in Tomer's "Examples" sheet ([data/reference/judeo_lang_examples_nli.txt](../data/reference/judeo_lang_examples_nli.txt),
63 codes; BHB records can't be fetched). Output: [data/reference/judeo_lang_examples_nli_results.tsv](../data/reference/judeo_lang_examples_nli_results.tsv).

The script adds a fourth signal to the three in §5.2: **S4, NLI's proxy codes.** If 041 has
`tat` or `tgk` and the title is in Hebrew script, it flags Judeo-Tat or Judeo-Bukharic.

| Verdict | Records | What it means |
|---|---|---|
| S1: script note | 10 | 9 are Jewish languages in Hebrew script; 1 merely confirms a language already coded (`jrb`) |
| S4: proxy code | 2 | Judeo-Tat (`tat` + Hebrew-script title) |
| S3: words only | 4 | all on books already coded `yid`/`lad`, so they add nothing new |
| S2: co-language in its own script | 55 | not a Judeo-language |
| none | 59 | mostly modern Hebrew books whose second language code has no note explaining it |

**Detected Jewish languages / Hebrew-script cases (11 records):**
- **German in Hebrew letters / Western Yiddish (4):** all 3 `grb` records, plus the Offenbach Haggadah (`ger`).
  The "צו"ר" type note marks *Ivri-Taytsh* (Western Yiddish) explicitly in 2 of them.
- **Judeo-Tat (3) and Judeo-Bukharic (2).**
- **Samaritan (1), and Syriac in Hebrew letters (1):** the Peshitta "in Hebrew characters" (`syc`).

**New code findings from this run:**
- **`tat` and `tgk` are used for Judeo-Tat (Juhuri) and Judeo-Bukharic in Hebrew letters, not Tatar or Tajik.**
  Examples: a siddur "עם תרגום לשפה התתית" (with a translation into Tat); "כובז'תרי מוהאר … זינדאגוני", Juhuri text in
  Hebrew letters; "מלון עברי-בוכארי" (a Hebrew–Bukharic dictionary); and a note "בלשון יהודי בוכרה" (in the language of the Jews of Bukhara).
- **`rom` (Romani) is a miscoding of `rum` (Romanian):** "מלון קטן עברי-רומני" (a small Hebrew–Romanian dictionary), 1938.
- **`srp` on a Yiddish book** (002134478 *ספר דברי חיים*, note "ביידיש", in Yiddish): the code is suspect.
- **"באותיות קריליות" (in Cyrillic letters):** a Bukharic transliteration in Cyrillic (`jpr` record).
  A script note can point the other way, so S1 has to check which script is named.

**Known weaknesses:**
- **Labels:** the language label for S1 is taken from any language name in the note, so it can be
  wrong. The Peshitta record came out as "Judeo-eng". The name next to "באותיות" should be used instead.
- **Word lists:** the S3 lists can't separate Italian from Ladino words in Hebrew letters (איל, דיל, די),
  so they are merged as "romance". Place and date have to decide between them.
- **Coverage:** a note-less record with a Hebrew-script title and a co-territorial code isn't
  caught, unless the title has enough function words for S3.

---

## 6. Proposed classification pipeline (draft)

1. **Script** of each variant (Hebrew, Latin, Arabic, Cyrillic, Greek), for all 150k variants, locally.
2. **Distribution of source languages** across the variant's attestations, after cleaning the codes (§4).
3. **Judeo-language detection** on the source records (§5.2), where the record is reachable.
4. **Combine:** where script and source language agree, assign the language; where they conflict, mark `und` or send for review.
   Hebrew-script spelling markers (וו, יי, ע as a vowel) help separate Hebrew from Yiddish.

Output values: LoC codes where they fit, plus named local values for languages LoC doesn't cover
(e.g. Judeo-Bukharic, Karaim, German in Hebrew letters). The scheme for those local values is still to be decided.

---

## 7. Proposed code scheme (for discussion)

Record **language and script as separate parts**, using BCP 47 tags: an ISO 639 language code, plus a script
subtag where the script isn't the usual one. ISO 639-3 covers almost every language found so far:

| Found as | Proposed tag | ISO 639-3 name |
|---|---|---|
| BHB `jit` | `itk` | Judeo-Italian |
| BHB `jbu`, NLI `tgk` | `bhh` | Bukharic |
| NLI `tat` (proxy) | `jdt` | Judeo-Tat |
| BHB `kar` | `kdr` | Karaim |
| BHB `jgk` | `yej` | Yevanic (Judeo-Greek) |
| BHB `hgr` | `jge` | Judeo-Georgian |
| BHB `hpv` (Provençal) | `sdt` | Shuadit (Judeo-Provençal) |
| BHB `hpv` (French) | `zrp` | Zarphatic (Judeo-French) |
| BHB `ghb`/`geb`, NLI `grb` | `de-Hebr` or `yih` | German in Hebrew letters, or Western Yiddish: a philological decision |
| BHB `jtu` | `tr-Hebr` | (no ISO code for Judeo-Turkish) |
| BHB `hta` | `kdr` or `crh-Hebr` | Karaite Tatar: Karaim or Crimean Tatar? |

Codes already in MARC (`yid`, `lad`, `jrb`, `jpr`) stay as they are.

---

## 8. Open questions

**For Gili / the Kima team**
1. **Access:** an API key, or a database export of the attestations table (§2.1)?
2. **How were attestation languages assigned on import?** From 008, or one attestation per 041 `$a` (§4.2)?
   And from which export date? Current NLI records sometimes lack Kima's code (`por`, `grb`).
3. **Can the source (BHB or NLI record id) be recovered** for the ~21k variants without attestations (Tomer's `for_sinai.xlsx`)?
4. **Where would a variant language live in Kima?** A new field on the variant? Does Kima accept BCP 47 tags
   (§7), or does it need MARC-only codes?

**For NLI (Yael Gherman), optional**
5. Was `grb` an NLI local code (German in Hebrew script), and when was it removed? Were there other local codes like it?
6. Is BHB's local code list documented anywhere? It's no longer needed for decoding, but would let us cite it.

**Decisions for the project (no one else to ask)**
7. **German in Hebrew letters vs. Western Yiddish:** for `ghb`/`geb`, tag `de-Hebr` throughout, or split by date and spelling into `yih`?
8. **Karaite Tatar (`hta`):** Karaim (`kdr`) or Crimean Tatar in Hebrew letters?
9. **Unit of classification:** the language of the *name form*, or of the *source*? Proposal: the name's
   language, with the source language as evidence. A variant can carry more than one language when the
   same spelling is used in several (e.g. ירושלים in Hebrew, Yiddish, Ladino).
10. **Multilingual records** (§4.2, e.g. Or Yehuda): which of the record's languages does the attested form belong to?
    Proposal: decide by the script of the attested form.

---

## 9. Next steps

- [ ] Get direct Kima access: an API key or a database export of attestations (via Gili).
- [x] Work out what the BHB local codes mean: done from the BHB export (§4.1). Asking NLI for BHB's official code list is now optional.
- [ ] Use the BHB export (§4.1) to look up the language and notes for every BHB-sourced Kima attestation, so we don't need BHB's website.
- [x] Prototype signals 1–3 of §5.2 on Tomer's "Examples" sheet (§5.4).
- [ ] Fix the S1 labels (use the language name next to "באותיות") and run on all NLI-sourced attestations once we have access.
- [ ] Decide the code scheme for languages LoC doesn't cover.
