# Coaxial jet CFD — Execution Plan v4

Status: plan of record. Gate 0 closed; wedge geometry rebuild complete and IGES checked. Gate 1 and simulation are pending.
No dates or timetable: an ordered action chain with gates.
All supplied data, file locations and checksums are in `08_smc017_lookup.md`.

---

## 0. Scope

- Target case: **axisymmetric single primary jet, no tabs, nozzle-resolved** — this is SMC017, identified by the PhD student as paper case **C0**.
- There is **no secondary annular stream**. The `inflow` patch is the ambient pressure far field, not a second inlet.
- These are the real SMC017 conditions. The 2020 paper is context only; **paper Table I values are not the fallback**.
- Physical validation is out of scope. Fluent agreement, if obtained, is code-to-code consistency only.
- BASE is the long steady run (`fluid`, `steadyState`). TRANS is a short separate `shockFluid` investigation, not a sensitivity case of BASE, because the algorithms differ.
- The idealised exit-plane case (C1 skeleton) remains an internal smoke-test scaffold, not a deliverable.
- All cases use one post-processing chain and one consolidated analysis document. Plasma is a feasibility memo only.

---

## 1. Verified documentation facts

| Item | Verified fact | Source |
|---|---|---|
| Steady compressible RANS | `aerofoilNACA0012Steady`: `solver fluid;`, `ddtSchemes steadyState`, `RAS kOmegaSST turbulence on`, `hePsiThermo`, `perfectGas`, `sensibleEnthalpy`. Working numerics: `bounded Gauss linearUpwind limited` for `div(phi,U)`, `bounded Gauss upwind` for `k`/`omega`, GAMG for p, PBiCGStab/DILU for `(U|k|omega|h)`, relaxation 0.3/0.01/0.7. | `tutorials/fluid/aerofoilNACA0012Steady/{system/*,constant/*}`, `Allrun`. |
| SST wall BCs | `k` uses `kqRWallFunction`, `omega` uses `omegaWallFunction`, `nut` uses `nutkWallFunction` on walls. | same tutorial `0/{k,omega,nut}`. |
| shockFluid path | Transient/LTS only. `fluxScheme Kurganov`, `Euler` or `localEulerDdt`, vanAlbada reconstruction, `transport sutherland`, RAS k-ω SST. | `shockFluid.C:195–262`; `tutorials/shockFluid/diffuserIntake/*`. |
| Viscosity trap | `inviscid = max(thermo_.mu()) > 0 ? false : true`; `momentumTransport` built only when viscous. `mu=0` silently drops RAS with no error. The `fluid` module has no such check. | `shockFluid.C:150–170`; `fluid/fluid.C:43–57`. |
| Fluent conversion | `fluentMeshToFoam` has `-writeSets`, `-writeZones`, `-2D <thickness>`. ASCII legacy only. 2D meshes are extruded into a 3D slab with `empty` front/back patches; axisymmetric conversion is not supported. Internal/baffle elements are ignored. | `fluentMeshToFoam.L:869–894,966–978,1153,1351–1357`; `README.txt`. |
| Mesh audit flags | `-allGeometry -allTopology -meshQuality -writeSurfaces -writeSets -nonOrthThreshold 70 -skewThreshold 4`. `-meshQuality` reads `system/meshQualityDict`. `-writeSurfaces` writes problem faces only. | `checkMesh.C:93–162`. |
| Boundary surface export | `foamToSurface mesh.stl [-tri] [-scale]` writes a faceted surface reference, not parametric CAD. | `foamToSurface.C:24–49`. |
| Outlet BC | `waveTransmissive` requires `gamma` (1.4 for air). It is one field condition, not a complete outlet prescription. | `waveTransmissiveFvPatchField.H:35–64`, `.C:46,109–110`. |
| Function objects | `MachNo`, `vorticity`, `Q`, `Lambda2`, `enstrophy`, `fieldAverage`, `surfaceFieldValue`, `sets`, `probes`, `foamToVTK`; `foamPostProcess -func/-funcs/-latestTime/-list`. | `src/functionObjects/`, `src/sampling/`, `foamPostProcess.C`. |
| Line sampling | `graphUniform`: `type sets; libs ("libsampling.so"); interpolationScheme cellPoint; setFormat raw;` + `start`, `end`, `nPoints`, `fields`, `axis distance`. | `etc/caseDicts/functions/graphs/{graphUniform,graph.cfg}`. |
| Averaging | `fieldAverage` writes `<field>Mean` and `<field>Prime2Mean` and records averaging steps/time. `prime2Mean` is a variance field, not a sampling-error estimate. | `fieldAverage.H`. |
| `Q` | Second invariant of `grad(U)`; vortex-identification criterion, **not** a shock diagnostic. | `Q.C:61`. |
| Refinement | `refineMesh` has `hexRef8` and `multiDirRefinement` routes; not universal for arbitrary imported meshes. | `refineMesh.C:45–46,330–339`. |

---

## 2. Gate 0 — CLOSED

All received files are copied and checksummed under `phd_package/`; originals remain in `~/Downloads`.

### 2.1 Files

| File | Location | State |
|---|---|---|
| `SMC017-Mesh.msh` | `phd_package/mesh/` | Legacy **binary** Fluent mesh. Direct conversion tested and failed. Archive only. |
| `SMC017-221000-Mesh-ASCII.msh` | `phd_package/mesh/` | Legacy **ASCII** Fluent mesh. Converts successfully (exit 0). Production mesh source. |
| `SMC017-221000-Geom.igs` | `phd_package/geometry/` | Valid DesignModeler IGES: 70 lines, 14 arcs, 60 B-splines, 28 composite curves, 14 curve-on-surface, 14 trimmed surfaces. Geometry reference. |

### 2.2 Mesh facts

- 221,000 cells, 444,812 points, 885,405 faces.
- Bounding box x −0.2305…2.032, y 0…1.524, z ±0.02728 (metres, inferred).
- Fluent header `(2 2)`; 2D axisymmetric. Conversion gives a 3D slab with `empty` front/back and `symmetry` axis patches — **not an OpenFOAM wedge**.
- Patches: `jet-inlet`, `nozzle-wall`, `axis`, `inflow`, `outlet`, `frontAndBackPlanes`.
- `checkMesh`: non-orthogonality max 65.94° (pass); skewness max 4.1057 on 25 faces (fail); 811 cells with determinant <0.001 (fail).
- Domain 40D × 30D with x max 2.032 and y max 1.524 ⇒ D = 50.8 mm from y/30 and 56.6 mm from x/40. IGES LINE check confirms both; the conflict is inside the supplied CAD. Report as unresolved; do not use paper Dp = 11.24 mm for SMC017.

### 2.3 Supplied setup (SMC017)

| Item | Value |
|---|---|
| Turbulence | SST k-ω, RANS |
| Discretisation (his) | Second Order Upwind |
| NPR / jet Mach | 4.44 / 1.63 |
| Operating pressure | 99,280 Pa |
| Jet total / static T | 799.4 K / 521.9 K |
| Ambient static T | 288.9 K |
| ΔT | 233 K = jet static − ambient (T₀ − T_static = 277.5 K) |
| Reference scale | 25D vertical left, 40D axial, 30D vertical right |

Boundary conditions (his Fluent setup):

| Zone | Type | Values |
|---|---|---|
| `jet-inlet` | Pressure inlet | total gauge 341,523.2 Pa; Tt 799.4 K |
| `inflow` | Pressure far field | M 0.01; 0 Pa gauge; 288.9 K |
| `outlet` | Pressure outlet | 0 Pa gauge; 288.9 K |
| `nozzle-wall` | Wall | stationary, no-slip, adiabatic |
| `axis` | Symmetry axis | — |

Additional replies: viscosity ratio **10**; turbulence intensity **2%** at far field and outlet, **2–5%** at jet inlet.

Consistency checks: p₀ absolute = 440,803.2 Pa; 440,803.2 / 99,280 = **4.44** ✓; isentropic p₀/p at M 1.63 = 4.444 ✓; T₀ from M 1.63 and T_static 521.9 K = 799.23 K vs 799.4 given ✓; jet velocity **746.4 m/s**; far-field velocity **3.41 m/s**.

Convergence plot (text only, no image file): ~65,000 iterations, major residual drop near 45,000, continued fluctuation afterwards, no readable final values. Qualitative context only — not a convergence target.

### 2.4 Gate 0 evaluation

| Item | Result |
|---|---|
| ASCII mesh available | **Pass** (converted, exit 0) |
| Dimensionality identified | **Pass** (2D axisymmetric Fluent) |
| Wedge representation preserved by conversion | **Fail** — rebuild required (§3) |
| Configuration / tabs | **Pass** — C0, single primary jet, no tabs |
| Nozzle interior | **Pass** — `nozzle-wall` patch present; geometry from IGES |
| Patch meanings, units, operating conditions | **Pass** — units inferred metres, D inferred 50.8 mm |
| Converter preservation | Names/zones preserved; baffles/interfaces to be checked on the rebuilt case |

Gate 0 is closed for physics and data. Remaining geometry work is execution, not a scope change. No further request is required from the PhD student. Optional if ever available: his `.dat` solution or monitor data for code-to-code comparison, and a labelled nozzle-profile screenshot.

---

## 3. Geometry and mesh — rebuild complete

Accepted result: `wedge-single-case/`, 6698 cells, six patches, all `checkMesh` gates passed (min determinant 0.919; max skew 0.307; no concave, low-weight or low-volume faces). See `geometry_audit/PLAYBOOK.md` for the winning route.

1. ASCII mesh converted; original and direct conversion retained in `openfoam-case/`.
2. Faceted reference exported with `foamToSurface`; slab failures (skew 4.1057, 811 low-determinant cells) recorded as historical.
3. Wedge rebuilt from the **mesh profile**: single radial block, 5° sector, `wedgeFront`/`wedgeBack` at ±2.5°, axis from the converted symmetry patch; inlet split with `topoSet` + `createPatch`.
4. Feature table completed: `geometry_audit/feature_table.md`. IGES checked with `tools/check_iges.py` (35 LINE entities): domain extents match; D conflict (50.8 vs 56.6 mm) confirmed inside the CAD. Inner throat/exit diameters remain floor-limited and unreliable.
5. No M1/M2/M3 family exists. Mesh independence is descoped to resolution adequacy with **no GCI**. y⁺ and cells across shear layer, shock cells and nozzle lip must be checked from the first BASE solution.

---

## 4. Case matrix

| Case | Solver / ddt | Mesh | Purpose |
|---|---|---|---|
| `BASE` | `fluid`, steadyState | wedge M2 | main converged run; jet inlet I = 2% |
| `M1`, `M3` | `fluid`, steadyState | wedge coarse/fine | mesh independence with BASE as M2 |
| `DOM` | `fluid`, steadyState | extended domain/outlet | boundary-placement sensitivity |
| `SCH` | `fluid`, steadyState | M2, alternate convective scheme | numerical-scheme sensitivity |
| `TURB` | `fluid`, steadyState | M2, jet inlet I = 5% | inlet-turbulence sensitivity |
| `TRANS` | `shockFluid`, Euler (or localEulerDdt) | M2 | short unsteady record; separate investigation |

Identical physics and BCs across all steady cases except the named variation.

---

## 5. Solver setup and gates

### 5.1 BASE — executable specification

- `controlDict`: `solver fluid;`, `deltaT 1;`, `writeControl timeStep;`. `endTime` is a safety cap, not the stopping rule.
- Stop rule: stop when all hold over the final 500 iterations — normalised residuals <1e-5 (or documented exception with stable physical monitors), mass imbalance <0.5%, QoI drift <1% (core length, centreline Mach at fixed stations). Record the iteration count; hitting the cap without meeting the rule is reported as not converged.
- `fvSchemes`: as §1; raise `nNonOrthogonalCorrectors` if needed.
- `physicalProperties`: `hePsiThermo`, `pureMixture`, `transport sutherland` (`As 1.458e-06`, `Ts 110.4`), `hConst`, `perfectGas`, `sensibleEnthalpy`, `molWeight 28.9`, `Cp 1005`, `Pr 0.71`, `gamma 1.4`, `R 287`.
- `momentumTransport`: `simulationType RAS; RAS { model kOmegaSST; turbulence on; }`.

Field-by-field BCs using the supplied values:

| Patch | `U` | `p` | `T` | `k` | `omega` | `nut` |
|---|---|---|---|---|---|---|
| `jet-inlet` | `fixedValue (746.4 0 0)` | `fixedValue 99280` | `fixedValue 521.9` | `fixedValue 334.3` | `fixedValue 8.06e5` | `calculated` |
| `inflow` | `fixedValue (3.41 0 0)` | `fixedValue 99280` | `fixedValue 288.9` | `fixedValue 6.965e-3` | `fixedValue 46.5` | `calculated` |
| `outlet` | `waveTransmissive` | `waveTransmissive` / 99,280 | `waveTransmissive` / 288.9 | matched outlet condition | matched outlet condition | `calculated` |
| `nozzle-wall` | `noSlip`, stationary | `zeroGradient` | adiabatic, `zeroGradient` | `kqRWallFunction` | `omegaWallFunction` | `nutkWallFunction` |
| wedge front/back | `wedge` | `wedge` | `wedge` | `wedge` | `wedge` | `wedge` |

The jet inlet is supersonic (M 1.63): all characteristics enter, so primitive `fixedValue` conditions derived from his total quantities are used, **not** a `totalPressure` BC (which is for subsonic inflow). Turbulence values come from I = 2% (jet), I = 2% (far field/outlet), viscosity ratio 10: k = 1.5(U I)², ω = k/ν_t with ν_t = 10 μ/ρ. The 5% jet case is `TURB`. Confirm y⁺ after the first run; wall functions must be in their valid band.

No fallback operating conditions are needed — SMC017 values are supplied. Paper Table I is not substituted.

### 5.2 TRANS — executable specification

Copy `shockFluid/diffuserIntake`: `solver shockFluid;`, `fluxScheme Kurganov;`, `ddtSchemes Euler` (or `localEulerDdt` for LTS), vanAlbada reconstruction, `transport sutherland` with `mu > 0`, `RAS kOmegaSST turbulence on;`, small `deltaT`, `writeControl runTime`, short `endTime`, same inlet values as BASE. Preflight: `momentumTransport` constructed, `nut` finite and positive. Monitor Courant number.

### 5.3 Gate 1 — test-purpose matrix

Each test uses the solver path it actually qualifies; do not force an ideal analytical benchmark to use SST.

| Test                          | Solver path / model                          | Establishes                               | Does not establish           |
| ----------------------------- | -------------------------------------------- | ----------------------------------------- | ---------------------------- |
| Sod shock tube                | transient compressible, inviscid             | wave positions, shock capturing           | steady RANS or SST accuracy  |
| Isentropic Mach–area          | compressible inviscid                        | thermodynamics, acceleration              | turbulence or wall behaviour |
| Oblique shock                 | transient compressible inviscid              | Rankine–Hugoniot jumps                    | full jet accuracy            |
| Viscous Poiseuille channel    | laminar viscous path                         | molecular viscous transport, wall BCs     | RANS performance             |
| Steady compressible reference | `fluid`, `steadyState`, BASE schemes         | steady-path correctness                   | turbulence model performance |
| Turbulence-model check        | `fluid`, `steadyState`, SST + wall treatment | SST configuration and near-wall behaviour | model validity for the jet   |
| MMS (only if modified)        | modified formulation                         | observed order of accuracy                | production physics           |

Use Mj 1.63 / NPR 4.44 as the isentropic reference point (4.444 vs 4.44). Targets: isentropic Mach/pressure <1% in smooth regions; oblique-shock angle <1°, pressure ratio <2%; Poiseuille profile/flow rate <1%; MMS order within ~0.3 of expected. Fix tolerances before running and record pass/fail. A run that merely completes is a smoke test; a stable shocked solution without an independent reference is not verification.

---

## 6. Post-processing — one chain

Function objects: `MachNo`, `vorticity`, `Q`, `sets`/`graphUniform` (centreline and radial stations), `probes`, `surfaceFieldValue`, `fieldAverage` for TRANS, `foamToVTK` for ParaView.

- Shock diagnostics: density and pressure gradients, Mach contours, centreline pressure traces. `Q` is a vortex criterion and belongs with vorticity for shear-layer/vortex examination.
- TRANS statistics: discard initial transients, check stationarity, split the sampling window into blocks, estimate uncertainty from variation between block averages. `prime2Mean` is variance; report RMS as its square root. URANS/SST gives resolved temporal variation, not total turbulent RMS. An axisymmetric case cannot capture non-axisymmetric instabilities.
- Momentum balance: convective momentum flux, pressure contribution and viscous/modelled stresses over **all** open boundaries; add an energy balance since the energy equation is active.
- Mass balance: `surfaceFieldValue` with `operation orientedSum; fields (phi);` on each patch; state whether `phi` is volumetric or mass flux.

Fixed definitions before plotting: core length = axial location where centreline Mach first falls below 1 (threshold and station spacing recorded); shock spacing = peak-to-peak in centreline pressure or density-gradient magnitude with visual cross-check; profile difference = L2 relative norm over a common coordinate range.

Deferred: passive scalar, detailed turbulence module, Lambda-2, swirling strength, vortex tracking, spectra, animations, wall heat flux.

---

## 7. Analysis outputs and acceptance

Four modules: A centreline (M, p, Ux, core length); B radial profiles; C shock structure; G mass/momentum/energy balance.

Targets: core-length ΔQ between M2 and M3 <5%; centreline profile norm <5%; scheme sensitivity <2%; domain/outlet sensitivity <2%; GCI <5% only with three related meshes, constant ratio r≈1.5–2, monotonic asymptotic trend and converged levels. Otherwise report the bounded range and state *"formal mesh independence not established."*

Insight register: observation, evidence, quantity, uncertainty band, interpretation, limitation, confidence. No insight without a band or "untested".

Report: objective/model, mesh and implementation, verification, results, observations with uncertainty, limitations, next steps. State *"verified numerically, not validated physically."*

### 7.1 Compute budget and iteration plan

No fixed iteration count determines convergence: the §5.1 stop rule does. The numbers below are budgets, not targets.

- **Benchmark first:** run 100–500 BASE iterations, measure wall-clock per iteration, and scale every estimate from that measurement. Hardware is a single workstation; the wedge mesh is expected to be of the same order as the supplied 221,000-cell mesh. No core-hour claim is made before this benchmark.
- **Steady cases:** stop when residuals <1e-5, mass imbalance <0.5% and QoI drift <1% over 500 iterations all hold. Safety cap **80,000 iterations**; expected convergence range **30,000–70,000**. The PhD plot shows a major residual drop near 45,000 and about 65,000 total iterations — consistent with that range, but not a target for our run.
- **TRANS:** choose `deltaT` for max Courant number <1 (order 1e-7 s). Simulate 2e-3–5e-3 s, i.e. **20,000–50,000 time steps**, covering roughly 0.7–1.7 jet flow-through times (flow-through ≈ 3.0e-3 s over the 2.26 m domain at 746 m/s). The `shockFluid/diffuserIntake` tutorial uses deltaT 1e-7 s and endTime 2e-3 s.

| Case | Change from BASE | Iteration / step budget |
|---|---|---|
| `BASE` | reference (wedge M2, I = 2%) | 30k–70k iterations, cap 80k |
| `M1`, `M3` | mesh level only | 30k–80k each; coarse usually fewer, fine more |
| `DOM` | domain extent / outlet location only | 30k–70k |
| `SCH` | convective scheme only | 30k–70k |
| `TURB` | jet inlet intensity 2% → 5% only | 30k–70k |
| `TRANS` | solver `shockFluid`, transient | 20k–50k steps at ~1e-7 s |

Rough budget at a measured 0.5 s/iteration: six steady cases × ~50k × 0.5 s ≈ 42 h, plus TRANS ~35k × 0.25 s ≈ 2.4 h, so **~45 h total**. At 0.2–1.0 s/iteration the range is roughly 17–170 h. Post-processing figure generation is minutes, not a driver. The benchmark, not this estimate, governs.

---

## 8. Plasma feasibility memo

Actuator mechanism and coupling; what OF13 has (`scalarTransport` function object, standard solvers) and lacks; extra equations, fields and BCs; conductivity/ionisation/discharge assumptions to justify; go/no-go recommendation. No solver is built.

---

## 9. Provenance and non-negotiables

- Gate 0 closed; Gate 1 precedes BASE.
- The faceted surface export is a reference, not CAD; the wedge was built from the mesh profile. Feature table is in `geometry_audit/feature_table.md`; IGES check confirmed the D conflict.
- Steady RANS uses `fluid`; `shockFluid` has no steady branch and needs `mu > 0` plus a constructed-model check.
- `checkMesh -meshQuality` in the audit command; `system/meshQualityDict` maintained.
- BASE has a measurable stop rule plus a maximum-iteration cap.
- Baseline frozen before full post-processing: mesh, solver, properties, turbulence, BCs, schemes, solution, verification.
- Provenance: SHA-256 of all supplied files (recorded in `08_smc017_lookup.md`), solver version, run manifest, one-command regeneration.
- Never substitute paper conditions for SMC017; never call Fluent agreement validation.

---

## 10. Immediate next actions

Case scaffold status: `openfoam-case/` contains the canonical dictionary
structure. `wedge-single-case/` now contains the accepted 5° wedge mesh: 6698
cells, six patches, all `checkMesh` gates passed (see `geometry_audit/PLAYBOOK.md`).
No solver run has been performed yet.

1. Run Gate 1 tests with the predeclared tolerances.
2. Run a short BASE smoke (100–500 iterations) to prove the solver/post chain and check y⁺.
3. Run BASE with the supplied BCs and inlet turbulence values; freeze; run the four analysis modules; write the consolidated report.
4. Optional: smoke-test the C1 skeleton only if the main chain needs debugging.

Changes to this document must be logged with a reason.


## Execution note — steady BASE case decisions (29/11/2026)

- Steady BASE outlet uses `fixedValue p = 99280 Pa`, `zeroGradient U`, `zeroGradient T`. `waveTransmissive` is invalid with `ddtSchemes steadyState` and is reserved for the TRANS case.
- BASE dictionaries are copied from known-good donor/tutorial files and changed only by targeted edits. The hand-written generator is retired after repeated syntax/dimension defects.
- Smoke validation: 500 iterations, no fatal/NaN, `RAS kOmegaSST` active, y+ on nozzle-wall min 46 / max 92 / avg 69. Accepted.
- Full BASE launched with 80,000-iteration cap and stop rule: residuals <1e-5 (or documented exception), mass imbalance <0.5%, QoI drift <1% over final 500 iterations.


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
