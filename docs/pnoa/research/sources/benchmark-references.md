# Official Z benchmark references — Córdoba pilot (Espiel SS4)

**Owner:** lidar-data-specialist (T-15p, Phase 1).  
**Status:** the human downloaded the reference files on 2026-12-12; they are recorded in §8. Every fact below is either verified from an official IGN/CNIG source (cited) or explicitly marked `UNCONFIRMED`. No tile ID, file name, vertex coordinate or elevation has been invented. Whether the downloaded MDT02 files cover the corridor is `UNCONFIRMED` (§9).

**Purpose:** provide an independent Z reference for the LiDAR corridor so geodesy-specialist (T-15) can check the PNOA orthometric heights against an official product or an official geodetic vertex. This document only lists and locates the reference data and the manual download procedure; it performs no geodesy interpretation and no comparison.

---

## 1. Reference products identified

| Reference | Official page | What it is | Z reference |
|-----------|---------------|------------|-------------|
| CNIG **MDT50 cm — 3ª cobertura** | https://centrodedescargas.cnig.es/CentroDescargas/modelo-digital-terreno-mdt50cm | PNOA LiDAR-derived DTM, 0.5 m grid, COG | "Alturas ortométricas" |
| CNIG **MDT02 — 2ª cobertura** | https://centrodedescargas.cnig.es/CentroDescargas/modelo-digital-terreno-mdt02-segunda-cobertura | DTM, 2 m grid, COG, from 2nd coverage (2015-2021) | "Alturas ortométricas" |
| CNIG **MDT05 — 1ª cobertura** | https://centrodedescargas.cnig.es/CentroDescargas/modelo-digital-terreno-mdt05-primera-cobertura | DTM, 5 m grid, COG, from 1st coverage | "Alturas ortométricas" |
| IGN **Vértice geodésico REGENTE "Pino"** (Espiel) | https://www.ign.es/web/gds-vertices · reseña https://datos-geodesia.ign.es/Red_Geodesica/Hoja0880/088051.pdf | Pillar with published ETRS89 UTM30 coordinates, ellipsoidal and orthometric height | Published `alt_orto` (orthometric) |
| IGN **Redes geodésicas** (KMZ + XLS download) | https://centrodedescargas.cnig.es/CentroDescargas/redes-geodesicas | Coordinates of REGENTE/ROI/REDNAP networks | n/a (coordinates) |
| IGN **REDNAP** signals | https://www.ign.es/web/gds-redes-nivelacion | High-precision levelling network | Orthometric |

The MDT rasters and the vertex are both candidates; which one is used as the benchmark is T-15's (geodesy-specialist) decision.

## 2. Verified facts from official sources

### 2.1 MDT products (CNIG)

- **All MDT products are orthometric:** "ETRS89 en la península, Illes Balears, Ceuta y Melilla, y REGCAN95 en Canarias… Alturas ortométricas." (catalogue pages for MDT50 cm, MDT02 and MDT05, fetched).
- **MDT50 cm:** "Modelo digital del terreno de la 3ª Cobertura (2022-2025) con paso de malla de 0,5 metros. Se ha obtenido por interpolación, a partir de la clase suelo, de los vuelos LiDAR de la 3ª cobertura…". Format COG. Unit: "Cortes de hoja 1:5.000 (subdivisión de cada MTN50 en 8 x 8 hojas)".
- **MDT50 cm versions:** "Se publicarán los modelos provisionales (MDT50cm v1) obtenidos a partir de la nube de puntos con un nivel de clasificación NPC01. Está prevista la publicación de una versión definitiva del MDT, que se elaborará a partir de clasificaciones más avanzadas (NPC02, NPC03)…". CNIG novedades 25-05-2026: MDT50cm-V1 published for Andalucía (among others) from the initial NPC01 classification. CNIG novedades 16-11-2026: MDT50cm_V2 published for Illes Balears, Comunitat Valenciana, Aragón, Región de Murcia and Islas Canarias — **Andalucía is not listed**, so for this corridor only V1 has been announced. The product is marked "Cobertura por completar".
- **MDT02:** "Modelo digital del terreno 2ª Cobertura (2015-2021) con paso de malla de 2 metros", COG, "Unidad de descarga: Hojas del MTN25".
- **MDT05:** "Modelo digital del terreno 1ª Cobertura con paso de malla de 5 metros", COG, "Unidad de descarga: Hojas del MTN50".
- **MDT file-name patterns (patterns only, not instances):** `MDT50CM-ETRS89-H<huso>-<MTN50>-<col>-<row>-COB3-V<n>.tif` (8 × 8 sub-sheet columns/rows 1..8; e.g. `MDT50CM-ETRS89-H29-0895-1-8-COB3-V1.TIF`), `MDT02-ETRS89-H<huso>-<MTN25>-<n>-COB2.tif` (e.g. `MDT02-ETRS89-H30-0914C-1-COB2.tif`), `PNOA-MDT05-ETRS89-HU<huso>-<MTN50>-LID.TIF` (e.g. `PNOA-MDT05-ETRS89-HU29-0001-LID.TIF`). The row/column order and the exact sub-sheet IDs for the corridor are `UNCONFIRMED`.
- **Source dependency (fact, not interpretation):** MDT50 cm is generated from the ground class of the same 3rd-coverage LiDAR flights that produced the pilot tiles. MDT02 and MDT05 come from earlier coverages (2nd 2015-2021, 1st). How independent each is as a benchmark is for T-15 to judge.

### 2.2 MTN50 sheet of the corridor

- The route lies in MTN50 sheet **0880 (Espiel, Córdoba)**: the IGN geodetic API records `hoja: 0880` for the REGENTE vertex "Pino" and the ROI vertex "Murrio Alto", both in Espiel (https://api-features.ign.es/collections/red_regente/items/88051 and `.../red_roi/items?bbox=...`).
- Whether the route + 100 m buffer touches the neighbouring sheets (0879, 0881, 0901, …) is `UNCONFIRMED` and must be checked in the CNIG viewer.

### 2.3 Geodetic vertex in the area (IGN API, official)

REGENTE vertex, collection `red_regente`, id **88051** (https://api-features.ign.es/collections/red_regente/items/88051):

| Field | Value |
|-------|-------|
| Nombre | Pino |
| Municipio / provincia | Espiel / Córdoba (cod_municipio 14026, cod_provincia 14) |
| Hoja MTN50 | 0880 |
| Fecha de construcción | 1984-06-01 |
| Lat / Lon (ETRS89) | 38.1976309583333 / -5.00506846111111 |
| X / Y (UTM, huso 30) | 324425.312 / 4229643.118 |
| Altitud elipsoidal (`alt_elip`) | 828.863 m |
| Altitud ortométrica (`alt_orto`) | 774.315 m |
| Reseña | https://datos-geodesia.ign.es/Red_Geodesica/Hoja0880/088051.pdf (PDF exists; fetched) |

- Position relative to the corridor (arithmetic on measured values): X 324425.312 is inside the buffered easting range 322564.413–324851.980; Y 4229643.118 is **184.626 m north** of the buffered bbox north edge 4229458.492 (buffered extent from `inspection.md`, "Route coverage (measured)", tile_buffer_m = 100).
- The published `alt_elip` and `alt_orto` differ (828.863 − 774.315 m). That difference is the published ellipsoidal–orthometric separation at the vertex; it is not applied anywhere here (SPEC 4.2).

### 2.4 Other geodesy references in the area

- **REDNAP:** the IGN features API (`red_nap`) returns **no items** for bbox lon -5.10…-4.92, lat 38.12…38.26 (query run). No levelling signal is listed inside that box. The nearest REDNAP signal is `UNCONFIRMED`; the full province list (621 items) is queryable at https://api-features.ign.es/collections/red_nap/items?nombre_prov=C%C3%B3rdoba.
- **ROI:** vertices in MTN50 0880 include 88034 "Murrio Alto" (Espiel) and 88072 "Chimorra" (Alcaracejos); none inside the corridor (positions from published lat/lon, no transform run). The nearest, exact listing: https://api-features.ign.es/collections/red_roi/items?bbox=-5.10,38.12,-4.92,38.26.

## 3. Corridor extent (measured, for selecting sheets)

From `inspection.md` (route `pilot/espiel_ss4.route.geojson`, EPSG:4326, reprojected with pyproj):

- Route bbox (EPSG:25830): E 322664.413–324751.980, N 4228047.772–4229358.492.
- Buffered bbox (tile_buffer_m = 100): E 322564.413–324851.980, N 4227947.772–4229458.492.
- `corridor_buffer_m` = 60 (SPEC 11) for downstream corridor processing; the benchmark area should cover at least the 100 m buffered extent.

## 4. What is NOT a Z benchmark

- The **EGM08-REDNAP geoid model** (listed at https://www.ign.es/web/gds-area-geodesia) is a transformation surface, not an elevation benchmark. It is not requested here.
- The **orthophoto** is not an elevation reference.
- The **MDT50 cm** is derived from the same LiDAR coverage as the pilot tiles (see §2.1); whether it can serve as an *independent* benchmark is T-15's call.

## 5. Manual download procedure (human)

### 5.1 CNIG MDT (raster)

1. Open https://centrodedescargas.cnig.es/CentroDescargas/modelos-digitales-elevaciones and choose **MDT50 cm - 3ª cobertura** (or **MDT02 - 2ª cobertura** / **MDT05 - 1ª cobertura** as decided by T-15).
2. Filter the map/ámbito to **Provincia = CÓRDOBA**, or search by **Hoja MTN50 = 0880** (Espiel).
3. Zoom the viewer to the buffered extent above (or to the route at WGS84 start 38.19501, -5.00835 / end 38.19200, -5.02502, from `tiles.md` §4).
4. Select **every** 1:5 000 sub-sheet (MDT50 cm) / MTN25 sheet (MDT02) / MTN50 sheet (MDT05) that intersects the buffered extent.
5. For each file open **Ver detalles** (`detalleArchivo`) and record: exact file name, version (V1/V2 for MDT50 cm), date/year, size, resolution, and the CRS/vertical statement.
6. Add to the cart, accept the licence terms (interactive), and download (**Descarga** or **Descarga masiva**).

### 5.2 IGN geodetic vertex (point)

1. Open https://www.ign.es/web/gds-vertices and search by **Hoja MTN50 = 0880** (or UTM 30 range around X 324425 / Y 4229643, or the lat/lon in §2.3).
2. Read the vertex "Pino" (número 88051): coordinates, `alt_elip`, `alt_orto`, precision and date.
3. Download the reseña PDF: https://datos-geodesia.ign.es/Red_Geodesica/Hoja0880/088051.pdf.
4. Alternatively download the whole network as KMZ/XLS from https://centrodedescargas.cnig.es/CentroDescargas/redes-geodesicas.

### 5.3 Where to put the files

- Reference rasters go to `$PNOA_DATA_ROOT/raw/elevation/<original-filename>.TIF` (the directory already exists in the data-root layout). The vertex reseña goes next to them or into `processed/metadata/` as the human prefers; record the path.
- Keep original file names unchanged; do not reproject, resample or edit the downloaded files.
- `raw/` is currently frozen read-only (`--freeze-raw`, checksums in `raw/SHA256SUMS`). The human must add the reference files and re-freeze (this is a human/data-root operation, not a runner command in this task).
- Record for each file: source institution, product name, original file name, download URL/page, download date (UTC), version, CRS and vertical statement, size, and SHA-256 (SPEC 3.2 / 12).

## 6. Licence and attribution

From the CNIG catalogue pages (quoted):

> El uso de la información de los productos y servicios de datos geográficos definidos en la Orden FOM/2807/2015, así como sus derivados, conlleva la aceptación por el usuario de las condiciones generales de dicha orden, concretada en una licencia de uso, compatible con CC-BY 4.0. Esta licencia obliga a reconocer y mencionar el origen y la propiedad.

- The exact attribution string for the MDT products and for the geodesy data is `UNCONFIRMED` (the LiDAR-specific formula in `tiles.md` §2 must not be reused for a different product).
- Official references: Orden FOM/2807/2015 https://www.boe.es/boe/dias/2015/12/26/pdfs/BOE-A-2015-14129.pdf; CNIG licence conditions http://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf.

## 7. UNCONFIRMED summary and owners

| Item | Status | Resolved by |
|------|--------|-------------|
| Exact MDT50 cm / MDT02 / MDT05 file names for the corridor | `UNCONFIRMED` | Human (CNIG viewer, §5.1) |
| MDT50 cm version available for Andalucía (V1 only announced vs V2) | `UNCONFIRMED` | Human (`detalleArchivo`) |
| Which MTN50/MTN25/1:5 000 sheets the buffered extent touches | `UNCONFIRMED` | Human (CNIG viewer) |
| Exact nearest REDNAP signal (none returned in the 50 km box) | `UNCONFIRMED` | Human / IGN REDNAP viewer |
| Which reference is the benchmark (MDT vs vertex) and the comparison method | `UNCONFIRMED` | **geodesy-specialist** (T-15) |
| Vertical reference of MDT and vertex in the EGM2008-REDNAP realization | `UNCONFIRMED` | **geodesy-specialist** (T-15) |
| Attribution string for MDT / geodesy products | `UNCONFIRMED` | Human / CNIG metadata |

No code is written or run by this task; the download is manual (SPEC 9.2).

## 8. Provenance record of the downloaded reference files

The human downloaded these files on **2026-12-12** (as reported in the T-15p sprint row and the download request; the date is not stored in the files) into `~/data/cordoba_pnoa/raw/elevation/` (`$PNOA_DATA_ROOT/raw/elevation/`). The SHA-256 values are those listed in `raw/elevation/SHA256SUMS`. They were **not recomputed by this agent** (the `sha256sum` command is not permitted in this role); they are quoted, not verified here.

### 8.1 `088051.pdf` - IGN reseña of REGENTE vertex 88051 "Pino"

| Field | Value |
|---|---|
| Source institution | IGN (Instituto Geográfico Nacional, Spain) |
| Product | Reseña of REGENTE geodetic vertex 88051 "Pino", Espiel (Córdoba), MTN50 sheet 0880 |
| Original file name | `088051.pdf` |
| Location | `raw/elevation/088051.pdf` |
| Official page / URL | https://www.ign.es/web/gds-vertices ; reseña PDF: https://datos-geodesia.ign.es/Red_Geodesica/Hoja0880/088051.pdf |
| Download date (UTC) | 2026-12-12 (reported by the human) |
| Acquisition / construction date | Vertex built 1984-06-01 (IGN API, §2.3) |
| CRS | ETRS89, UTM zone 30 (published X/Y and lat/lon in §2.3) |
| Vertical reference | Published ellipsoidal `alt_elip` 828.863 m and orthometric `alt_orto` 774.315 m (IGN API, §2.3); realization `UNCONFIRMED` (T-15) |
| Licence / attribution | IGN/CNIG; see §6. Exact attribution string `UNCONFIRMED` |
| Size | 1,246,136 bytes |
| SHA-256 | `46da6378190d3c8444c3cc229ff25b01a6fdc2a7c20b3941757936f556403331` |

The PDF's text could not be extracted (its content streams are compressed and no PDF text tool is permitted in this role), so the coordinates and altitudes above are the IGN API values already cited in §2.3, not values transcribed from this PDF.

### 8.2 `MDT02-ETRS89-HU30-0880-3-COB2.tif`

| Field | Value |
|---|---|
| Source institution | CNIG / IGN (Spain) |
| Product | MDT02 - 2ª cobertura (PNOA-derived DTM), 2 m grid, COG |
| Original file name | `MDT02-ETRS89-HU30-0880-3-COB2.tif` |
| Location | `raw/elevation/MDT02-ETRS89-HU30-0880-3-COB2.tif` |
| Official page / URL | https://centrodedescargas.cnig.es/CentroDescargas/modelo-digital-terreno-mdt02-segunda-cobertura (manual, interactive download: SPEC 9.2) |
| Download date (UTC) | 2026-12-12 (reported by the human) |
| Year / coverage | 2nd coverage 2015-2021 (CNIG, §2.1); download unit `0880-3`, huso 30, from the file name. Per-sheet acquisition year `UNCONFIRMED` (the downloader reports 2020) |
| CRS | ETRS89 / UTM zone 30N (EPSG:25830 as stated in the download request; CNIG states ETRS89 for peninsular Spain; the GeoTIFF citation embedded in both files contains "UTM zone 30"/"30N") |
| Vertical reference | Orthometric heights - "Alturas ortométricas" (CNIG, quoted in §2.1); geoid model/realization `UNCONFIRMED` (T-15) |
| Resolution | 2 m (CNIG product statement; the file header was not read) |
| Header bounds / nodata | `UNCONFIRMED` (§9) |
| Licence / attribution | CNIG terms, CC-BY 4.0 compatible (§6). Exact attribution string `UNCONFIRMED` |
| Size | 126,219,952 bytes |
| SHA-256 | `5bde4a191c31e8e9be0fe12a60e3df11f1ff2e9de9ff43c39eaea70838fd474f` |

### 8.3 `MDT02-ETRS89-HU30-0880-4-COB2.tif`

Same source, product, CRS, vertical reference and licence as §8.2.

| Field | Value |
|---|---|
| Original file name | `MDT02-ETRS89-HU30-0880-4-COB2.tif` |
| Location | `raw/elevation/MDT02-ETRS89-HU30-0880-4-COB2.tif` |
| Download date (UTC) | 2026-12-12 (reported by the human) |
| Year / coverage | 2nd coverage 2015-2021 (CNIG, §2.1); download unit `0880-4`, huso 30, from the file name. Per-sheet acquisition year `UNCONFIRMED` (the downloader reports 2020) |
| Header bounds / nodata | `UNCONFIRMED` (§9) |
| Size | 130,128,971 bytes |
| SHA-256 | `8482d6fd5c1ad790a6413449d465254b6aaab2033b5e0ed87714d55daa2974de` |

## 9. Corridor coverage check (MDT02 reference tiles)

**Status: BLOCKED - result `UNCONFIRMED`.**

- Corridor bbox (EPSG:25830): E 322564-324852, N 4227948-4229458 (§3).
- Required check: read each TIF header (bounds, CRS, resolution, nodata) with rasterio from the PNOA venv and intersect it with the corridor bbox.
- Blocked by: this role may only run `bash scripts/agents/run_pnoa.sh inspect*` and `manifest*`; those subcommands accept only `.laz/.las` inputs (`tools/pnoa_preprocessor/src/pnoa_preprocessor/inspect.py`, `_TILE_SUFFIXES`), and no direct python/rasterio command is permitted. Per rule R3 I did not work around the permission.
- Therefore: whether the two MDT02 tiles fully cover the corridor is `UNCONFIRMED`; no missing tile or sheet can be named or excluded, and none is guessed from the file names.
- Owner: **raster-specialist** (raster tooling per `docs/pnoa/agent-roster.md`), or a human running the check.
- To resolve it (with rasterio available, e.g. from the PNOA preprocessing venv configured in `scripts/agents/runner.env`):

```python
import rasterio
corridor = (322564, 4227948, 324852, 4229458)  # E_min, N_min, E_max, N_max
for p in ["/home/simulador/data/cordoba_pnoa/raw/elevation/MDT02-ETRS89-HU30-0880-3-COB2.tif",
          "/home/simulador/data/cordoba_pnoa/raw/elevation/MDT02-ETRS89-HU30-0880-4-COB2.tif"]:
    with rasterio.open(p) as ds:
        print(p, ds.crs, ds.bounds, ds.res, ds.nodata)
```

Record each `bounds` and check whether the union of the two tiles contains the corridor bbox; any part outside is the gap, to be named by tile/sheet.

## 10. Vertex "Pino" containment (arithmetic on measured values)

Vertex Pino: X 324425.312, Y 4229643.118 (IGN API, §2.3).

| Check | Reference extent (EPSG:25830) | Result |
|---|---|---|
| Tile 324-4230, easting (LAZ header, `inspection.md`) | 324000.0 - 324999.999 | inside: 425.312 m from the west edge, 574.687 m to the east edge |
| Tile 324-4230, northing (LAZ header, `inspection.md`) | 4229000.0 - 4229999.999 | inside: 643.118 m from the south edge, 356.881 m to the north edge |
| DTM extent, easting (T-21 real run, 3000 x 3000 grid) | 322000 - 325000 | inside: 2425.312 m from the west edge, 574.688 m to the east edge |
| DTM extent, northing (T-21 real run) | 4227000 - 4230000 | inside: 2643.118 m from the south edge, 356.882 m to the north edge |

Conclusion: the vertex lies inside tile 324-4230 and inside the DTM extent on both axes. The DTM extent equals the nine-tile LAZ union bounds in `inspection.md` (E 322000.0-324999.999, N 4227000.0-4229999.999) rounded to the grid edge.
