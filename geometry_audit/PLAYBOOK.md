# SMC017 wedge mesh — verified playbook

Source of truth: `../07_execution_plan_v7.md` (shockFluid + SST) and `../08_smc017_lookup.md`. The nozzle-resolved route below is retired.
This playbook is only the executable checklist for section 3 of that plan.

## Non-negotiables before any generated script is handed over

1. `assert` every text replacement actually changed the file; never rely on a silent `str.replace`.
2. Print derived bounds after profile extraction. Expected: `r_inner ≈ 0.0218–0.0394 m`, `r_outer ≈ 0.04935 m`.
3. Use `r = abs(y)` for the converted slab. `z` is slab thickness, not radial distance.
4. Never force the nozzle contour monotone; it is converging–diverging.
5. Exclude `jet-inlet` and `inflow` triangles from the nozzle-wall classifier.
6. `snappyHexMesh` reads solids from `constant/geometry/`, and OF13 requires `file "name.stl";` in the geometry sub-dictionary.
7. Adjacent `blockMesh` blocks must have identical face subdivision. Keep `nx_near == nx_far`.
8. Boundary faces must be unique. Duplicate/reversed faces abort `blockMesh`.
9. Check `snappyHexMeshDict` after every edit — replacements have silently missed before.
10. `checkMesh` must pass before any solver run. A "visually fine" mesh is not enough.

## Verified chain

```bash
cd /home/sankara/Projects/coaxial-jet-cfd

# 1. Faceted reference from the converted slab
foamToSurface openfoam-case/constant/triSurface/PhD_boundaries.stl -tri -case openfoam-case

# 2. Profile (correct radial coordinate + clean classifier)
python3 tools/extract_profile.py \
  openfoam-case/constant/triSurface/PhD_boundaries.stl \
  geometry_audit/nozzle_profile.csv

# 3. Closed nozzle solid, ntheta = 25
python3 tools/make_nozzle_solid.py \
  geometry_audit/nozzle_profile.csv \
  wedge-case/constant/triSurface/nozzleSolid.stl

# 4. snappyHexMesh reads it from constant/geometry/
cp wedge-case/constant/triSurface/nozzleSolid.stl \
   wedge-case/constant/geometry/nozzleSolid.stl

# 5. Background wedge: r_axis=1e-3, r_split=0.04935, nx_near==nx_far,
#    ambient radial grading (1 1.35 1), snap=false, level (0 0)
python3 tools/make_background_wedge.py > wedge-case/system/blockMeshDict
rm -rf wedge-case/constant/polyMesh

blockMesh -case wedge-case > wedge-case/log.blockMesh 2>&1
snappyHexMesh -case wedge-case -overwrite > wedge-case/log.snappyHexMesh 2>&1

# 6. Audit
checkMesh -case wedge-case \
  -allGeometry -allTopology -meshQuality -writeSurfaces -writeSets \
  -nonOrthThreshold 70 -skewThreshold 4 \
  > wedge-case/log.checkMesh 2>&1
```

## Acceptance gates

- Wedge patches at 2.5° both sides.
- Non-orthogonality max ≤ 70°; skewness max ≤ 4.
- Zero negative/zero-volume cells.
- Zero underdetermined cells, zero concave cells, zero low-weight faces, zero low-volume-ratio faces.
- No `Failed N mesh checks`.
- If any gate fails: use `tools/vtk_bounds.py` on the failing VTK sets, locate the coordinates, fix the cause, rerun the whole chain. Do not patch one symptom at a time without locating it.

## Known traps already hit

Duplicate boundary faces, `nx_near != nx_far`, STL in `triSurface` instead of `geometry`, missing `file` key, snapping SIGFPE, `r = hypot(y,z)`, monotone contour flattening, jet-inlet/inflow classifier contamination, and string replacements that silently missed.

## Winning route — adopted

`wedge-single-case` passed all `checkMesh` gates:

- 6698 cells, 6 patches, both wedge patches at 2.5°.
- Non-orthogonality OK; max skewness 0.307.
- Min determinant 0.919; zero concave cells.
- Min interpolation weight 0.383; zero low-weight faces.
- Zero low-volume-ratio faces; no failed checks.

What made it work:

1. One radial block only — no `r_split` interface.
2. Solid cap extended to `x = -0.23`, outside the domain.
3. Snappy `snap false`, `level (0 0)` — repatching only.
4. `topoSet` + two `createPatch` passes split `inletAll` into `jet-inlet`, `inflowInlet`, then merged `inflowInlet` + `farField` into `inflow`.
5. `extrudeMesh wedge` route was discarded — it produced all-negative-volume cells.

Scripts: `tools/make_background_wedge_single.py`, plus the inline `topoSet`/`createPatch` dictionaries in the session log. This is the BASE mesh source of record.

@276@

## Dictionary authoring rule (hard)
Do not hand-write OpenFOAM dictionaries from memory. Copy a complete, known-good dictionary from an official tutorial or the accepted case, then change only specific values with `foamDictionary` or verified targeted edits. If two parser errors come from generated dictionaries in the same phase, stop patching and switch to copying tutorial dictionaries wholesale before continuing.


## Parallel execution rule

- Default execution is serial: `foamRun -case <case> -solver <solver>`.
- When parallel is justified, use **only** `foamRun -parallel` with `mpirun -np N`, plus `system/decomposeParDict` and `reconstructPar` after the run. Do not introduce a different solver launch style.
- Choose `N` from cell count, then verify with a 100-iteration wall-clock benchmark:
  - `< ~50k cells`: stay serial (`N=1`).
  - `~50k-200k cells`: try `N=4`.
  - `> ~200k cells`: try `N=8`.
  - If `N` does not beat serial wall-clock per iteration, drop to a lower `N`; do not assume more cores are better.
- This is why the current 6,698-cell BASE remains serial. An 8-way split would leave ~837 cells/core and likely lose to one core.
- Never switch a live case mid-run. Stop cleanly, set `startFrom latestTime`, decompose the latest time, and restart.


### Amendment — minimum core count
From the next run onward, never launch a serial OpenFOAM case. Minimum `N=2` MPI ranks with `foamRun -parallel`, even for small meshes. Serial (`N=1`) is retired as a default and is only acceptable for one-off debugging if explicitly approved. Cell-count guidance: `<50k -> N=2`, `50k-200k -> N=4`, `>200k -> N=8`, with a 100-iteration benchmark and reduction to a lower rank count if it loses to the 2-core baseline. The currently running BASE is left serial; this rule applies to all subsequent cases and restarts.


### foamDictionary caveat
`foamDictionary -entry a.b.c` does not reliably traverse nested dictionaries; it can match or append a literal top-level key containing dots. Do not use it for nested BC edits. Use in-place targeted edits that operate inside the real `boundaryField.<patch>` block, or copy a complete known-good file and verify the actual block afterwards.

## Current production route — exit-plane wedge

The nozzle-resolved/snappy/wall-function route above is **retired for production**. It remains archived evidence for why the scope changed. The current BASE is the exit-plane C0 wedge built from official OF13 `axisymmetricJet` mesh dictionaries and official steady `fluid` solver dictionaries. See:

- `../07_execution_plan.md` v5
- `exitplane_runs/phase1_build.sh`
- `exitplane_runs/phase2_smoke.sh`

Rules that still apply: template-first edits, no hand-written dictionaries from memory, assert every replacement, check actual files after edits, minimum 2 MPI ranks, and no physical validation claim.

The retired route failed at solver level through Sutherland + `omegaWallFunction`, missing `fvConstraints`, wall-function pressure/flux blow-up, and finally a realization that the facility-faithful scope was unnecessary for the stated QoI. Do not resume it unless explicitly requested.

### Skill invocation rule
Do not invoke any superpowers skill unless the user explicitly prompts it. No proactive skill calls, even if a skill looks relevant. The user will prompt when a superpower is necessary. Keep overhead low and act directly otherwise.
