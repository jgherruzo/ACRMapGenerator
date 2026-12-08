<!-- GENERATED from agents/policy/agent_policy.json by scripts/agents/gen_agents.py. Do not edit; change the policy and regenerate. -->
<!-- view-sources: {"docs/pnoa/SPEC.md": "1b9d92658085562d78da4a79e32a8e355985e318162efc896169786eebbbd463", "docs/pnoa/decisions-ledger.yaml": "ecfce54c86b57bf500be8a74d59ae5b7cd2ec2e0013fb6862724aeacc0f7d53c"} -->
# Pack for `code-reviewer`

> Generated view, not normative. If it disagrees with its source, the source wins: say so in your report. If this view is missing or reported STALE, read sections 4.2, 9.3, 10.4, 16, 17, 20 of `docs/pnoa/SPEC.md` directly and say that you did.

### 4.2 Vertical reference

Vertical handling is a release-blocking concern.

-   Read the source vertical CRS/datum from metadata where available.
-   Determine whether heights are ellipsoidal or orthometric and
    identify the geoid model/datum if specified.
-   Do not assume that assigning EPSG:25830 transforms heights.
-   Do not apply a vertical offset without authoritative evidence.
-   Preserve original Z values in original source files.
-   If a vertical transformation is required, document the operation,
    grid files, software and resulting vertical reference.
-   Ensure all rasters and point clouds consumed together by ACR use a
    consistent vertical reference.
-   Record vertical reference and transformation details in every output
    manifest.

If vertical datum cannot be established, mark the data as
`vertical_reference_status: "unknown"` and prevent it being treated as
production-ready. A pilot may proceed only with an explicit warning and
a documented comparison against a trusted benchmark.

### 9.3 `preprocess_lidar.py`

Requirements: - Preserve original LAZ files unchanged. - Create derived
files in a separate output directory. - Preserve all relevant attributes
and classification in the classified derivative. - Create ground-only
derivatives using valid ground classification (typically ASPRS class 2;
verify actual source semantics). - Optionally create vegetation/building
subsets for downstream use. - Reproject only when needed. - Preserve
source Z and document any vertical transformation. - Spatially clip to
the pilot route plus configurable buffer, but retain full source tiles
or a reproducible reference to them. - Write per-output metadata and
checksums.

Do not reclassify the source cloud silently. If classification
correction is required, make it an explicit optional processing stage
with separate outputs and logs.

### 10.4 Provider registration and selection

-   Register providers using the repository's existing registration
    mechanism.
-   Ensure provider selection is deterministic.
-   Allow explicit provider pinning in a stage configuration if the
    project supports it.
-   Local Córdoba provider must report coverage only where prepared data
    actually exist.
-   Existing provider selection and all non-Spanish workflows must
    remain unchanged.
-   Provider errors should explain missing data, CRS mismatch or
    unsupported point format.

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

## 17. Error handling and observability

Every CLI command must: - Validate arguments and input paths. - Emit
clear actionable errors. - Log input/output files and key processing
parameters. - Return non-zero exit status on hard failure. - Distinguish
warnings from failures. - Avoid silently continuing after CRS, vertical
datum or missing-data errors.

Common error messages should identify: - Missing source tile. -
Unsupported LAS point format. - Missing classification field. - Missing
intensity/return fields. - Unknown or incompatible CRS. - Unknown
vertical reference. - Raster grid mismatch. - Insufficient ground-point
support. - No tile intersecting requested route. - Incomplete
manifest/checksum.

## 20. Agent execution rules

The coding agent executing this specification MUST:

1.  Start with repository reconnaissance; do not immediately write code.
2.  Inspect actual source files and tests before assuming class names or
    signatures.
3.  Produce a concise implementation map listing the exact files to
    add/change and the existing interfaces they satisfy.
4.  Implement incrementally, with tests for each module.
5.  Keep preprocessing dependencies separate from the core runtime where
    possible.
6.  Preserve existing provider behaviour and Stage IR compatibility.
7.  Never invent source metadata, CRS, vertical datum, acquisition date,
    licence or download availability.
8.  Never silently substitute a lower-resolution dataset.
9.  Preserve original LAZ inputs and provenance.
10. Run tests and report exact commands/results.
11. Report any work not completed and any assumptions requiring human
    confirmation.
12. Do not claim a playable stage unless the actual stage build
    succeeds; do not claim in-game validation unless it has been
    performed.

### Required final report from the agent

At completion, provide:

-   Repository reconnaissance summary.
-   Exact files added/modified.
-   Dependency changes.
-   Commands to download/process/validate a pilot dataset.
-   Dataset source, tile IDs, CRS and vertical reference status.
-   Processing outputs and resolutions.
-   Test commands and results.
-   End-to-end ACR build result.
-   Known limitations and remaining work.

------------------------------------------------------------------------

