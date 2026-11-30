# Coaxial jet CFD — Execution Plan v7 (final, shockFluid route)

Status: **plan of record**. Supersedes v5/v6. Earlier `fluid`-based attempts were abandoned; `07_execution_plan.md` (v5) is retained only as history. No dates or timetable: ordered action chain with gates.

## 0. Scope

C0 single primary jet, no tabs, no secondary stream. Idealised exit-plane axisymmetric 5° wedge: x = 0 at jet exit to x = 2.032 m, jet radius rA = 0.03935 m, outer radius rB = 1.524 m. Supplied SMC017 values only (`08_smc017_lookup.md`). Paper Table I is not substituted. Physical validation is out of scope: the report states **verified numerically, not validated physically**.

## 1. Solver decision

Distribution: OpenFOAM **Foundation v13** (`WM_PROJECT_VERSION=13`).

| Item | Decision | Evidence |
|---|---|---|
| Solver | `foamRun -solver shockFluid` | density-based Kurganov–Tadmor; source `applications/modules/shockFluid/shockFluid.H:28-31` |
| Time integration | `localEuler` LTS pseudo-time | `shockFluid.C:209-219,254`; demonstrated in `tutorials/shockFluid/biconic25-55Run35/system/fvSchemes` |
| Turbulence | RAS `kOmegaSST` | demonstrated with `shockFluid` in `tutorials/shockFluid/diffuserIntake/constant/momentumTransport` |
| Thermo | `hePsiThermo`, `perfectGas`, `hConst`, `sensibleInternalEnergy`, const mu/Pr | `shockFluid.C:190` validates energy variable `"e"`; property pattern from `fluid/angledDuct` |
| Mesh | two-block slab + `extrudeMesh` wedge | `etc/templates/axisymmetricJet` README: meshing only |
| Why not `fluid` | earlier `fluid` attempts crashed in shared `isothermalFluid::correctPressure()`; transonic pressure branch did not stabilise | `fluid.H:68-71`, `isothermalFluid/correctPressure.C:42,100-158` |

## 2. Donor hierarchy

| Purpose | Exact donor | Use |
|---|---|---|
| Mesh | `$FOAM_ETC/templates/axisymmetricJet/system/{blockMeshDict,extrudeMeshDict}` | geometry and patch values only |
| Supersonic numerics | `$FOAM_TUTORIALS/shockFluid/LadenburgJet60psi` | physical jet BC concept only (fixed inlet, ambient/outlet treatment) |
| Supersonic numerics / LTS | `$FOAM_TUTORIALS/shockFluid/biconic25-55Run35/system/{fvSchemes,fvSolution,controlDict}` | `fluxScheme Kurganov`, `localEuler`, PIMPLE `maxCo`, solver type |
| SST with shockFluid | `$FOAM_TUTORIALS/shockFluid/diffuserIntake/system/{fvSchemes,fvSolution}` and `constant/momentumTransport`, `0/{k,omega,nut,alphat}` | numerical scheme patterns and field dimensions |
| Thermo properties | `$FOAM_TUTORIALS/fluid/angledDuct/constant/physicalProperties` | const transport + perfect gas + internal energy |
| Decomposition | `$FOAM_ETC/templates/nonConformalCHT/system/decomposeParDict` | 2 subdomains |
| Function objects | `caseDicts/functions/...` | `residuals`, `MachNo`, `patchFlowRate` |

NACA airfoil tutorials are **not** donors in this route.

## 3. Boundary conditions

| Patch | U | p | T | k/omega/nut/alphat |
|---|---|---|---|---|
| `jet-inlet` | fixedValue (746.4 0 0) | fixedValue 99280 | fixedValue 521.9 | fixedValue inlet values / calculated |
| `inflow` | freestreamVelocity (3.41 0 0) | freestreamPressure 99280 | fixedValue 288.9 | fixedValue ambient |
| `farField` | freestreamVelocity (3.41 0 0) | freestreamPressure 99280 | inletOutlet 288.9 | inletOutlet ambient |
| `outlet` | inletOutlet (0 0 0) | waveTransmissive, fieldInf 99280, gamma 1.4, lInf 2.032 | inletOutlet 288.9 | inletOutlet ambient |

Rationale: supersonic jet inlet fixes full state; subsonic ambient inflow avoids prescribing every characteristic; far-field uses documented complementary mixed pair; downstream outlet is subsonic with non-reflecting pressure.

## 4. Execution and gates

Scripts: `geometry_audit/shockfluid_runs/phase1_build.sh`, `phase2_smoke.sh`, `phase3_full.sh`, `phase4_continue.sh`, `phase5_lts.sh`, `phase7_8rank.sh`. All edits are copy-and-assert. All solver runs use MPI; the final reproducibility run uses exactly 8 ranks via `mpirun -np 8 --map-by :OVERSUBSCRIBE`.

1. Gate 0 — build: `checkMesh` exit 0, max skewness 0.3308, min determinant 0.2287, no failed checks.
2. Gate 1 — smoke: clean completion on 2 ranks, `kOmegaSST` and `Using LTS` active.
3. Gate 2 — development: `maxDeltaT` raised from donor 2e-08 to 1e-06 as LTS time control only; 50,000 iterations (`endTime 0.5` label). Jet crosses the domain; mass imbalance 0.20%; jetInletFlow -0.03330 kg/s; outletFlow +0.42338; farFieldFlow +0.02205.
4. Gate 3 — field audit: p 75.6–127.4 kPa (processor0), 97.8–99.3 kPa (processor1); T 288.9–591.4 K; rho 0.543–1.196; Ux -0.71–797.5 m/s; k max 1.19e4; omega max 5.59e5; nut max 0.61. No NaN, no fatal, no limiter (no `fvConstraints` in this route).

5. Gate 4 — 8-rank reproducibility: `cases/SHOCK_SST_8` was run to the same 0.5 label using exactly 8 MPI ranks. jetInletFlow -0.03330 kg/s; outletFlow +0.42338; farFieldFlow +0.02206; final-sample mass imbalance 0.198%. The 2-rank and 8-rank final samples differ by ~0.002% imbalance, but later review showed the 50k far-field flux still oscillated by ~0.39 kg/s over the last 20% of the run.

6. Gate 5 — extended 100k run: a clean 8-rank run (`cases/SHOCK_SST_8_100k`) was completed to label 1.0. The far-field/outlet oscillations largely settled (last-5% swings 0.0015 / 0.0026 kg/s), but the final imbalance remained **1.5%** (0.0067 kg/s net), above the 0.5% acceptance criterion. No fatal or NaN occurred. Therefore the flow structure is numerically reproducible, but the case is **not fully converged by the mass-balance gate**. It may be reported as verification-grade evidence of jet structure, not as a converged accepted baseline.

Important: with `localEuler`, the `Time` label is not physical time. The reported 0.5 label is 50,000 pseudo-time iterations; do not interpret it as 0.5 s of physical elapsed time.

## 5. QoI extracted

Centreline (r < 0.004 m): inlet Mach 1.627 at x = 0.005 m; peak Mach 1.806 at x = 0.076 m; supersonic core to x ≈ 1.05 m; centreline Mach 0.59 at x = 1.5 m and 0.44 at x = 2.0 m.

## 6. Acceptance and caveats

- Mass imbalance 0.20% is below the 0.5% criterion; jet mass flux matches the supplied-value expectation.
- Scaled residuals at final iteration: Ux 6.4e-07, Uy 1.07e-04, Uz 7.2e-05, e 7.3e-07, k 2.3e-07, omega 1.3e-07. Uy/Uz have not reached 1e-05. This is a **documented exception**: LTS residual plateau with stable fluxes and QoI; do not claim full convergence.
- Turbulence fields remain elevated (nut max 0.6); this is an unresolved numerical quality issue.
- 80,000 is a maximum iteration cap from older plans, not a target; this route uses 50,000 LTS iterations.
- No physical validation; no GCI; report must say verified numerically, not validated physically.

## 7. Stop rule

If further work is requested, start from this stable case and make one justified change at a time. Do not resume `fluid` or NACA-based dictionaries. Do not treat the Fluent 65,000-iteration residual fluctuation reference as proof that our residual level is acceptable or that an unconverged result is validated.
