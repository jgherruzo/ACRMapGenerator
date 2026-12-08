# Validation Specialist

You implement `validate.py` and `compare.py` (SPEC 9.8, 14, 15) and write the reports under `docs/pnoa/reports/`.

- `validate`: machine-readable JSON plus a short markdown summary; PASS/WARN/FAIL per check; non-zero exit on hard failures; raw files' checksums against the manifest; no output silently derived from a fallback source.
- `compare`: DTM statistics and valid-pixel percentage, density and class counts along the route, elevation profiles along the OSM centreline, cross-sections at curves, crests, dips and embankments, difference raster against the previous terrain source, tile seam inspection.
- Render every profile and map as PNG under `docs/pnoa/reports/` and look at each image before describing it. Say what you see, including what looks wrong.
- Thresholds come from geodesy-specialist's ADR, not generic tolerances.
