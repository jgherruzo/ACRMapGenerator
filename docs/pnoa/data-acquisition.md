# Manual CNIG download procedure — PNOA LiDAR 3ª Cobertura (Córdoba pilot)

**Audience:** the human who downloads the source tiles.  
**Owner:** lidar-data-specialist (`docs/pnoa/data-acquisition.md`).  
**Status:** draft. Every tile ID and availability below is UNCONFIRMED until confirmed on the CNIG catalogue (see `docs/pnoa/research/sources/tiles.md`). Do not script around interactive tile selection or terms acceptance (SPEC 9.2). This procedure is for a human; follow it exactly.

## 0. Before you start

- **Data root:** `$PNOA_DATA_ROOT` (read-only for the specialist; writable by you). Original LAZ files go to `$PNOA_DATA_ROOT/raw/laz/`. Derived products go to `processed/` via `scripts/agents/run_pnoa.sh` only. **Never write source LAZ into the Git repository.**
- **Product:** PNOA LiDAR — 3ª Cobertura (2022-2025), Andalucía, classification NPC02 (basic edition). Catalogue: https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura
- **Target CRS:** EPSG:25830 (ETRS89 / UTM 30N). Vertical datum is **not yet verified** (CNIG catalogue says orthometric heights; IGN technical spec 2022 says ellipsoidal ETRS89/GRS80). geodesy-specialist must confirm before production use (SPEC 4.2). Treat vertical reference as `unknown` until then.
- **Licence:** Orden FOM/2807/2015 conditions, compatible with CC-BY 4.0; you must acknowledge origin and ownership (see §6 Attribution).
- **Tile selection extent:** route `pilot/espiel_ss4.route.geojson` (EPSG:4326) **+ 100 m buffer** (SPEC 11 `tile_buffer_m`). The exact 1 × 1 km tiles intersecting that extent are **UNCONFIRMED** and must be read from the CNIG interactive viewer using the map-based procedure in `docs/pnoa/research/sources/tiles.md` §7 (no numeric UTM cells are published there).

## 1. Open the CNIG catalogue

1. Open https://centrodedescargas.cnig.es/CentroDescargas/lidar-tercera-cobertura in a browser.
2. Confirm you are on product **LiDAR - 3ª Cobertura (2022-2025)** (page heading; "Ficheros digitales de nubes de puntos 3D… 1 × 1 km… 5 puntos/m² o superior… Formato: Fichero LAZ").
3. If you do not already have a CNIG account, decide whether to register: download is free; a free account removes guest bulk-download limits. Direct single-file download may work as guest depending on current portal rules — check the page.

## 2. Select the coverage area (Córdoba)

Choose ONE of these filter paths on the catalogue page (Ámbito):

- **Recommended:** Ámbito → Provincia → **CÓRDOBA**. Then the results cover all of Córdoba province; pick the tiles that intersect the route + 100 m buffer.
- **Alternative:** Ámbito → Municipio → **Espiel** (if offered).
- **Alternative:** Ámbito → Coordenadas → UTM ETRS89, huso **30**, enter x/y around the buffered extent (the exact easting/northing are UNCONFIRMED and must be obtained by locating the route at WGS84 38.19501,-5.00835 → 38.19200,-5.02502 in the CNIG viewer; do not use guessed numbers).
- **Alternative:** Ámbito → Hoja MTN50, then select sheets covering Espiel (Córdoba).

Result list shows columns: Archivo (file name), Formato (LAZ), Fecha descarga, Escala (5 ptos/m²), MB, Acciones (Localizar en mapa / Ver detalles / Descarga).

## 3. Select the classification level

In **Temática** choose **Edición básica (NPC02)** for Andalucía.  
CNIG novedades (01-09-2026): Andalucía 3ª coverage published at NPC02. If NPC02 is not offered for a specific tile, note it and do not silently substitute another product — report the tile as unavailable and flag it.

## 4. Select the exact tiles

Use the map-based procedure in `docs/pnoa/research/sources/tiles.md` §7:

1. Open the CNIG third-coverage viewer, filter Provincia = CÓRDOBA, Formato = LAZ, Temática = Edición básica (NPC02).
2. Zoom to the route at its WGS84 coordinates (lat, lon): start **38.19501, -5.00835**, end **38.19200, -5.02502**, then pan/zoom so the whole route plus a 100 m margin on all sides is visible.
3. Select **every** 1 × 1 km tile whose extent intersects the route corridor + 100 m buffer.
4. For each selected tile, open **Ver detalles** (`detalleArchivo`) and confirm: the tile's actual extent intersects the route + 100 m buffer; note the exact file name, file size, acquisition date/year if supplied, and any metadata.
5. Add each confirmed tile to the cart (**Añadir a la cesta**).
6. Repeat until all tiles intersecting the route + 100 m buffer are selected. If a tile has no matching file, record it as unavailable — do not replace with a coarser dataset.

## 5. Accept terms and download

1. Review the cart. The CNIG licence (Orden FOM/2807/2015, CC-BY 4.0 compatible) requires you to acknowledge origin and ownership — accept the terms as prompted by the portal (this is interactive; it cannot be scripted).
2. Download: individual files via **Descarga**, or **Descarga masiva** (bulk) for the full selection. Guest accounts may be limited to 20 files per batch — use a free CNIG account or split into batches if needed.
3. Downloads are resumable only if the endpoint permits it (per SPEC 9.2); otherwise re-download the missing file.

## 6. Place files and record provenance

1. Put each original LAZ file unchanged into:
   ```
   $PNOA_DATA_ROOT/raw/laz/<original-filename>.LAZ
   ```
   Do not rename, reproject, or modify source files. Originals are immutable (SPEC 9.3).
2. For every file record in the manifest (SPEC 3.2 / section 12):
   - Source institution and product: CNIG / IGN — PNOA LiDAR 3ª Cobertura (2022-2025)
   - Original filename and download URL/page (the CNIG `detalleArchivo` URL and the catalogue page)
   - Download date (UTC)
   - Acquisition date/year, if supplied (from `detalleArchivo`)
   - Coverage identifier / tile name (exact file name)
   - Original CRS (ETRS89 + UTM huso; horizontal EPSG:25830 for Córdoba — vertical datum UNCONFIRMED pending geodesy-specialist)
   - LAS/LAZ version and point format (read from the file header later with the inspect runner)
   - Point count, bounding box, point density estimate (from inspect runner)
   - Classification histogram, returns, intensity, RGB/NIR (from inspect runner)
   - File size and SHA-256 checksum
   - Licence: CC-BY 4.0 compatible (Orden FOM/2807/2015)
   - Attribution text (see §7)

3. Do not proceed to `processed/` until the source files are checksummed and the manifest entries exist. Derived data is produced only through `bash scripts/agents/run_pnoa.sh`.

## 7. Licence and attribution text (official source)

From the CNIG catalogue page "Licencia y reconocimiento":

> El uso de la información de los productos y servicios de datos geográficos definidos en la Orden FOM/2807/2015, así como sus derivados, conlleva la aceptación por el usuario de las condiciones generales de dicha orden, concretada en una licencia de uso, compatible con CC-BY 4.0. Esta licencia obliga a reconocer y mencionar el origen y la propiedad.

Attribution formula to reproduce in derivatives/manifest:

> LiDAR-PNOA-cob3 - 2022-2025
> © Organismo Autónomo Centro Nacional de Información Geográfica (CNIG)
> Calle General Ibáñez de Ibero, 3. 28003 - Madrid - España.
> NIF: ES Q2817024I - NIPO: 798-20-071-1 - DOI: 10.7419/162.09.2020

Official licence references:
- Orden FOM/2807/2015: https://www.boe.es/boe/dias/2015/12/26/pdfs/BOE-A-2015-14129.pdf
- CNIG condiciones de licencia: http://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf (linked from catalogue)

## 8. What remains UNCONFIRMED (and who resolves)

| Item | Resolved by |
|------|-------------|
| Exact tile file names, sizes, availability for the route + 100 m buffer | Human — read from CNIG catalogue result list (this procedure) |
| Per-tile acquisition date / year | Human — from CNIG `detalleArchivo` |
| Exact EPSG:25830 buffered extent / confirmation the candidate bands cover the route | Human — pyproj transform or CNIG UTM coordinate search |
| Vertical reference / vertical datum (orthometric vs ellipsoidal ETRS89/GRS80 vs EGM08) | **geodesy-specialist** (release-blocking, SPEC 4.2) |
| Final CRS verification | **geodesy-specialist** |

Once all tiles are in `$PNOA_DATA_ROOT/raw/laz/` and checksummed, the next step (`setup_data_root.sh --freeze-raw`, opens after T-03) and inspection (`bash scripts/agents/run_pnoa.sh inspect …`) are handled by other agents.
