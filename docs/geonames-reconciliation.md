# GeoNames ↔ Wikidata reconciliation

Last updated 2026-12-13. Companion to `scripts/reconcile_geonames.py`, which
writes `data/curated/geonames_reconciliation.tsv`.

Premise: **our Wikidata ids are far more reliable than our GeoNames ids.** Both
come from Kima. Wikidata is treated as the authority, GeoNames as the thing to be
checked and completed. Nothing is overwritten — every disagreement is reported
with both values for a human to settle.

Method is keyless and free (no API key, no cost): `wbgetentities`, 50 Q-ids per
call, property **`P1566`** for GeoNames and `P625` for coordinates.

## Headline: almost nothing is actually wrong, and one thing badly is

| verdict | places | records | meaning |
|---|--:|--:|---|
| `agree` | 66 | 4,263 | our id == Wikidata's |
| `disagree_same_place` | 60 | 3,348 | different id, **same spot** — see below |
| `corroborated_of_several` | 28 | 1,848 | Wikidata lists 2+ ids, ours is among them |
| `derived` | 25 | 589 | we had none; Wikidata supplied one |
| `ambiguous_wikidata` | 9 | 53 | 2+ ids, ours not among them or absent |
| `no_qid` | 7 | 40 | no valid Q-id to ask with |
| `absent_in_wikidata` | 2 | 14 | the Q-id carries no `P1566` |

So **179 of 197 places (10,048 records) are confirmed or completed**, and the
genuinely open set is 18 places / 107 records.

## 1. "Disagreement" is mostly a feature mismatch, not an error

62 places first came back as `disagree`. **All 62 had coordinates agreeing to
within 5 km** — not one was a different town. GeoNames carries *two* features per
city, and Kima cites the settlement where Wikidata cites the commune. Verified on
geonames.org:

| town | Kima's id | Wikidata's id |
|---|---|---|
| Venice | 3164603 `PPLA` populated place | 6542284 `ADM3` commune |
| Mantua | 3174051 `PPLA2` | 6541855 `ADM3` |
| Naples | 3172394 `PPLA` | 3172395 `ADM3` |
| Basel | 2661604 `PPLA` | 7285161 `ADM3` |

Note Naples: the ids are *consecutive*, so "the admin division has a 65xxxxx id"
is **not** a reliable tell. Coordinates do the work instead. The script therefore
splits the verdict into `disagree_same_place` (benign) and
`disagree_different_place` (a real conflict — currently **zero**, kept as a
tripwire).

For the load this is benign but not nothing: pick one source and be consistent,
because `authority_places.geonames_id` is UNIQUE and the city and the commune are
two different ids for what we mean by one place.

## 2. The one real error: Lübeck is in Australia

**Kima's `Geoname_ID` for Lübeck is `2159409` = Lubeck, _Australia_.** The Q-id
(`Q2843`) is the correct German city; only the GeoNames id emigrated.

No coordinate check catches this, because the drift is measured against Kima's
own — correct — coordinates. It is the Altona/Kansas failure of
[place-match-residue.md](place-match-residue.md) §8 recurring in a different
column, and it is the reason this table exists.

Detection: our id is not among the several Wikidata lists for the place
(`ours_unlisted_by_wikidata`). Restricted to that case the flag fires on exactly
**2 places out of 197** — Lübeck and Jena, the latter benign (a locality within
Jena). Without the restriction it fires on 64 and buries the signal.

## 3. Nine places where a human must pick

`ambiguous_wikidata` — Wikidata offers more than one GeoNames id and we have
nothing to corroborate against:

| place | records | Wikidata offers |
|---|--:|---|
| Wittenberg | 20 | 6548975; 7303020 |
| Altdorf | 18 | 2958024; 6558981 |
| Adrianople | 4 | 2650967; 7294862 |
| Jena | 4 | 2895042; 6549748 (ours: 2895044) |
| Giessen | 3 | 2920512; 6559130 |
| Kiel | 1 | 2891122; 6559052 |
| Lübeck | 1 | 2875601; 7602559; 3249071 (ours: **Australia**) |
| Worms | 1 | 3247467; 6554822 |

In each pair the lower id is the settlement — consistent with §1 — but the script
does **not** apply that as a rule, because Naples shows the id range is not a
reliable guide.

## 4. Nine more wrong places found, and fixed

Re-running the plausibility sweep after the corrections exposed **five classes the
earlier session's box missed**, plus four found via the admin-unit and no-QID
checks. All nine are now in `data/curated/place_corrections.tsv` (15 rows, 17
places, 1,011 records), each target verified against Kima for name *and* QID:

| BHB | matched to | records | correct |
|---|---|--:|---|
| Grodno | `Grodno (Poland : Powiat)` Q673875 — a Polish **village** in the Baltic | 55 | Hrodna, Belarus 882 `Q181376` |
| Koenigsberg | **Kongsberg, Norway** | 23 | Kaliningrad 405 `Q1829` |
| Oxford | **Oxford, Ohio** | 22 | Oxford, England 7996 `Q34217` |
| Ostrog | **Ostra, Marche, Italy** | 21 | Ostroh, Ukraine 633 `Q140671` |
| Guadalajara | **Guadalajara, Mexico** | 8 | Guadalajara, Spain 7490 `Q11953` |
| Thiengen | **Tianjin, China** | 6 | Waldshut-Tiengen 76200 `Q505433` |
| Chufut Kale | **Kala, Mali** (lat −4.7, Congo basin) | 4 | Chufut-Kale, Crimea 18962 `Q1017178` |
| `קושטא` | **Key West, Florida** | 2 | Istanbul 533 `Q406` |
| Cleves | **Hekla, Iceland** (a volcano) | 1 | Kleve 72554 `Q6842` |

Two things worth keeping:

- **Grodno defeats a plausibility box.** `Q673875` is a real Polish village named
  Grodno at 53.97/14.53, and Kima's coordinates agree with Wikidata *exactly*. The
  pair is internally consistent; only the country betrays it. A lat/lon box passes
  it, and so does a coordinate-drift check.
- **Three are `fold_heb` false positives** (`טינגן`→Tianjin, `קושטא`→Key West,
  `קליוה`→Hekla), which is precisely the risk
  [place-match-residue.md](place-match-residue.md) §3a warns about. They are an
  argument for variant lookup over the aggressive consonantal fold.

After these, **no row in `places_probe.tsv` falls outside the plausibility box** —
0 records, down from 418 flagged previously.

`profile_places.py` now keys corrections on the romanised form **or** the Hebrew
one; `קושטא` carries no romanised value and a rom-only key could not reach it.

## 5. One genuine donation candidate

`data/donations/coordinate_candidates.tsv`. **Kima 88897 `מזירוב / Mezhirov` is
wholly empty** — `WikiData_Id`, `Geoname_ID`, `lat` and `lon` are all `NULL`.
Wikidata `Q4288782` (Mezhyriv, Zhmerynka Raion, Vinnytsia Oblast) supplies
coordinates 49.07667/28.00611, consistent with an 18th-c. Podolian press.

Wikidata has no `P1566` for it, so **coordinates and a QID can be donated, but not
a GeoNames id**. 17 records. Nothing has been sent to Kima; hand-off is manual.

## 6. What this means for the load

- 25 places gain a GeoNames id they did not have (`derived`), cutting the
  no-GeoNames set from 34 places to 7.
- Write **`NULL`, never `''`**, for the rest: `geonames_id` is UNIQUE, and
  Postgres permits many NULLs but only one empty string.
- Decide city-vs-commune once, globally, before loading (§1).
- Do **not** load Kima's Lübeck GeoNames id (§2).

## Reproduce

```bash
python3 scripts/reconcile_geonames.py          # ~4 API calls, free, keyless
python3 scripts/reconcile_geonames.py --offline # audit local inputs, no network
```
