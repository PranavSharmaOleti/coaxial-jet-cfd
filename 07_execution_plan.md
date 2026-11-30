# Coaxial jet CFD — Execution Plan v5

Status: **plan of record**. This supersedes v4 and the Approach 1 nozzle-resolved route. v4 is archived as `07_execution_plan_v4_archived.md`. No dates or timetable: ordered action chain with gates.

## 0. Scope change — reason

The v4 BASE was defined as a nozzle-resolved, facility-faithful wedge with `nozzle-wall`, snappy STL cutting, and wall functions. That was a scope error under the actual constraint: solo operator, short wall-clock budget, physical validation out, and a QoI focused on the supersonic jet core/shock structure.

**New BASE:** idealised **exit-plane** axisymmetric C0 jet. The nozzle interior is removed. The primary jet enters at the nozzle exit plane with the supplied SMC017 values. Far field, outlet, and wedge patches are the only boundary types.

## 1. Target case

- C0: single primary jet, no tabs, no secondary stream.
- Axisymmetric 5° wedge (`±2.5°`) built with the official OF13 `axisymmetricJet` template pattern: `blockMesh` two radial blocks + `extrudeMesh` wedge.
- Domain: x = 0 at jet exit plane to x = 2.032 m outlet; outer radius rB = 1.524 m; jet radius rA = 0.03935 m, taken from the supplied PhD `jet-inlet` patch radius.
- No `nozzle-wall`, no snappy STL, no wall functions, no `kqRWallFunction`/`omegaWallFunction`/`nutkWallFunction`.
- Physics: supplied SMC017 values only. Paper Table I is not substituted. Physical validation remains out of scope.
- BASE = long steady `foamRun -solver fluid`; TRANS = short separate `shockFluid` investigation.

## 2. Official template provenance

| Item | Official source | Use |
|---|---|---|
| Two-block slab + wedge extrusion | `etc/templates/axisymmetricJet/system/blockMeshDict`, `extrudeMeshDict` | Mesh pattern copied; only geometry values and patch names changed |
| Steady compressible solver controls | `tutorials/fluid/aerofoilNACA0012Steady/system/{controlDict,fvSchemes,fvSolution,fvConstraints,functions}` | Copied; solver already `fluid`, `steadyState`, Sutherland avoided |
| Thermo/turbulence | `tutorials/fluid/aerofoilNACA0012Steady/constant/{physicalProperties,momentumTransport}` | `hePsiThermo`, `const` transport, `kOmegaSST`; avoids the Sutherland/omega-wall FPE seen in the nozzle route |
| Field dimensions/BC patterns | same tutorial `0/{p,T,U,k,omega,nut,alphat}` | Keep official dimensions; replace only boundaryField blocks |
| Function objects | official `caseDicts/functions/surfaceFieldValue/patchFlowRate`, `MachNo`, `residuals` | Mass flux and Mach/residual monitoring |
| Parallel decomposition | `etc/templates/nonConformalCHT/system/decomposeParDict` | Copy once, set `numberOfSubdomains 2` |

Rule remains hard: copy known-good files, then use targeted edits with assertions. Do not hand-write dictionaries from memory.

## 3. Gate 0 data — closed

All supplied files and checksums are in `08_smc017_lookup.md`. Key values:

- SST k-ω, RANS, NPR 4.44, Mj 1.63.
- p∞ = 99,280 Pa; Tt,jet = 799.4 K; Tstatic,jet = 521.9 K; T∞ = 288.9 K.
- Jet U = 746.4 m/s; far-field U = 3.41 m/s.
- Turbulence: I = 2% at jet and far field/outlet; viscosity ratio 10.
- Derived: jet k = 334.3, omega = 8.06e5; far field/outlet k = 6.965e-3, omega = 46.5.
- D conflict (50.8 vs 56.6 mm) is unresolved in the supplied CAD; exit-plane radius is taken from the supplied jet patch, not from paper Dp.

Gate 0 is closed. Configuration is C0, no tabs, no second stream.

## 4. Mesh

Built by `geometry_audit/exitplane_runs/phase1_build.sh`:

1. Copy official `blockMeshDict` and `extrudeMeshDict`.
2. Set `length 2.032`, `rA 0.03935`, `rB 1.524`, `lengthCells 200`, `rAcells 12`, `rBcells 48`.
3. Split patches into `jet-inlet`, `inflow`, `farField`, `outlet`, `front`, `back`.
4. Set extrude wedge angle to 5°.
5. Run `blockMesh`, `extrudeMesh`, `checkMesh -allGeometry -allTopology -meshQuality -nonOrthThreshold 70 -skewThreshold 4`.

Acceptance gates: all required patches present; both wedge patches at 2.5°; zero negative/zero-volume cells; zero underdetermined, concave, low-weight and low-volume-ratio faces; no failed checks. No GCI; mesh independence is descoped to resolution adequacy.

## 5. Case matrix

| Case | Solver / ddt | Mesh | Change from BASE |
|---|---|---|---|
| `BASE` | `fluid`, `steadyState` | exit-plane wedge M2, jet I = 2% | reference |
| `M1`, `M3` | `fluid`, `steadyState` | coarser/finer radial-axial counts | resolution adequacy only |
| `DOM` | `fluid`, `steadyState` | longer outlet / outer radius | domain sensitivity |
| `SCH` | `fluid`, `steadyState` | M2, alternate convective scheme | numerical sensitivity |
| `TURB` | `fluid`, `steadyState` | M2, jet I = 5% | inlet-turbulence sensitivity |
| `TRANS` | `shockFluid`, Euler/localEulerDdt | M2 | short separate unsteady record |

All future solver runs use **at least 2 MPI ranks** (`foamRun -parallel`), per the rule in `geometry_audit/PLAYBOOK.md`.

## 6. BASE solver and BCs

- `controlDict`: `solver fluid`, `startFrom startTime`, `startTime 0`, `stopAt endTime`, `endTime 80000` safety cap, `deltaT 1`, `writeControl timeStep`, `writeInterval 5000`.
- `physicalProperties`: official steady `hePsiThermo`, `pureMixture`, `transport const`, `hConst`, `perfectGas`, `sensibleEnthalpy`; Cp 1005, mu 1.82e-5, Pr 0.71, molWeight 28.9. Sutherland is reserved for TRANS.
- `momentumTransport`: `simulationType RAS`, `model kOmegaSST`, `turbulence on`.
- `fvSchemes`, `fvSolution`, `fvConstraints`: copied from the official steady tutorial. Keep `limitPressure` and `limitTemperature`.
- Stop rule: residuals < 1e-5 or documented exception with stable monitors; mass imbalance < 0.5%; QoI drift < 1% over final 500 iterations; cap 80,000.

Field BCs:

| Patch | U | p | T | k | omega | nut / alphat |
|---|---|---|---|---|---|---|
| `jet-inlet` | fixedValue (746.4 0 0) | fixedValue 99280 | fixedValue 521.9 | fixedValue 334.3 | fixedValue 8.06e5 | calculated |
| `inflow` | fixedValue (3.41 0 0) | fixedValue 99280 | fixedValue 288.9 | fixedValue 6.965e-3 | fixedValue 46.5 | calculated |
| `farField` | inletOutlet, inletValue (3.41 0 0) | fixedValue 99280 | inletOutlet 288.9 | inletOutlet 6.965e-3 | inletOutlet 46.5 | calculated |
| `outlet` | inletOutlet, inletValue (0 0 0) | fixedValue 99280 | inletOutlet 288.9 | inletOutlet 6.965e-3 | inletOutlet 46.5 | calculated |
| wedge `front`/`back` | setConstraintTypes | setConstraintTypes | setConstraintTypes | setConstraintTypes | setConstraintTypes | setConstraintTypes |

Rationale: `jet-inlet` is supersonic (all characteristics enter), so `U`, `p`, and `T` are all fixed to set the thermodynamic state. A smoke test with `fixedFluxPressure` let inlet pressure float to 19–83 kPa and halved the jet mass flux; that BC is rejected for this case. `waveTransmissive` is invalid with `steadyState` and is not used in steady BASE.

## 7. Post-processing and acceptance

One chain; no atlas until BASE is frozen.

- Function objects: `MachNo`, `residuals`, `patchFlowRate` on `jet-inlet`, `inflow`, `outlet`, `farField`.
- Modules: A centreline (M, p, Ux, core length); B radial profiles; C shock structure; G integrated mass/momentum/energy balance.
- Definitions: core length = first centreline Mach < 1 crossing; shock spacing = centreline pressure or density-gradient peak spacing with visual check; profile difference = L2 norm on common grid.
- Deferred: passive scalar, Lambda-2, spectral analysis, animations, detailed turbulence module.
- Report states: **verified numerically, not validated physically**.

## 8. Immediate action chain

1. `bash geometry_audit/exitplane_runs/phase1_build.sh` — build mesh and verify gates.
2. `bash geometry_audit/exitplane_runs/phase2_smoke.sh` — 100 iterations on 2 cores; confirm flux, U/T ranges, no fatal.
3. Launch full BASE on 2 cores; monitor residuals and flux until stop rule; freeze.
4. Run four analysis modules; write consolidated report.

## 9. Provenance and non-negotiables

- Source-of-truth: this file, `08_smc017_lookup.md`, `geometry_audit/PLAYBOOK.md`.
- No hand-written dictionaries; official templates only, targeted edits with assertions.
- No nozzle-wall/wall-function route in production; Approach 1 files are archived evidence only.
- Minimum 2 MPI ranks for every solver run.
- Never substitute paper conditions for SMC017; never call Fluent agreement validation.
- Any change to mesh, solver, physics, BCs, or schemes triggers reassessment of verification.

## Execution note — exit-plane smoke accepted

- Exit-plane mesh passed `checkMesh`: `jet-inlet` r ≈ 0.0393 m, wedge patches at ±2.5°, no failed checks.
- 100-iteration 2-core smoke completed with no fatal/NaN.
- `p fixedValue` on `jet-inlet`/`inflow` replaced rejected `fixedFluxPressure`; jet flux recovered to ≈ −0.036 kg/s and mass imbalance was 0.37% < 0.5%.
- Smoke is a startup gate only. `outletFlow`/`farFieldFlow` signs and active `limitPressure` must be checked at ≈1000 iterations before treating the run as converged.
- Full BASE execution: `geometry_audit/exitplane_runs/phase3_full.sh`; monitoring: `geometry_audit/exitplane_runs/monitor.sh`.

@690@/