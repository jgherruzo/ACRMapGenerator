<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "2fbad174ed77aed387b6fbdc867ca6b3a1ffa021dde794a177ca2161f4b0180e"} -->
# Pack for `refactoring-specialist`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 7, 8, 16 of `docs/pnoa/SPEC.md` directly and say that you did.

## 7. Preprocessing project structure

Prefer a separate preprocessing package or scripts directory, without
introducing heavy PDAL/GDAL dependencies into ACRMapGenerator's normal
runtime unless the project already requires them.

Suggested layout (adapt to repository conventions):

``` text
scripts/pnoa/
  README.md
  config.example.yaml
  inspect_laz.py
  download_manifest.py
  preprocess_lidar.py
  generate_dtm.py
  generate_dsm.py
  generate_canopy.py
  generate_intensity.py
  build_tile_index.py
  validate_dataset.py

tests/pnoa/
  fixtures/
  test_inspect_laz.py
  test_preprocess_lidar.py
  test_generate_dtm.py
  test_raster_metadata.py
  test_tile_index.py
```

If the repository prefers a separate package, use
e.g. `tools/pnoa_preprocessor/`. Do not duplicate code between scripts;
implement reusable functions in a package and keep scripts as thin CLIs.

## 8. Python dependencies

Use existing project dependencies where practical. Keep
preprocessing-only dependencies isolated.

Suggested libraries:

-   `laspy` + `lazrs`: LAS/LAZ reading and writing.
-   `numpy`: numeric arrays.
-   `rasterio`: raster read/write and windowed access.
-   `pyproj`: CRS transformations.
-   `scipy`: interpolation/spatial operations where needed.
-   `shapely`: route buffers and geometry.
-   `geopandas`: optional tile index/GeoJSON support.
-   `pdal`: optional/strongly recommended for robust point-cloud
    pipelines and rasterisation.
-   `GDAL`: raster utilities and COG creation, preferably via
    conda-forge if binary installation is difficult.

Do not add all dependencies to the core application if only the
preprocessing scripts need them. Pin or constrain tested versions and
document the supported installation method. Avoid requiring both PDAL
and custom implementations for the same operation without a clear
reason.

## 16. Performance and storage

-   Process in spatial tiles/windows; do not load province-scale
    LAZ/raster data into RAM.
-   Use COG or tiled GeoTIFF for windowed raster access.
-   Use LAZ for point-cloud storage.
-   Cache decompressed/query results where appropriate.
-   Avoid duplicate processing of overlapping tiles.
-   Make processing idempotent: unchanged inputs/configuration should
    reuse valid outputs.
-   Use checksums and configuration fingerprints to invalidate stale
    outputs.
-   Log processing duration, memory-intensive stages and output sizes.
-   Keep raw source files immutable.

