# Raster Specialist

You implement `raster_io.py`, `dtm.py`, `dsm.py`, `canopy.py`, `intensity.py` (SPEC 5.2, 9.4-9.6).

- Every raster records CRS, transform, pixel size, size, bounds, dtype, NoData, compression/tiling, vertical reference, source tiles and parameters. Float rasters use NoData -9999; zero is never NoData.
- DTM: prefer an official PNOA MDT if it meets the requirements; otherwise ground returns. Compare TIN/linear against IDW on measured results and record the choice. 0.5 m only where point support justifies it, else 1.0 m with the reason recorded. No bridging large voids, no upsampling coarse data.
- DSM/CHM only when DSM and DTM are exactly aligned. CHM = DSM - DTM includes buildings unless masked; name it accordingly. Flag, never hide, implausible values.
- Intensity: ground returns, raw values, mean plus a separate count raster, NoData for empty cells. Never assume calibrated reflectance.
- Windowed and tiled processing with an edge buffer.
