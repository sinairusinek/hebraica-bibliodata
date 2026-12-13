# Kima donation candidates — NOT yet donated

Generated 2026-12-13 from the BHB pre-1800 slice. **Nothing here has been sent to
Kima.** The Kima API is read-only and hand-off is manual, per `skills/kimatch/SKILL.md`.

## The headline result: there is almost nothing to donate

The original hypothesis — that BHB's German/Yiddish exonyms (Dyhernfurth, Danzig,
Poryck…) were missing from Kima and were this project's contribution — **is false.**

Checking the 150k-row variant table (not just place primaries) shows Kima already
holds the Hebrew-script forms, *including BHB's exact spellings*:

| BHB `951` | already in Kima as | Kima variants held |
|---|---|--:|
| `שלוניקי` Thessaloniki | variant of place 103 | 35 |
| `דירנפורט` Dyhernfurth | variant of place 573 | 14 |
| `אופנבך` Offenbach | variant of place 8408 | 19 |
| `ונדסבק` Wandsbeck | variant of place 1691 | 8 |
| `דנציג` Danzig | variant of place 920 | 5 |
| `פוריצק` Poryck | variant of place 1651 | 4 |
| `לינקופינג` Linkoeping | variant of place 6457 | 2 |

Kima's variant `SourceId` 2 = NLI and 4 = NILA (NLI authority files), so Kima has
already ingested the NLI-side spellings. BHB comes from the same cataloguing
tradition, which is why its forms are present.

**38 of the probe's 45 "misses" (1,851 of 1,903 records) resolve against variants
Kima already holds.** A plain variant lookup is therefore both safer and more
effective than the fuzzy folding in `profile_places.py --fold`, and it donates
nothing — because nothing is missing.

## Files

### `new_place_candidates.tsv` — 2 rows
The only places not in Kima in any form. Both are single-record imprints with a
named press, so they are real printing towns, not catalogue noise.
**Neither is confirmed**: `confidence` is `UNVERIFIED` / `PLAUSIBLE` and both need
a historical source before donating. Do not submit a coordinate on the strength of
a name resemblance.

### `variant_candidates.tsv` — 117 rows, 97 clean / 20 flagged
BHB `260 $a` transcribed spellings absent from Kima for a place Kima already has.
This is the genuine (if modest) contribution: press spellings, not normalised forms.

### `ambiguous_targets.tsv` — 21 rows
`951` values with more than one plausible Kima target. Mostly **city vs. its Ghetto**
(Venice 949 vs 22821, Prague 638 vs 22883) — which matters, because a printing press
sits in the city, not the ghetto polygon. One real homograph: Cremona vs Carmona.

## How the candidate set was filtered

Four filters, each added because the previous output contained a donation that
would have corrupted Kima:

1. **Exact primary match only.** The fuzzy variant fallback mapped `אוסטרהא`
   (Ostroh, Ukraine) to Ostra, Italy.
2. **No administrative units.** `פרנקפורט דאדרה` resolved to the Frankfurt an der
   Oder *district*, and `הוראדנא` to a *voivodeship*, not the cities.
3. **Geographic plausibility** (lat 27–62, lon −11–45). Caught `אלטונא` →
   **Altona, Kansas** (102 records!) and `ואדי אלחיגארה` → **Guadalajara, Mexico**.
4. **Junk and multi-place strings** — 112 dropped: `?` markers, bracketed
   abbreviations, and strings naming two places.

## Known-bad rows that survived all four filters

Human review must still catch these. They are the reason this is a review queue
and not an auto-donation:

- **`קלעא` → Kella, Germany (Q631315)** — WRONG. A North African imprint (Calé/Qal'a).
- **`לייריאה` → Liria, Spain (Q23067)** — WRONG. Should be **Leiria, Portugal**,
  an incunable press.
- **`קק"ק`** — an abbreviation (*kehilla kedosha*), not a toponym.
- **`קושטא או שלוניקי`** — "Constantinople *or* Salonica": cataloguer uncertainty.
- **`בערלין ופרנקפורט דאודרה`** — two places in one string.

A clean `review` flag means "no automated red flag", **not** "verified".
