# Exit-plane wedge BASE — design

## Intent

Replace the retired nozzle-resolved facility copy with the smallest defensible C0 case that still answers the QoI: shock structure and supersonic core length. The nozzle interior is removed; the jet enters at an equivalent exit plane with the supplied SMC017 values.

## Why this design

- The nozzle-resolved route consumed the entire budget on STL/profile/wall-function failure modes before reaching a physically credible solution.
- Validation is out of scope. No result from a nozzle-interior copy can be validated without experimental/CFD reference.
- The paper and PhD data support the jet state; they do not require reproducing the convergent-divergent wall geometry for the downstream core/shock question.
- Official OF13 `axisymmetricJet` and `aerofoilNACA0012Steady` templates supply the mesh and steady solver patterns, satisfying the template-first rule.

## Design

- Mesh: two-block slab + `extrudeMesh` wedge, 5° sector.
  - x: 0 to 2.032 m; jet radius rA = 0.03935 m; outer radius rB = 1.524 m.
  - Patches: `jet-inlet`, `inflow`, `farField`, `outlet`, plus wedge `front`/`back` handled by `setConstraintTypes`.
- Solver: `foamRun -solver fluid`, `steadyState`, RAS `kOmegaSST`, official `const` transport and `fvConstraints`.
- BCs:
  - `jet-inlet`/`inflow`: U, p, T all fixedValue (supersonic inlet sets full state); `fixedFluxPressure` rejected after smoke showed inlet pressure collapse;
  - `farField`/`outlet`: p fixedValue 99280 Pa, turbulence/other fields `inletOutlet` with ambient values;
  - wedge patches via official `caseDicts/setConstraintTypes`.
- Physics values: SMC017 only, from `08_smc017_lookup.md`.
- Execution: minimum 2 MPI ranks; smoke before full run; stop rule from `07_execution_plan.md` v5.

## Non-goals

- No nozzle-wall, wall functions, y⁺ gate, snappy STL, or IGES profile work in production.
- No GCI; resolution adequacy only.
- No physical validation claim; report says verified numerically, not validated physically.
- No plasma, tabs, secondary stream, passive scalar, or atlas.

## Files

- `../07_execution_plan.md` v5 — plan of record.
- `exitplane_runs/phase1_build.sh` — template-first case/mesh build.
- `exitplane_runs/phase2_smoke.sh` — 100-iteration 2-core smoke.
- `../08_smc017_lookup.md` §10 — current interpretation.

@704@