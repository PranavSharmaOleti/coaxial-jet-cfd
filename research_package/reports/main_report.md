# Numerical Verification and Underexpansion Comparison of an Exit-Plane Supersonic Jet

**Document type:** Technical research report  
**Solver:** OpenFOAM Foundation v13, `shockFluid` density-based compressible solver  
**Turbulence closure:** SST k-omega RANS  
**Execution standard:** exactly eight MPI ranks for all final production runs  
**Verification status:** verified numerically; not validated physically  

---

## 1. Introduction

This report documents a reproducible numerical investigation of a supersonic jet based on the supplied SMC017-derived operating conditions. The computational model represents an idealised exit-plane wedge: the domain begins at the nozzle exit plane and does not include the nozzle interior, nozzle wall, lip geometry, or afterburner duct. The primary objective is to establish a working numerical model, verify its stability and field structure, and then compare the supplied ideally expanded condition with two derived underexpanded configurations [1], [6], [7].

The supplied SMC017 baseline is nominally ideally expanded. At jet Mach number Mj = 1.63 and nozzle pressure ratio NPR = 4.44, the isentropic static pressure at the nozzle exit is approximately equal to the ambient operating pressure of 99,280 Pa [6]. Therefore, the baseline is not described as underexpanded. Underexpansion is introduced only in two explicitly derived sensitivity cases by increasing the static pressure imposed at the jet-inlet boundary.

The work follows a formal evidence hierarchy:

1. supplied input data and the project data lookup [6];
2. source-verified solver, tutorial, and dictionary provenance [1]–[5];
3. solver-generated fields and function-object outputs;
4. derived quantities computed by documented Python post-processing scripts [9];
5. interpretation, separated from verification and explicitly limited by the stated assumptions.

No claim of physical validation is made. ANSYS material available to this project consists only of setup data and a qualitative convergence description, not field datasets suitable for quantitative comparison [6].

---

## 2. Supplied data and derived quantities

### 2.1 Supplied SMC017 inputs

Table 1. Supplied operating and modelling data.

| Item | Value |
|---|---|
| Turbulence model | SST k-omega |
| Approach | RANS, steady intent |
| NPR | 4.44 |
| Jet Mach number Mj | 1.63 |
| Operating pressure p∞ | 99,280 Pa |
| Jet total temperature T0 | 799.4 K |
| Jet static temperature Te | 521.9 K |
| Ambient static temperature T∞ | 288.9 K |
| Jet velocity Ue | 746.4 m/s |
| Far-field velocity | 3.41 m/s |
| Ratio of specific heats γ | 1.4 |
| Gas constant R | 287 J/(kg K) |
| Specific heat at constant pressure Cp | 1005 J/(kg K) |
| Turbulence intensity | 2% at jet and ambient |
| Viscosity ratio | 10 |

### 2.2 Turbulence quantities

Table 2. Derived baseline turbulence inputs.

| Quantity | Jet | Ambient |
|---|---:|---:|
| k [m²/s²] | 334.3 | 6.965e-3 |
| ω [1/s] | 8.06e5 | 46.5 |

### 2.3 Thermodynamic consistency check

The supplied pressure-inlet total gauge pressure is 341,523.2 Pa. Adding the operating pressure gives:

```
p0 = 341,523.2 + 99,280 = 440,803.2 Pa
```

```
NPR = p0 / p∞ = 440,803.2 / 99,280 = 4.44
```

For γ = 1.4 and M = 1.63, the isentropic total-to-static pressure ratio is approximately 4.444. This confirms that the supplied condition is internally consistent and nominally ideally expanded at the exit plane [6].

---

## 3. Tutorial provenance and configuration choices

All production dictionaries were derived from official OpenFOAM templates and tutorials. No dictionary was hand-written from memory. Each donor was used only for the part of the setup for which it is appropriate. Table 3 records the provenance hierarchy [1]–[5].

Table 3. Official donor hierarchy and legitimate reuse.

| Purpose | Official source | Reused content | Excluded content |
|---|---|---|---|
| Mesh generation | `$FOAM_ETC/templates/axisymmetricJet` | `blockMeshDict` and `extrudeMeshDict` structure | donor physical dimensions and inlet conditions |
| Supersonic jet boundary-condition concept | `$FOAM_TUTORIALS/shockFluid/LadenburgJet60psi` | fixed supersonic inlet state; ambient/outlet treatment concept | donor geometry and pressure-level assumptions |
| LTS and shock-capturing controls | `$FOAM_TUTORIALS/shockFluid/biconic25-55Run35` | `localEuler`, PIMPLE `maxCo`, density-based solver pattern | donor geometry and thermochemical state |
| SST with density-based solver | `$FOAM_TUTORIALS/shockFluid/diffuserIntake` | `kOmegaSST`, flux and numerical scheme patterns | donor wall treatment and internal flow geometry |
| Thermophysical properties | `$FOAM_TUTORIALS/fluid/angledDuct` | `hePsiThermo`, `perfectGas`, `hConst`, `sensibleInternalEnergy` | donor flow configuration |
| Decomposition | `$FOAM_ETC/templates/nonConformalCHT/system/decomposeParDict` | decomposition template | donor subdomain count |
| Function objects | OpenFOAM `caseDicts/functions` | `residuals`, `MachNo`, `patchFlowRate` | donor-specific case settings |

The NACA airfoil tutorials were not used in the final route. The earlier pressure-based `fluid` route was abandoned after repeated pressure-limiter saturation and pressure-correction crashes [7]. The installed `mhdFoam` is a legacy incompressible laminar conducting-fluid solver and was not used for the compressible supersonic jet.

---

## 4. Computational model

### 4.1 Case structure

Each completed configuration has the following directory structure:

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

The initial field files define the thermodynamic and turbulence state at the jet exit and in the ambient region. The `system` directory contains the mesh-generation, solver-control, numerical-scheme, function-object, and decomposition dictionaries. Generated processor fields, time directories, and solver logs are excluded from version control.

### 4.2 Thermophysical model

The selected thermophysical model is:

```text
hePsiThermo
perfectGas
hConst
sensibleInternalEnergy
```

This combination is required because `shockFluid` validates the energy variable as internal energy e, not sensible enthalpy h [2]. The transport properties are listed in Table 4.

Table 4. Transport and thermodynamic constants.

| Property | Value |
|---|---:|
| Cp | 1005 J/(kg K) |
| μ | 1.82e-05 Pa s |
| Pr | 0.71 |
| Molecular weight | 28.9 |

### 4.3 Mesh definition

The production mesh is an idealised five-degree axisymmetric wedge generated from the template structure [1]. Its dimensions are given in Table 5.

Table 5. Exit-plane wedge mesh.

| Item | Value |
|---|---|
| Axial extent | x = 0 to 2.032 m |
| Jet radius rA | 0.03935 m |
| Outer radius rB | 1.524 m |
| Wedge angle | 5 degrees |
| Axial cells | 200 |
| Inner radial block | 12 cells |
| Outer radial block | 48 cells |
| Total cells | 12,000 |

The mesh passes `checkMesh`: maximum skewness is approximately 0.3308, minimum determinant is approximately 0.2287, and no concave cells or failed topology/geometry checks were reported. The axial spacing is effectively uniform at dx ≈ 0.01016 m; no axial grading jump exists near x = 0.75 m.

---

## 5. Numerical method and run control

The governing equations are solved with the density-based `shockFluid` module [2]. The Kurganov flux scheme and `localEuler` local time stepping provide shock-capturing and pseudo-time advancement toward a steady solution. The final numerical controls are recorded in Table 6.

Table 6. Solver and numerical controls.

| Item | Value |
|---|---|
| Solver | `foamRun -solver shockFluid` |
| Flux scheme | Kurganov |
| Ddt scheme | `localEuler` |
| Turbulence | RAS `kOmegaSST`, turbulence on |
| maxCo | 0.5 |
| maxDeltaT | 1e-06 |
| `controlDict` `deltaT` | 1e-05 run-label increment |
| `endTime` | 1 |
| `writeInterval` | 0.05 |
| `writeFormat` | ascii |
| Total iterations | 100,000 LTS iterations |
| MPI ranks | 8 |

The `Time` value printed by the solver is a run label rather than physical elapsed time because the calculation advances through `localEuler` local time stepping. Reported time labels must not be interpreted as seconds of physical transient evolution.

### 5.1 Boundary conditions

Table 7. Boundary conditions common to all configurations.

| Patch | U | p | T | k/ω |
|---|---|---|---|---|
| `jet-inlet` | fixedValue `(746.4 0 0)` | configuration-dependent fixedValue | fixedValue 521.9 K | configuration-dependent fixedValue |
| `inflow` | freestreamVelocity `(3.41 0 0)` | freestreamPressure 99,280 Pa | fixedValue 288.9 K | fixedValue ambient |
| `farField` | freestreamVelocity `(3.41 0 0)` | freestreamPressure 99,280 Pa | inletOutlet 288.9 K | inletOutlet ambient |
| `outlet` | inletOutlet zero | waveTransmissive, `fieldInf` 99,280 Pa | inletOutlet 288.9 K | inletOutlet ambient |
| wedge patches | `setConstraintTypes` | `setConstraintTypes` | `setConstraintTypes` | `setConstraintTypes` |

The jet inlet is supersonic, so all characteristics enter the domain and the full state is prescribed. The inflow and far field use the complementary freestream pressure/velocity treatment. The outlet uses a non-reflecting pressure condition; it was not changed to fixed pressure. Ambient pressure remains 99,280 Pa throughout.

### 5.2 Configuration definitions

Table 8. Configuration matrix.

| Configuration | Case directory | pe [Pa] | pe/p∞ | p0 [Pa] | NPR | ωe [1/s] | Target jet flow |
|---|---|---:|---:|---:|---:|---:|---:|
| `BASE_IDEAL` | `cases/SHOCK_SST_8_100k` | 99,280 | 1.00 | 440,803 | 4.44 | 8.06e5 | -0.0333 kg/s |
| `UND_150` | `cases/UND_150_8` | 150,000 | 1.51 | 666,625 | 6.71 | 1.218e6 | -0.0503 kg/s |
| `UND_200` | `cases/UND_200_8` | 200,000 | 2.01 | 888,833 | 8.95 | 1.624e6 | -0.0671 kg/s |

In all cases, Ue = 746.4 m/s, Te = 521.9 K, and ke = 334.3 m²/s². For the underexpanded cases, ωe is scaled with the jet density ratio so that the inlet turbulence-to-viscosity assumption is preserved. These cases are derived sensitivities, not substitutions of paper data or modifications of the supplied SMC017 baseline [6], [7].

---

## 6. Verification and simulation record

### 6.1 Method-development history

The pressure-based `fluid` route was investigated first and repeatedly failed. The observed failures included pressure-limiter saturation, flat cross-stream residuals, negative raw pressure despite fixed pressure boundaries, and fatal floating-point exceptions in the shared pressure-correction machinery [7]. No result from that route is used in the final comparison.

Table 9. Development runs rejected before the final configuration set.

| Run | Purpose | Outcome |
|---|---|---|
| `fluid`, `steadyState` baseline | initial pressure-based model | rejected; limiter saturation and flat Uy residual |
| reduced relaxation | stability test | rejected; limiter still active |
| first-order convection | discretisation robustness test | rejected; limiter still active |
| modified outlet/inlet pressure BCs | pressure over-constraint test | rejected or unstable |
| limiter removed | diagnostic test | crashed in pressure corrector |
| transient Euler startup | alternative startup | crashed by SIGFPE |
| V6 transonic pressure route | revised `fluid` formulation | crashed with pressure clipping |
| 2-rank `shockFluid` smoke | startup gate | passed |
| 2-rank 50k `shockFluid` | first density-based run | final sample imbalance 0.20%; later review found far-field oscillation |
| 8-rank 50k `shockFluid` | reproducibility check | final flux matched 2-rank run; far-field oscillation remained |

All earlier generated working cases were deleted and the final configurations were rebuilt from the official template hierarchy.

### 6.2 Final production runs

Table 10. Final configuration runs.

| Case | Rank count | End label | Fatal/NaN | Jet flow | Final imbalance |
|---|---:|---:|---|---:|---:|
| `BASE_IDEAL` | 8 | 1.0 | none | -0.033302 kg/s | 1.499% |
| `UND_150` | 8 | 1.0 | none | -0.050315 kg/s | 0.725% |
| `UND_200` | 8 | 1.0 | none | -0.067086 kg/s | 0.165% |

No final run produced a fatal error, NaN, or inf value. The strict sustained mass-balance criterion of less than 0.5% over the final five per cent of the run was not fully met for all cases. The final cases are therefore reported as numerically stable verification configurations, not fully converged production solutions.

---

## 7. Post-processing methodology

### 7.1 Evidence sources and data flow

Post-processing used three classes of solver output [9]:

1. **Function-object time series**: `residuals`, `MachNo`, and `patchFlowRate` outputs written beneath `postProcessing/`.
2. **Restartable field data**: ASCII scalar and vector fields written at run label 1.0 in each `processorN/1` directory.
3. **Cell-centre fields**: `C`, `Ccx`, `Ccy`, and `Ccz`, generated using `postProcess -func writeCellCentres` on eight MPI ranks at the selected label.

The scripts read the `internalField nonuniform List<...>` blocks from the ASCII field files, parse scalar and vector values, and associate each value with the corresponding cell centre. No external interpolation to a new CFD solution was performed; all derived fields are post-processed from the solved fields.

### 7.2 Centreline extraction

The radial coordinate is defined as:

```
r = sqrt(y² + z²)
```

Cells with r < 0.006 m are treated as centreline samples. Because the wedge mesh contains more than one radial cell within this tolerance, samples sharing the same rounded axial coordinate are collapsed by arithmetic averaging. The resulting centreline arrays contain x, p, T, ρ, Ux, Ma, k, ω, and νt.

The centreline quantities reported in this document are:

- inlet Mach number at the first centreline station;
- peak centreline Mach number downstream of the exit;
- minimum centreline pressure after x = 0.01 m;
- downstream-most centreline location with Ma ≥ 1, reported as the supersonic core extent.

The supersonic core extent is a cell-centre estimate. It is not a sub-cell-interpolated crossing and carries an axial resolution of approximately 0.01016 m.

### 7.3 Shock-cell detection

Shock-cell candidates are identified from the centreline pressure gradient:

```
g_i = dp/dx at centreline station i
```

using a numerical gradient over the collapsed centreline array. Local maxima of gi with positive amplitude are selected using a prominence threshold of 0.2 times the standard deviation of gi and a minimum separation of six stations. Only positive compression peaks are labelled as shock-cell candidates. Negative peaks correspond to expansion regions and are not reported as shocks.

This procedure is a detection aid, not a shock-fitting or Rankine–Hugoniot reconstruction. The reported locations should be interpreted as pressure-gradient peaks associated with the shock-cell train.

### 7.4 Radial profiles

Radial profiles are extracted at selected axial stations x0 using cells satisfying:

```
|x - x0| < 0.012 m
```

The selected cells are binned into 40 radial intervals over 0 ≤ r ≤ 0.20 m. Within each bin, the median Mach number and temperature are reported. Median binning was introduced to suppress cell-centre jitter near the axis and at wedge/unstructured sampling boundaries. The plotted radial profiles are therefore statistical bin summaries of the solved cell values, not interpolation to a uniform mesh.

### 7.5 Field contour reconstruction

Axial–radial contours are generated from the cell-centre fields. To display an axisymmetric meridional view, each sample (x, r, φ) is mirrored to (x, -r, φ). The mirrored samples are linearly interpolated onto a regular grid using `scipy.interpolate.griddata`. Near-field plots use 0 ≤ x ≤ 0.6 m and -0.25 ≤ r ≤ 0.25 m. Comparison plume plots use 0 ≤ x ≤ 0.6 m and -0.20 ≤ r ≤ 0.20 m.

The nozzle outline in the plume image is a schematic overlay. It is not part of the solved geometry and must not be interpreted as nozzle-resolved simulation evidence.

### 7.6 Mass-balance post-processing

Signed patch flows are read from `surfaceFieldValue.dat`. Duplicate time entries from restarted cases are removed by sorting and retaining one record per time label. The instantaneous imbalance is calculated as:

```
m_dot_net = m_dot_jet + m_dot_inflow + m_dot_outlet + m_dot_farField
```

```
epsilon_m = 100 * m_dot_net / (|m_dot_jet| + |m_dot_inflow|)
```

Negative values denote inflow and positive values denote outflow. The final sample and the maximum |epsilon_m| over the final 5% of the run are reported separately. This distinction prevents a single favourable final sample from being presented as sustained convergence.

### 7.7 Vorticity, Q criterion, and Lambda-2

The `vorticity`, `Q`, and `Lambda2` function objects were evaluated with `postProcess` at label 0.5 of the earlier 50k reference case. The resulting fields are visualised as magnitude or scalar contours. These images are illustrative diagnostics of vortex-identification structures; they are not final 100k convergence evidence.

### 7.8 Animation

A plume-development animation was assembled from the ten stored labels 0.05 to 0.5 of the earlier 50k reference case. Cell centres from the final mesh were reused because the mesh is static. Each frame shows the Mach field reconstructed by the same mirroring and grid interpolation method used for the static contour plots.

### 7.9 Reproducibility of post-processing

Table 11 records the post-processing scripts and their outputs [9].

Table 11. Post-processing scripts and outputs.

| Script | Function | Principal outputs |
|---|---|---|
| `generate_report_figures.py` | centreline, pressure-gradient peaks, radial bins, field contours, plume image, turbulence and mass-flow plots | Figures 1–11 in Section 9.1; `centreline.csv`, `shock_cells.csv`, `field_summary.csv` |
| `generate_vortex_animation.py` | vorticity, Q, Lambda-2 fields and plume animation | `07_vortex_identification.png`, `plume_mach_evolution.mp4` |
| `compare_configs.py` | three-configuration centreline, shock, mass-balance, and plume comparison | Figures 12–15 in Section 9.2; `config_comparison.csv` |

All scripts are deterministic for a given case directory and run label. They use absolute field values from the solved cases and do not modify solver output.

---

## 8. Results

### 8.1 Configuration comparison

Table 12. Quantitative comparison of the three configurations.

| Configuration | Jet flow [kg/s] | Peak centreline Mach | Supersonic core [m] | Final imbalance |
|---|---:|---:|---:|---:|
| `BASE_IDEAL` | -0.033302 | 1.781 | 1.041 | 1.499% |
| `UND_150` | -0.050315 | 2.449 | 1.458 | 0.725% |
| `UND_200` | -0.067086 | 2.874 | 1.925 | 0.165% |

### 8.2 Shock-cell locations

Table 13. Positive centreline pressure-gradient peaks.

| Configuration | Compression peaks x [m] |
|---|---|
| `BASE_IDEAL` | 0.025, 0.117, 0.218, 0.310, 0.401, 0.483, 0.564 |
| `UND_150` | 0.137, 0.269, 0.401, 0.513, 0.625, 0.737, 0.838, 0.930 |
| `UND_200` | 0.178, 0.330, 0.472, 0.605, 0.737, 0.869, 0.991, 1.102, 1.214 |

### 8.3 Field ranges

Table 14. Global field ranges at run label 1.0.

| Configuration | p range [Pa] | Tmax [K] | νt,max [m²/s] |
|---|---:|---:|---:|
| `BASE_IDEAL` | ~78,100 to 130,000 | 592.9 | 0.552 |
| `UND_150` | 42,336 to 159,799 | 587.1 | 0.568 |
| `UND_200` | 28,820 to 219,637 | 563.1 | 0.538 |

All cases remain finite and bounded. No limiter constraints were active because the final solver route has no `fvConstraints` dictionary.

---

## 9. Figures

### 9.1 Baseline field and verification figures

![BASE centreline Mach, pressure, velocity and temperature](../figures/01_centreline_profiles.png)

![BASE positive pressure-gradient peaks](../figures/02_shock_cells.png)

![BASE radial Mach and temperature profiles](../figures/03_radial_profiles.png)

![BASE Mach plume with schematic nozzle overlay](../figures/04_jet_plume_mach.png)

![BASE centreline turbulence fields](../figures/05_turbulence_centreline.png)

![BASE patch mass-flow histories](../figures/06_mass_balance.png)

![Vorticity, Q criterion and Lambda-2 from the 50k reference case](../figures/07_vortex_identification.png)

![BASE Mach number contour](../figures/field_Ma.png)

![BASE pressure contour](../figures/field_p.png)

![BASE temperature contour](../figures/field_T.png)

![BASE density contour](../figures/field_rho.png)

### 9.2 Configuration comparison figures

![Centreline Mach and pressure comparison for all configurations](../figures/08_config_centreline.png)

![Shock-cell pressure-gradient comparison for all configurations](../figures/09_config_shock_cells.png)

![Instantaneous mass-balance comparison for all configurations](../figures/10_config_mass_balance.png)

![Mach plume comparison for all configurations](../figures/11_config_plume_mach.png)

The plume-development animation is stored at:

`../animations/plume_mach_evolution.mp4`

---

## 10. Discussion

The baseline reproduces the supplied ideally expanded jet at Mj = 1.63. Its centreline pressure and Mach number show shock-cell oscillations associated with the idealised exit-plane representation and shear-layer adjustment [6], [7]. These oscillations do not by themselves establish underexpansion, because the supplied exit static pressure equals ambient pressure.

Raising the exit static pressure produces the expected underexpanded sequence:

1. the jet leaves the exit plane above ambient pressure;
2. an expansion fan lowers the centreline pressure;
3. centreline Mach rises above the design Mach number;
4. a compression/shock-cell train forms;
5. the supersonic core extends farther downstream.

The trend is monotonic across the three configurations. Peak Mach increases from 1.781 to 2.449 to 2.874, and the supersonic core extent increases from 1.041 m to 1.458 m to 1.925 m. The number of detected compression peaks increases from seven to eight to nine, and the shock train extends farther downstream as underexpansion strengthens.

The final imbalance decreases from 1.499% to 0.725% to 0.165%. However, the final-sample value must not be interpreted as full convergence. The last-5% maximum imbalance remains above the strict 0.5% criterion for all cases. The most defensible interpretation is that the configurations are numerically stable and suitable for comparative verification of flow structure, but not fully converged production solutions.

`UND_200` represents the strongest underexpansion examined. It may approach a regime where a Mach disk could appear, although no separate Mach-disk detection analysis was performed and no such structure is claimed.

---

## 11. Limitations

1. The mesh starts at the nozzle exit. No nozzle interior, nozzle wall, lip geometry, or afterburner duct is modelled.
2. The supplied baseline is nominally ideally expanded, not underexpanded.
3. `UND_150` and `UND_200` are derived sensitivity cases, not supplied SMC017 or paper Table I conditions.
4. The strict sustained mass-balance gate was not fully met.
5. Physical validation against ANSYS or experiment is out of scope.
6. The available ANSYS material is a convergence-plot description, not field data.
7. Vortex-identification images and the animation originate from the 50k reference case, not the final 100k production cases.
8. The MHD/plasma phase is future work; no fully coupled compressible MHD or plasma-chemistry simulation was performed.
9. VLEO/free-molecular propulsion is outside the continuum CFD scope of this report.

---

## 12. Conclusion

A reproducible exit-plane supersonic-jet model was established using the OpenFOAM Foundation v13 `shockFluid` solver with SST k-omega turbulence and 8-rank execution. Three configurations were compared on the same mesh and numerical settings. The derived underexpanded cases show the expected expansion fan, Mach overshoot, shock-cell train, and longer supersonic core. The strongest case, `UND_200`, also has the best final mass balance.

The work is complete as a numerical verification and configuration-comparison study. It is not a physical validation, not a fully converged production solution under the strict sustained gate, and not a demonstration of MHD mixing enhancement. These distinctions are retained deliberately so that the evidence is not overstated.

---

## 13. Reproducibility

The ordered commands for rebuilding and post-processing the configurations are:

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc

# Baseline build and 8-rank run
bash geometry_audit/shockfluid_runs/phase1_build.sh
bash geometry_audit/shockfluid_runs/phase5_lts.sh
bash geometry_audit/shockfluid_runs/phase7_8rank.sh

# Underexpanded cases
bash geometry_audit/shockfluid_runs/phase8_und.sh UND_150_8 150000 1.218e6
bash geometry_audit/shockfluid_runs/phase8_und.sh UND_200_8 200000 1.624e6

# Post-processing
python3 research_package/scripts/generate_report_figures.py cases/SHOCK_SST_8_100k 1
python3 research_package/scripts/compare_configs.py
python3 research_package/scripts/generate_vortex_animation.py
```

All production runs use:

```bash
mpirun -np 8 --map-by :OVERSUBSCRIBE foamRun -parallel -case <CASE> -solver shockFluid
```

---

## 14. Deliverables

- Plan of record: `07_execution_plan_v8.md` [7]
- Solver/tutorial audit: `07_execution_plan_v7.md` [7]
- Supplied data lookup: `08_smc017_lookup.md` [6]
- Case records: `research_package/reports/UND_150_case_record.md`, `research_package/reports/UND_200_case_record.md` [8]
- Comparison dataset: `research_package/csv/config_comparison.csv` [9]
- Figures: `research_package/figures/` [9]
- Animation: `research_package/animations/plume_mach_evolution.mp4` [9]
- Build/run scripts: `geometry_audit/shockfluid_runs/` [7]
- Report generator: `build_report.py` [9]

---

## References

[1] OpenFOAM Foundation. *OpenFOAM v13 Templates and Tutorial Cases*: `axisymmetricJet`, `LadenburgJet60psi`, `biconic25-55Run35`, `diffuserIntake`, and `fluid/angledDuct`. OpenFOAM Foundation, 2024. Local installation: `/opt/OpenFOAM/OpenFOAM-13`.

[2] OpenFOAM Foundation. *OpenFOAM v13 Source Code*: `shockFluid.H`, `shockFluid.C`, `limitPressure.C`, and related finite-volume modules. OpenFOAM Foundation, 2024. Local installation: `/opt/OpenFOAM/OpenFOAM-13`.

[3] OpenFOAM Foundation. *axisymmetricJet Mesh Template*. `/opt/OpenFOAM/OpenFOAM-13/etc/templates/axisymmetricJet`, 2024.

[4] OpenFOAM Foundation. *shockFluid Tutorial Cases*: `biconic25-55Run35` for localEuler LTS and `diffuserIntake` for SST k-omega. `/opt/OpenFOAM/OpenFOAM-13/tutorials/shockFluid`, 2024.

[5] OpenFOAM Foundation. *fluid/angledDuct physicalProperties*. `/opt/OpenFOAM/OpenFOAM-13/tutorials/fluid/angledDuct`, 2024.

[6] Supplied SMC017 case data and convergence information. Internal project dataset, recorded in `08_smc017_lookup.md`, 2026.

[7] Project execution records. `07_execution_plan_v7.md` and `07_execution_plan_v8.md`, coaxial-jet-cfd repository, 2026.

[8] Project case records. `research_package/reports/UND_150_case_record.md` and `research_package/reports/UND_200_case_record.md`, coaxial-jet-cfd repository, 2026.

[9] Project post-processing scripts and datasets. `research_package/scripts/`, `research_package/csv/`, `research_package/figures/`, and `build_report.py`, coaxial-jet-cfd repository, 2026.

---

**Final declaration:** This work is verified numerically, not validated physically.
