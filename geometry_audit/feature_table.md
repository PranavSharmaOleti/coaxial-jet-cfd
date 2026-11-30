# SMC017 / C0 feature table — accepted wedge, IGES checked

Geometry source of record: `wedge-single-case` (5° wedge, all `checkMesh` gates passed).
Built from the PhD ASCII mesh profile via `foamToSurface` → STL → `extract_profile.py`
→ `make_nozzle_solid.py` → single-block background + snappy repatching.

The IGES was **not** used as a build input, but it **has now been checked** with
`tools/check_iges.py` using its 35 unambiguous LINE entities (70 endpoints).
Its bounding box matches the converted mesh exactly. `tools/gen_blockmesh.py`
(Dp = 11.24 mm from the paper) is a scaffold only, not SMC017.

## Domain and scale

| Feature | Value | Status | Notes / action |
|---|---:|---|---|
| IGES LINE x_min | -0.23051820 m | established | from 35 LINE entities |
| IGES LINE x_max | 2.03200000 m | established | from 35 LINE entities |
| IGES LINE y_min | 0.00000000 m | established | axis |
| IGES LINE y_max | 1.52400000 m | established | far field |
| IGES LINE z | 0 | established | planar geometry |
| Source domain length | 2.26251820 m | established | IGES and converted mesh agree |
| Production wedge x_min | -0.1998 m | inferred | jet-inlet plane; upstream strip omitted |
| Production wedge x_max | 2.032 m | inferred | outlet plane |
| Production wedge length | 2.2318 m | inferred | 0.0307 m shorter than source |
| Far-field radius | 1.524 m | established | IGES LINE y_max |
| D from 40D (x length) | 56.563 mm | confirmed conflict | present in IGES itself |
| D from 30D (y length) | 50.800 mm | confirmed conflict | present in IGES itself |
| D conflict resolution | unresolved | confirmed | Do not choose a D; report ambiguity |
| Paper Dp | 11.24 mm | supplied (paper) | different configuration; not authoritative |
| Wedge angle | 5° total | assumed | chosen; patches at ±2.5° |

## Nozzle and internal flow

| Feature | Value | Status | Notes / action |
|---|---:|---|---|
| Jet-inlet plane | x = -0.1998 m | inferred | from converted mesh patch |
| Jet-inlet radius | 0.03935 m | inferred | from jet-inlet patch |
| Jet-inlet diameter | 0.0787 m | inferred | from above |
| Nozzle outer radius (upstream) | 0.04935 m | confirmed by IGES LINE | at x = -0.23051820 |
| Far-field/jet boundary radius | 0.03940556 m | confirmed by IGES LINE | at x = 0.4572 |
| Nozzle wall x range | -0.230518 .. 0 m | inferred | from converted mesh |
| Nozzle exit plane | x = 0 m | inferred | where nozzle wall ends |
| Inner contour | `nozzle_profile.csv` | inferred, unreliable | classifier-floor limited near 0.015 m |
| Throat radius | ~0.0150 m from profile | unreliable | profile floor-limited; not established |
| Throat diameter | ~0.030 m from profile | unreliable | do not report as established |
| Exit inner radius | 0.01507 m from profile | unreliable | floor-limited; lip uncertain |
| Exit inner diameter | ~0.0301 m from profile | unreliable | do not report as established |
| Exit outer radius | 0.05197 m from profile | inferred | consistent with IGES outer radius band |
| Lip thickness | ~0.0369 m | unreliable | outer − inner; inner is floor-limited |
| Internal walls | nozzle-wall patch | inferred | no-slip, adiabatic in BASE |
| Axis location | y = 0, z = 0 | established | IGES LINE y_min and slab axis patch |

The IGES also contains B-spline/composite-curve entities that may define the
precise internal contour, but they are not needed for the accepted mesh and were
not parsed. If a later stage requires a defensible throat diameter, parse those
entities or export the IGES to STL with external CAD tooling.

## Mesh status

| Feature | Value | Status | Notes |
|---|---:|---|---|
| Accepted mesh | `wedge-single-case` | established | 6698 cells, 6 patches |
| checkMesh | all gates passed | established | determinant min 0.919; skew max 0.307 |
| Rejected slab | `openfoam-case` direct conversion | historical | skew 4.1057; 811 low-det cells |
| Rejected snappy wedge | `wedge-case` | historical | 1 zero-det cell; 109 low-weight faces |
| Rejected extrude wedge | `wedge-extrude-case` | historical | all cells negative volume |

## Bottom line

The accepted wedge is geometrically valid and fit for the numerical BASE run.
The IGES check is complete: it confirms the domain extents and the 50.8/56.6 mm
D conflict directly in the CAD file, so the conflict is not a conversion artifact.
Report it as an unresolved dimensional ambiguity. Do not quietly treat any
inferred inner-contour diameter as established.
