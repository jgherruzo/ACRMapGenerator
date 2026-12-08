# PNOA LiDAR source and required tiles — Córdoba pilot (Espiel SS4)

**Owner:** lidar-data-specialist (T-03, Phase 1 Part A).  
**Status:** draft for human confirmation. Facts are either verified from official CNIG/IGN sources (cited) or explicitly marked `UNCONFIRMED`. No tile ID, density, classification, acquisition date, licence or download availability has been invented. **No EPSG:25830 easting/northing cell numbers are published here** — they were not obtained from a real EPSG:4326→EPSG:25830 transform and must not be used for download.

---

## 1. Source product identified

| Item | Value | Source / verification |
|------|-------|----------------------|
| Product | PNOA LiDAR — 3ª Cobertura (2022-2025) | CNIG download catalogue |
| Official catalogue page | https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura | CNIG (fetched) |
| PNOA programme page | https://pnoa.ign.es/pnoa-lidar/tercera-cobertura | IGN/PNOA (fetched) |
| PNOA technical specifications | http://pnoa.ign.es/web/portal/pnoa-lidar/especificaciones-tecnicas (linked from PNOA page) | IGN/PNOA |
| IGN/CNIG technical spec (2022-07-14) PDF | https://pnoa.ign.es/resources/archivos/EspTec/2022__Especificaciones_VL.pdf | IGN/CNIG (via search excerpt) |
| CNIG novedades (serie LIDA3) | https://centrodedescargas.cnig.es/CentroDescargas/novedades?codSerie=LIDA3 | CNIG (via search excerpt) |

**Coverage decision:** PNOA third coverage (1 × 1 km LAZ tiles, ≥ 5 pts/m²) for Andalucía, classification level NPC02 (basic edition). No fallback product is proposed; per SPEC 3.1 no silent substitution to a coarser dataset is allowed.

---

## 2. Product facts verified from official sources

- **Format / distribution:** files distributed as 1 × 1 km tiles, LAZ (LAS compression). Density ≥ 5 points/m². Files coloured with 4 bands (RGBI). Classification levels NPC01 (initial, automatic), NPC02 (basic edition: ground, vegetation, buildings, bridges, overlaps), NPC03 (advanced).
  - Source: CNIG catalogue page `lidar-tercera-cobertura` ("Datos distribuidos en ficheros de 1 × 1 km…", "Formato: Fichero LAZ", NPC01/NPC02/NPC03 definitions).
- **Horizontal CRS:** ETRS89 on the peninsula; UTM projection in the corresponding zone. For Córdoba province the working/target horizontal CRS is EPSG:25830 (ETRS89 / UTM 30N), per SPEC 4.1 and ledger D-0026. The CNIG catalogue offers a UTM ETRS89 search by huso (28/29/30/31) and x/y; Córdoba is huso 30.
  - Source: CNIG catalogue page ("Sistema de Referencia Geodésico: ETRS89… Proyección UTM en el huso correspondiente"); SPEC 4.1.
- **REDIAM Andalucía confirmation:** Andalusia LiDAR reference system is ETRS89, UTM huso 30 extended over the region, with orthometric Z.
  - Source: REDIAM Andalusia portal, Cobertura LiDAR (juntadeandalucia.es).
- **Tile geometry:** 1 × 1 km tiles whose upper-left corner is at an integer kilometre.
  - Source: IGN/CNIG technical spec 2022 (Apartado 1.SISTEMA GEODÉSICO DE REFERENCIA, item "Distribución de hojas": "archivos de 1x1 km, en los que la esquina superior izquierda sea un número entero redondeado a kilómetros").
- **File-name PATTERN (pattern only, not instances):** CNIG catalogue listing shows names of the form `PNOA-<acqYear>-<CCAA>-<EastingKM>-<NorthingKM>-H<huso>-<NPC>.LAZ`, e.g. `PNOA-2021-CAT-259-4513-H31-NPC02.LAZ` (a Cataluña tile from the default unfiltered view). This confirms easting/northing appear as integer kilometres in the file name; whether the pair is the lower-left or upper-left corner, and the field order, is `UNCONFIRMED`. Do **not** build Córdoba file names from this pattern.
  - Source: CNIG catalogue page listing (file names shown).
- **Andalucía publication status:** flight abr-24 to sep-24 (2024); NPC01 Publicada; NPC02 Publicada.
  - Source: PNOA "Tercera cobertura — ESTADO ACTUAL (SEPTIEMBRE 2026)" table, row Andalucía (fetched).
- **Andalucía NPC02 publication:** CNIG novedades 01-09-2026: "Nueva publicación de la 3ª cobertura … Comunidad autónoma de Andalucía. Los datos publicados son el segundo nivel de clasificación NPC02."
  - Source: CNIG novedades?codSerie=LIDA3 (via search excerpt).
- **Licence:** Orden FOM/2807/2015 conditions, licence compatible with CC-BY 4.0; obliges recognition of origin and ownership.
  - Source: CNIG catalogue page "Licencia y reconocimiento" (links BOE-A-2015-14129 and Condiciones_licenciaUso_IGN.pdf).
- **Attribution formula (CNIG):** "LiDAR-PNOA-cob3 - 2022-2025 © Organismo Autónomo Centro Nacional de Información Geográfica (CNIG), Calle General Ibáñez de Ibero, 3, 28003 Madrid, NIF ES Q2817024I, NIPO 798-20-071-1, DOI 10.7419/162.09.2020."
  - Source: CNIG catalogue page "Licencia y reconocimiento".

---

## 3. Product facts NOT verified (mark UNCONFIRMED)

| Field | Status | What is needed |
|-------|--------|---------------|
| Vertical reference / vertical datum | `UNCONFIRMED` | CNIG catalogue page states "Alturas ortométricas" (orthometric heights); IGN/CNIG technical spec 2022 states "Altitudes elipsoidales referidas a ETRS89 (elipsoide GRS80)" (ellipsoidal). REDIAM Andalucía states orthometric Z. These official statements conflict. **Do not resolve here.** Vertical datum is release-blocking and belongs to geodesy-specialist (SPEC 4.2). |
| Acquisition date per tile / year in file name | `UNCONFIRMED` | Andalucía flight window abr-24–sep-24 is known from the PNOA status table, but the exact year encoded in each tile file name and the per-tile acquisition date must be read from the CNIG `detalleArchivo` / file metadata after selection. |
| Exact tile IDs / file names for the route | `UNCONFIRMED` | Catalogue is interactive-only (§5); exact file names must be read off the CNIG catalogue result list for Provincia = CÓRDOBA (or Municipio = Espiel, or UTM coordinate search around the buffered extent, huso 30). |
| Exact easting/northing km of each required tile | `UNCONFIRMED` | No EPSG:4326→EPSG:25830 transform was run (environment blocks `python3`/pyproj). No numeric UTM cells are published here; they must be obtained from the CNIG interactive viewer at download time. |
| Tile availability / file size / checksum | `UNCONFIRMED` | Read from CNIG result list per tile at download time. |
| Lower-left vs upper-left corner encoding in file name | `UNCONFIRMED` | Spec says upper-left corner at integer km; whether the two name numbers are (easting, northing) of that corner is unconfirmed. |

---

## 4. Route geometry (exact, from input file)

- Route file: `pilot/espiel_ss4.route.geojson` (FeatureCollection, one LineString feature, role `route`).
- Coordinates: EPSG:4326 lon/lat, field `geometry.coordinates` [lon, lat].
- Route bounding box (EPSG:4326), computed directly from the coordinate list:
  - lon: **-5.02502 to -5.00406**
  - lat: **38.18327 to 38.19501**
  - Route start (lat, lon): **38.19501, -5.00835** — route end (lat, lon): **38.19200, -5.02502**
- Working / target horizontal CRS: EPSG:25830 (ETRS89 / UTM 30N). Final CRS verification belongs to geodesy-specialist, not this agent.
- Buffers (SPEC 11 configuration block): `tile_buffer_m: 100` (used for tile selection), `corridor_buffer_m: 60` (downstream corridor processing).
- Effective tile-selection extent = route **+ 100 m** on all sides. The corresponding EPSG:25830 extent is **UNCONFIRMED** (no transform run) and must be read from the CNIG viewer by locating the route at its WGS84 coordinates.

---

## 5. CNIG catalogue queryability — finding: interactive-only

| Attempt | URL tried | Result |
|---------|-----------|--------|
| GET filter by province | `https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura?ambito=provincia&provincia=C%C3%33RDOBA` | Returned the **unfiltered default listing** (Cataluña tiles `PNOA-2021-CAT-…`), not Córdoba. GET query parameters do not filter the catalogue. |
| Search for STAC / WMS tile-index for LAZ | websearch (CNIG/IGN PNOA LiDAR third coverage Andalusia tile index shapefile/geopackage) | None found. CNIG publishes WMS/WMTS/WCS **only for MDT rasters**, not for the LAZ point-cloud tile grid. No STAC endpoint discovered. |

**Conclusion:** The CNIG third-coverage catalogue is **interactive-only** (JavaScript-driven search + cart + terms acceptance). Per SPEC 9.2 ("If CNIG's catalogue requires interactive tile selection or terms acceptance, document the manual download procedure instead of implementing brittle scraping"), exact tile file names **cannot** be verified by this agent and must be read by the human directly from the CNIG result list / viewer. Every tile is therefore `UNCONFIRMED`.

---

## 6. Required tiles — UNCONFIRMED (no numeric cells published)

No EPSG:25830 easting/northing cell numbers and no illustrative file names are given in this document, because none were obtained from a real EPSG:4326→EPSG:25830 transform. The human must determine the required tiles at download time using the map-based procedure in §7:

- The route + 100 m buffer can touch multiple adjacent 1 × 1 km tiles (the exact count depends on where the route falls relative to the integer-km grid in EPSG:25830).
- For **every** 1 × 1 km tile whose extent intersects the route corridor + 100 m buffer, read the exact file name directly from the CNIG viewer (`Archivo` column / `detalleArchivo`), then download that tile.
- If any intersecting tile has no matching CNIG file, record it as unavailable — do not silently substitute (SPEC 3.1).

---

## 7. Map-based tile selection procedure (human, via CNIG viewer)

The catalogue requires interactive tile selection and terms acceptance; follow these steps exactly:

1. Open https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura
2. Filter **Ámbito → Provincia → CÓRDOBA** (alternative: Municipio = Espiel, if offered).
3. Set **Formato: LAZ**.
4. Set **Temática → Edición básica (NPC02)** for Andalucía (CNIG novedades 01-09-2026: Andalucía NPC02 published; flight abr–sep 2024).
5. Zoom the map to the route using its WGS84 coordinates (lat, lon):
   - Route start: **38.19501, -5.00835**
   - Route end: **38.19200, -5.02502**
   - Then pan/zoom so the whole route plus a **100 m margin** on all sides is visible.
6. On the map, identify every 1 × 1 km tile whose extent intersects the route corridor + 100 m buffer. In the result list, match each map tile to its row.
7. For each candidate tile, click **Ver detalles** (`detalleArchivo`) and confirm: the tile's extent intersects the route + 100 m buffer; note the exact file name (`Archivo`), size (MB), and acquisition date/year if supplied.
8. Add each confirmed tile to the cart (**Añadir a la cesta**).
9. Review the cart, accept the CNIG licence terms (interactive prompt — cannot be scripted): Orden FOM/2807/2015 conditions, CC-BY 4.0 compatible, obliges recognition of origin and ownership.
10. Download: individual files via **Descarga**, or **Descarga masiva** (bulk) for the full selection. Guest accounts may be limited to 20 files per batch — use a free CNIG account or split into batches if needed.
11. Place each original LAZ file unchanged into `$PNOA_DATA_ROOT/raw/laz/<original-filename>.LAZ` (see `docs/pnoa/data-acquisition.md`). Do not rename, reproject, or modify source files; record SHA-256 per SPEC 3.2 / section 12.

---

## 8. UNCONFIRMED summary and owners

| Unconfirmed item | Must be resolved by |
|------------------|---------------------|
| Exact tile IDs / file names and availability intersecting route + 100 m buffer | **Human** (download step), via CNIG interactive viewer / result list |
| Exact EPSG:25830 easting/northing of buffered extent (which integer-km cells the route + 100 m touches) | **Human** (locate route in CNIG viewer at WGS84 38.19501,-5.00835 → 38.19200,-5.02502, then read intersecting 1×1 km tiles) |
| Per-tile acquisition date / year | Human (from CNIG `detalleArchivo`) |
| Vertical reference / vertical datum (orthometric vs ellipsoidal ETRS89/GRS80 vs EGM08) | **geodesy-specialist** (release-blocking, SPEC 4.2) |
| Lower-left vs upper-left corner convention in file names | Human (read CNIG file names) or lidar-data-specialist follow-up |

No fallback/coarser dataset is proposed. If any candidate tile is unavailable on CNIG, report it as unavailable in the manifest; do not silently substitute (SPEC 3.1).
