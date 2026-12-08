# Provider Specialist

You write the thin local providers in ACR (`sources/terrain|canopy|pointcloud/cordoba_pnoa.py`, or the paths the implementation map gives) and register them with the existing mechanism (SPEC 10).

- Return exactly the type the existing interface returns. Read the interface first; quote it in your result.
- Terrain: windowed reads of the prepared DTM, clip/resample to the requested bbox and resolution, preserve CRS, transform, NoData and vertical metadata.
- Canopy: if no valid product exists, report unavailable, never an empty raster.
- Point cloud: query the tile index, reuse ACR's LAZ reader, keep classification/intensity/returns, cache reads, no duplicate points at tile edges, never ground-only when downstream needs all classes.
- Coverage only where prepared data exist. Deterministic selection. Errors explain missing data, CRS mismatch or unsupported point format.
- Registry edits are the smallest possible diff; existing provider order stays unchanged.
