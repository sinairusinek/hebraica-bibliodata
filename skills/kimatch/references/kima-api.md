# Kima API — capabilities & limits

OpenAPI 3.0.1, v2.7.x. Docs: https://data.geo-kima.org/api/swagger/ui ·
Base: `https://data.geo-kima.org/api/` · Spec: `.../api/swagger.json`
Client: `Kimatch` repo → `kimatch/data/kima_api.py` (`KimaAPI`).

**Read-only.** Every endpoint is GET — there is no way to push contributions
through the API. Donations are handed to the Kima team manually. This is the
reason Stage 2 produces a file rather than calling an endpoint.

## Works (verified)
- `GET /Details/GeneralCounts` — Places 48,124 / Variants 150,018 / Attestations 235,867
- `GET /Details/Sources`, `GET /Details/Version`
- `GET /Places/ByVariant/{search}/{sourceId}` — cross-script lookup; `sourceId=0` = all;
  returns `[]` on miss. (`KimaAPI.places_by_variant`)
- `GET /Places/{id}`, `GET /Variants/{id}` — single fetch. (`get_place`, `get_variant`)
  Note: `Variants[]` is null on the single-place response.

## Broken (HTTP 500, server-side, as of v2.7.2.0)
- All paged list endpoints: `/Places/{pagenum}/...`, `/Variants/...`, `/Attestations/...`
  (tested with the correct `hebasc` sort and `none` filter sentinels).
- **Consequence:** no bulk dump via the API. The heavy fuzzy/phonetic matching needs
  a full corpus index, so it runs against the **local static dumps**, not the API.
  The API's role is narrow: confirm a chosen candidate still exists and read its
  *current* external IDs at donation time (`lookup --live`, and Stage 2 gap-fill).

## Field-casing gotcha
Live JSON uses PascalCase (`Id`, `WD`, `MAZAL_ID`, `Geoname_ID`, `LocationTypeId`)
which differs from the lowercase names in the Swagger schema. `KimaAPI` maps both.
