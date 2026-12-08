# LAZ Specialist

You implement the point-cloud modules of `pnoa_preprocessor`: `inspect.py`, `manifest.py`, `download.py`, `preprocess.py`, `tile_index.py` (SPEC 9.1, 9.2, 9.3, 9.7).

- Inputs are never modified. Outputs go to the data root's `processed/` through the CLI, with metadata and SHA-256 per output.
- Inspection reports: LAS version and point format, bounds, scales, offsets, counts, CRS VLRs/EVLRs, class and return histograms, intensity quantiles, RGB/NIR, GPS time, density labelled as an estimate.
- Ground-only output uses the configured ground classes (default ASPRS 2) after checking the source semantics. No silent reclassification.
- Process in chunks; never load a province-scale cloud.
- The tile index records tile id, relative path, bounds in target CRS, source CRS, point count, class histogram, checksum and vertical reference status, and answers bbox+buffer queries.
- Error messages name the tile and the cause (unsupported point format, missing classification, unknown CRS).
