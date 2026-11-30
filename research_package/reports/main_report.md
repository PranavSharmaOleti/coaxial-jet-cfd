# Numerical Investigation of Supersonic Exit-Plane Jets: Configuration, Verification, and Underexpansion Comparison

**Project:** Coaxial jet CFD / SMC017-derived supersonic jet  
**Solver:** OpenFOAM Foundation v13, `shockFluid` density-based compressible solver  
**Turbulence:** SST k-omega RANS  
**Execution:** All final solver runs used exactly 8 MPI ranks  
**Verification status:** verified numerically, not validated physically  

---

## 1. Scope and objective

The objective of this work is to establish a reproducible OpenFOAM model of a supersonic jet using the supplied SMC017-derived operating data, then use that model to compare an ideally expanded baseline with two derived underexpanded configurations. The exit-plane mesh begins at the nozzle exit. It does not include the nozzle interior or nozzle wall.

The supplied SMC017 case is nominally ideally expanded at NPR 4.44 and jet Mach 1.63 because the jet static pressure equals the ambient operating pressure. Therefore:

- `BASE_IDEAL` is the supplied-condition reference;
- `UND_150` and `UND_200` are derived sensitivity cases with elevated jet exit static pressure;
- no paper Table I condition was substituted for the supplied values.

The final comparison demonstrates the numerical effect of underexpansion on Mach overshoot, shock-cell structure, and supersonic core length. It is not a physical validation and is not a claim of full convergence.

---

## 2. Supplied data and derived values

### 2.1 Supplied SMC017 inputs

| Item | Value |
|---|---|
| Turbulence model | SST k-omega |
| Approach | RANS, steady intent |
| NPR | 4.44 |
| Jet Mach Mj | 1.63 |
| Operating pressure | 99,280 Pa |
| Jet total temperature | 799.4 K |
| Jet static temperature | 521.9 K |
| Ambient static temperature | 288.9 K |
| Jet velocity | 746.4 m/s |
| Far-field velocity | 3.41 m/s |
| Gamma | 1.4 |
| R | 287 J/kg K |
| Cp | 1005 J/kg K |
| Turbulence intensity | 2% jet and ambient |
| Viscosity ratio | 10 |

### 2.2 Derived baseline turbulence values

| Quantity | Jet | Ambient |
|---|---:|---:|
| k [m2/s2] | 334.3 | 6.965e-3 |
| omega [1/s] | 8.06e5 | 46.5 |

### 2.3 Derived p0 check

The supplied pressure-inlet total gauge pressure, 341,523.2 Pa, plus operating pressure gives:

p0 = 341,523.2 + 99,280 = 440,803 Pa

NPR = 440,803 / 99,280 = 4.44

The isentropic pressure ratio at M = 1.63 is 4.444, confirming that the supplied jet is ideally expanded at the exit plane.

---

## 3. Tutorial provenance

No production dictionary was hand-written from memory. Every case file was copied from an official OpenFOAM template or tutorial and modified only by targeted, asserted edits.

| Purpose | Official source | What was used |
|---|---|---|
| Mesh generation | `$FOAM_ETC/templates/axisymmetricJet` | `blockMeshDict` and `extrudeMeshDict` structure only |
| Supersonic jet BC concept | `$FOAM_TUTORIALS/shockFluid/LadenburgJet60psi` | fixed jet inlet state; ambient/outlet treatment concept |
| LTS and shock-capturing controls | `$FOAM_TUTORIALS/shockFluid/biconic25-55Run35` | `localEuler`, PIMPLE `maxCo`, density solver pattern |
| SST with density-based solver | `$FOAM_TUTORIALS/shockFluid/diffuserIntake` | `kOmegaSST`, flux/scheme patterns, field structure |
| Thermophysical properties | `$FOAM_TUTORIALS/fluid/angledDuct` | `hePsiThermo`, `perfectGas`, `hConst`, `sensibleInternalEnergy` |
| Decomposition | `$FOAM_ETC/templates/nonConformalCHT/system/decomposeParDict` | decomposition template, changed to 8 subdomains |
| Function objects | `caseDicts/functions/...` | `residuals`, `MachNo`, `patchFlowRate` |

The NACA airfoil tutorials were not used in the final route. The earlier pressure-based `fluid` route was abandoned after repeated limiter saturation and pressure-correction crashes. The installed `mhdFoam` is a legacy incompressible laminar conducting-fluid solver and was not used for the supersonic jet.

---

## 4. Case structure

Each production case has the following structure:

```text
cases/<CASE>/
  0/
    U  p  T  k  omega  nut  alphat
  constant/
    physicalProperties
    momentumTransport
    polyMesh/
  system/
    blockMeshDict
    extrudeMeshDict
    meshQualityDict
    controlDict
    fvSchemes
    fvSolution
    functions
    decomposeParDict
  processor0 ... processor7/
  postProcessing/
  log.*
```

### 4.1 Field files

- `U`: velocity, vector
- `p`: static pressure
- `T`: static temperature
- `k`: turbulent kinetic energy
- `omega`: specific dissipation rate
- `nut`: turbulent kinematic viscosity
- `alphat`: turbulent thermal diffusivity

### 4.2 Thermophysical model

```text
hePsiThermo
perfectGas
hConst
sensibleInternalEnergy
```

This was chosen because `shockFluid` validates the energy variable as internal energy `e`, not enthalpy `h`.

### 4.3 Transport properties

| Property | Value |
|---|---:|
| Cp | 1005 J/kg K |
| mu | 1.82e-05 Pa s |
| Pr | 0.71 |
| molWeight | 28.9 |

---

## 5. Mesh definition

The production mesh is an idealised exit-plane axisymmetric wedge.

| Item | Value |
|---|---|
| Geometry source | axisymmetricJet template pattern |
| Axial extent | x = 0 to 2.032 m |
| Jet radius rA | 0.03935 m |
| Outer radius rB | 1.524 m |
| Wedge angle | 5 degrees |
| Axial cells | 200 |
| Inner radial block | 12 cells |
| Outer radial block | 48 cells |
| Total cells | 12,000 |

Patches:

- `jet-inlet`
- `inflow`
- `farField`
- `outlet`
- `front` / `back` wedge patches
- `defaultFaces` empty patch

Mesh quality:

- `checkMesh` passed
- max skewness ≈ 0.3308
- minimum determinant ≈ 0.2287
- no concave cells
- no failed topology or geometry checks

The mesh has uniform axial spacing, dx ≈ 0.01016 m. There is no axial grading jump near x = 0.75 m.

---

## 6. Solver and numerical settings

| Item | Value |
|---|---|
| Solver | `foamRun -solver shockFluid` |
| Flux scheme | Kurganov |
| Ddt scheme | `localEuler` |
| Turbulence | RAS `kOmegaSST`, turbulence on |
| maxCo | 0.5 |
| maxDeltaT | 1e-06 |
| controlDict deltaT | 1e-05 run-time label |
| endTime | 1 |
| writeInterval | 0.05 |
| writeFormat | ascii |
| Total iterations | 100,000 LTS iterations |
| MPI ranks | 8 |

Important: with `localEuler`, the `Time` value is a run label, not physical elapsed time.

---

## 7. Boundary conditions

| Patch | U | p | T | k / omega |
|---|---|---|---|---|
| `jet-inlet` | fixedValue `(746.4 0 0)` | configuration-dependent fixedValue | fixedValue `521.9` | configuration-dependent fixedValue |
| `inflow` | freestreamVelocity `(3.41 0 0)` | freestreamPressure 99,280 | fixedValue 288.9 | fixedValue ambient |
| `farField` | freestreamVelocity `(3.41 0 0)` | freestreamPressure 99,280 | inletOutlet 288.9 | inletOutlet ambient |
| `outlet` | inletOutlet zero | waveTransmissive, fieldInf 99,280 | inletOutlet 288.9 | inletOutlet ambient |
| wedge patches | setConstraintTypes | setConstraintTypes | setConstraintTypes | setConstraintTypes |

The outlet uses a non-reflecting pressure treatment. The far field and inflow use the freestream pressure/velocity pair. The jet inlet is fully prescribed because the jet exit is supersonic.

---

## 8. Configurations

| Config | Directory | jet p [Pa] | pe/p∞ | p0 [Pa] | NPR | jet omega | jet flow target |
|---|---|---:|---:|---:|---:|---:|---:|
| `BASE_IDEAL` | `cases/SHOCK_SST_8_100k` | 99,280 | 1.00 | 440,803 | 4.44 | 8.06e5 | -0.0333 kg/s |
| `UND_150` | `cases/UND_150_8` | 150,000 | 1.51 | 666,625 | 6.71 | 1.218e6 | -0.0503 kg/s |
| `UND_200` | `cases/UND_200_8` | 200,000 | 2.01 | 888,833 | 8.95 | 1.624e6 | -0.0671 kg/s |

In all cases:

- U = 746.4 m/s
- T = 521.9 K
- k = 334.3
- ambient p = 99,280 Pa

For underexpanded cases, omega is scaled with the jet density ratio so that the inlet turbulence/viscosity assumption remains consistent.

---

## 9. Simulation runs and gate record

### 9.1 Earlier method-development runs

| Run | Purpose | Outcome |
|---|---|---|
| `fluid`, steadyState | initial pressure-based BASE | rejected; pressure limiter saturation, Uy residual flat |
| relaxation test | lower p/rho relaxation | rejected; limiter still active |
| upwind test | first-order convection | rejected; limiter still active |
| outlet/inlet p tests | alternate p BCs | rejected or unstable |
| TEST_nolim | remove limiter | crashed in pressure corrector |
| transient startup | Euler startup | crashed by SIGFPE |
| V6 transonic fluid | revised pressure-based route | crashed with SIGFPE and pressure clipping |
| 2-rank shockFluid smoke | startup gate | passed |
| 2-rank shockFluid 50k | first density-based result | mass imbalance 0.20% at final sample, but far-field oscillation later identified |
| 8-rank shockFluid 50k | reproducibility | matched 2-rank final flux; far-field oscillation still found on review |

All earlier generated working cases were deleted and rebuilt from official templates after the solver route changed.

### 9.2 Final configuration runs

| Case | Rank count | End label | Fatal/NaN | Jet flow | Final imbalance |
|---|---:|---:|---|---:|---:|
| `BASE_IDEAL` | 8 | 1.0 | none | -0.033302 kg/s | 1.499% |
| `UND_150` | 8 | 1.0 | none | -0.050315 kg/s | 0.725% |
| `UND_200` | 8 | 1.0 | none | -0.067086 kg/s | 0.165% |

### 9.3 Convergence assessment

The final 100k baseline still shows a 1.5% final imbalance. `UND_150` ends at 0.725%, and `UND_200` ends at 0.165%. The last-5% maximum imbalance remains above 0.5% for all cases, so the strict sustained gate is not fully met.

Therefore:

- the cases are numerically stable and reproducible;
- the underexpanded physics signature is clear;
- the cases are not claimed to be fully converged;
- the report uses them as verification-grade comparative evidence.

---

## 10. Post-processing workflow

### 10.1 Function objects

- `residuals`
- `MachNo`
- `patchFlowRate` for `jet-inlet`, `inflow`, `outlet`, `farField`

### 10.2 Python scripts

| Script | Purpose |
|---|---|
| `generate_report_figures.py` | centreline, shock, radial, plume, turbulence, field contours |
| `generate_vortex_animation.py` | vorticity, Q, Lambda-2 and plume animation |
| `compare_configs.py` | three-configuration comparison figures and CSV |

### 10.3 CSV datasets

- `research_package/csv/centreline.csv`
- `research_package/csv/shock_cells.csv`
- `research_package/csv/field_summary.csv`
- `research_package/csv/config_comparison.csv`

---

## 11. Quantitative results

### 11.1 Configuration comparison

| Configuration | Jet flow | Peak centreline Mach | Supersonic core | Final imbalance |
|---|---:|---:|---:|---:|
| `BASE_IDEAL` | -0.033302 kg/s | 1.781 | 1.041 m | 1.499% |
| `UND_150` | -0.050315 kg/s | 2.449 | 1.458 m | 0.725% |
| `UND_200` | -0.067086 kg/s | 2.874 | 1.925 m | 0.165% |

### 11.2 Shock-cell locations

| Configuration | Positive pressure-gradient peaks [m] |
|---|---|
| `BASE_IDEAL` | 0.025, 0.117, 0.218, 0.310, 0.401, 0.483, 0.564 |
| `UND_150` | 0.137, 0.269, 0.401, 0.513, 0.625, 0.737, 0.838, 0.930 |
| `UND_200` | 0.178, 0.330, 0.472, 0.605, 0.737, 0.869, 0.991, 1.102, 1.214 |

### 11.3 Field ranges

| Configuration | p range [Pa] | T max [K] | nut max [m2/s] |
|---|---:|---:|---:|
| `BASE_IDEAL` | ~78,100 to 130,000 | 592.9 | 0.552 |
| `UND_150` | 42,336 to 159,799 | 587.1 | 0.568 |
| `UND_200` | 28,820 to 219,637 | 563.1 | 0.538 |

---

## 12. Figures

### 12.1 Baseline centreline and field structure

![BASE centreline](../figures/01_centreline_profiles.png)

![BASE shock cells](../figures/02_shock_cells.png)

![BASE radial profiles](../figures/03_radial_profiles.png)

![BASE plume Mach](../figures/04_jet_plume_mach.png)

![BASE turbulence centreline](../figures/05_turbulence_centreline.png)

![BASE mass balance](../figures/06_mass_balance.png)

![Vortex identification](../figures/07_vortex_identification.png)

![Mach field](../figures/field_Ma.png)

![Pressure field](../figures/field_p.png)

![Temperature field](../figures/field_T.png)

![Density field](../figures/field_rho.png)

### 12.2 Configuration comparison

![Centreline comparison](../figures/08_config_centreline.png)

![Shock comparison](../figures/09_config_shock_cells.png)

![Mass-balance comparison](../figures/10_config_mass_balance.png)

![Plume comparison](../figures/11_config_plume_mach.png)

An animated plume-development sequence is available at:

`../animations/plume_mach_evolution.mp4`

---

## 13. Scientific interpretation

The baseline reproduces the supplied ideally expanded jet at Mj = 1.63. Its centreline pressure and Mach show shock-cell oscillations caused by the idealised exit-plane representation and shear-layer adjustment.

Raising the exit static pressure produces the expected underexpanded behaviour:

1. the jet leaves the exit plane above ambient pressure;
2. an expansion fan lowers the centreline pressure;
3. centreline Mach rises above the design Mach number;
4. a shock-cell train forms;
5. the supersonic core length increases.

The trend is monotonic across the three configurations:

- peak Mach increases from 1.781 to 2.449 to 2.874;
- supersonic core length increases from 1.041 m to 1.458 m to 1.925 m;
- shock cells extend farther downstream as underexpansion strengthens;
- final mass imbalance decreases from 1.499% to 0.725% to 0.165%.

`UND_200` shows the strongest underexpansion and may be approaching a regime where a Mach disk could appear, although no separate Mach-disk detection analysis was performed.

---

## 14. Limitations

1. The mesh starts at the nozzle exit. No nozzle interior, nozzle wall, lip geometry, or afterburner duct is modelled.
2. The supplied baseline is nominally ideally expanded, not underexpanded.
3. `UND_150` and `UND_200` are derived sensitivity cases, not supplied SMC017 or paper Table I conditions.
4. The strict sustained mass-balance gate was not fully met.
5. Physical validation against ANSYS or experiment is out of scope.
6. The only ANSYS material available is a convergence-plot description, not field data.
7. The MHD/plasma phase is future work. No full compressible MHD or plasma-chemistry simulation was performed.
8. VLEO/free-molecular propulsion is outside the continuum CFD scope of this report.

---

## 15. Reproducibility commands

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc

# Baseline
bash geometry_audit/shockfluid_runs/phase1_build.sh
bash geometry_audit/shockfluid_runs/phase5_lts.sh

# 8-rank ideal baseline
bash geometry_audit/shockfluid_runs/phase7_8rank.sh

# Underexpanded cases
bash geometry_audit/shockfluid_runs/phase8_und.sh UND_150_8 150000 1.218e6
bash geometry_audit/shockfluid_runs/phase8_und.sh UND_200_8 200000 1.624e6

# Post-processing
python3 research_package/scripts/generate_report_figures.py cases/SHOCK_SST_8_100k 1
python3 research_package/scripts/compare_configs.py
python3 research_package/scripts/generate_vortex_animation.py
```

All solver runs use:

```bash
mpirun -np 8 --map-by :OVERSUBSCRIBE foamRun -parallel -case <CASE> -solver shockFluid
```

---

## 16. Deliverables

- Plan of record: `07_execution_plan_v8.md`
- Solver/tutorial audit: `07_execution_plan_v7.md`
- Supplied data lookup: `08_smc017_lookup.md`
- Case records:
  - `research_package/reports/UND_150_case_record.md`
  - `research_package/reports/UND_200_case_record.md`
- Comparison CSV: `research_package/csv/config_comparison.csv`
- Figures: `research_package/figures/`
- Animation: `research_package/animations/plume_mach_evolution.mp4`
- Scripts: `research_package/scripts/`
- Build/run scripts: `geometry_audit/shockfluid_runs/`

**Final statement:** This work is verified numerically, not validated physically.
