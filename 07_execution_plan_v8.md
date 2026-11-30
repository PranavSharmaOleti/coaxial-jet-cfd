# Coaxial jet CFD — Execution Plan v8 (configuration comparison)

Status: **plan of record**. Supersedes v7 for execution sequencing. v7 remains the solver/tutorial audit and numerical basis.

## 0. Intent

The project now compares a small set of separately built configurations on the same mesh, solver, numerics, and rank count:

1. an ideally expanded baseline at the supplied SMC017 C0 conditions;
2. a moderately underexpanded case;
3. optionally, a strongly underexpanded case;
4. later, an MHD-inspired actuated case built on the selected underexpanded baseline.

The goal is a defensible comparison of jet structure and mixing-relevant metrics. This is **numerical verification**, not physical validation.

## 1. Non-negotiables

- OpenFOAM Foundation v13.
- Solver: `foamRun -solver shockFluid`.
- Turbulence: RAS `kOmegaSST`.
- Thermo: `hePsiThermo`, `perfectGas`, `hConst`, `sensibleInternalEnergy`.
- Mesh: exit-plane axisymmetric 5° wedge, x = 0 to 2.032 m, rA = 0.03935 m, rB = 1.524 m.
- Every solver run uses exactly **8 MPI ranks** with `--map-by :OVERSUBSCRIBE`.
- All dictionary edits use copy-and-assert.
- Supplied SMC017 values are not replaced by paper Table I.
- Ambient pressure is **99,280 Pa**, not 101,325 Pa.
- Report states: verified numerically, not validated physically.

## 2. Configuration matrix

| Config | Case directory | jet-inlet p | pₑ/p∞ | p₀ derived | NPR | jet omega | jet mass flow target | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `BASE_IDEAL` | `cases/SHOCK_SST_8_100k` | 99,280 Pa | 1.00 | 440,803 Pa | 4.44 | 8.06e5 | -0.0333 kg/s | completed; 1.5% imbalance caveat |
| `UND_150` | `cases/UND_150_8` | 150,000 Pa | 1.51 | 666,625 Pa | 6.71 | 1.218e6 | -0.0503 kg/s | completed; correct underexpanded signature; final imbalance 0.725%, last-5% max 1.65% |
| `UND_200` | `cases/UND_200_8` | 200,000 Pa | 2.01 | 888,833 Pa | 8.95 | 1.624e6 | -0.0671 kg/s | completed; best mass balance; strong underexpanded signature |
| `MHD_ACT` | later | selected UND case + source term | — | — | — | — | — | future Phase 2 |

`U = 746.4 m/s`, `T = 521.9 K`, and `k = 334.3` are unchanged in the underexpanded cases. `omega` is scaled with density to preserve the inlet turbulence/viscosity assumption.

## 3. Controlled-variable rule

For `UND_150` and `UND_200`, change only:

- `0/p`: `jet-inlet fixedValue`
- `0/omega`: `jet-inlet fixedValue`

Hold fixed:

- mesh, patches, decomposition;
- solver, thermo, turbulence model;
- `fvSchemes`, `fvSolution`, PIMPLE/maxDeltaT;
- `jet-inlet` U, T, k;
- inflow/farField/outlet BC types and ambient values;
- iteration budget: 100,000 LTS iterations, run label 1.0.

This isolates underexpansion as the only physics change.

## 4. Boundary conditions

| Patch | U | p | T | k/omega |
|---|---|---|---|---|
| `jet-inlet` | fixedValue 746.4 | fixedValue per config | fixedValue 521.9 | fixedValue per config |
| `inflow` | freestreamVelocity 3.41 | freestreamPressure 99,280 | fixedValue 288.9 | fixedValue ambient |
| `farField` | freestreamVelocity 3.41 | freestreamPressure 99,280 | inletOutlet 288.9 | inletOutlet ambient |
| `outlet` | inletOutlet zero | waveTransmissive fieldInf 99,280 | inletOutlet 288.9 | inletOutlet ambient |

Do not change far-field or outlet pressure to fixedValue. Do not switch to a different solver.

## 5. Execution chain

### Gate 0 — build

Use `geometry_audit/shockfluid_runs/phase8_und.sh`:

```bash
bash geometry_audit/shockfluid_runs/phase8_und.sh UND_150_8 150000 1.218e6
```

Optional later:

```bash
bash geometry_audit/shockfluid_runs/phase8_und.sh UND_200_8 200000 1.624e6
```

Assertions must verify:

- source dictionaries are from `SHOCK_SST_8_100k`;
- `numberOfSubdomains 8`;
- `endTime 1`, `deltaT 1e-05`, `writeInterval 0.05`;
- jet-inlet p and omega landed exactly.

### Gate 1 — run

Exactly 8 ranks:

```bash
mpirun -np 8 --map-by :OVERSUBSCRIBE foamRun -parallel -case cases/UND_150_8 -solver shockFluid
```

Accept only if:

- no FOAM fatal, NaN, or inf;
- run reaches label 1.0;
- jet mass flow near target;
- last-5% far-field/outlet swings small;
- last-5% mass imbalance < 0.5%.

### Gate 2 — underexpanded signature

Check:

- p falls immediately after x = 0 from the imposed exit pressure;
- centreline Mach overshoots above 1.63 before first shock;
- shock-cell train is stronger than baseline;
- shock spacing and core length are extracted numerically.

### Gate 3 — comparison

Generate comparison figures:

- centreline Mach/pressure: `BASE_IDEAL` vs `UND_150` vs optional `UND_200`;
- shock-cell locations and spacing;
- plume Mach contour side-by-side;
- mass-balance histories;
- turbulence centreline comparison.

### Gate 4 — reporting

Report each configuration separately. Do not merge cases. Do not describe `UND_150` or `UND_200` as supplied SMC017 conditions.

## 6. Known limitations

- `BASE_IDEAL` did not pass the strict mass-balance gate: final imbalance 1.5%.
- Underexpanded cases use the same numerical framework, so comparisons are sensitivity evidence, not validated physics.
- The exit-plane mesh has no nozzle lip or nozzle exterior; lip pressure dip remains a model artifact.
- `UND_200` may form a Mach disk; use it only as a strong-sensitivity case.
- Mixing enhancement still requires a later actuated-vs-unactuated comparison.

## 7. Stop rule

Stop redesign after the configuration comparison. Judge the result on numerical evidence and clearly stated limitations. Do not add solver complexity unless the comparison itself shows it is necessary.
