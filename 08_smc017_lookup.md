# SMC017 — quick lookup

Source: PhD student (Akram Sir), received 29 November 2026.
Purpose: single reference for the supplied files, their contents and the supplied case setup.
Execution plan: `07_execution_plan.md`. Paper-derived geometry/conditions: `01_geometry_and_assumptions.md`, `02_operating_conditions.md`.

---

## 1. Files received and where they live

Originals remain in `~/Downloads`. Copies are stored here with checksums.

| File | Local copy | Size | SHA-256 | Format / status |
|---|---|---:|---|---|
| `SMC017-Mesh.msh` | `phd_package/mesh/SMC017-Mesh.msh` | 10,654,240 B | `1b95c16214a2136b662e44c4ed8ddfa998da06f0237625c12b0d341c9e8b570c` | Legacy **binary** Fluent `.msh`. Cannot be read by `fluentMeshToFoam` (direct test failed). Archive only. |
| `SMC017-221000-Mesh-ASCII.msh` | `phd_package/mesh/SMC017-221000-Mesh-ASCII.msh` | 19,947,207 B | `705de4f4b3a95a73862ed4fdd3f8e1174c3723d61d229ec90faf307dfe6f1481` | Legacy **ASCII** Fluent `.msh`. Converts successfully. Production mesh source. |
| `SMC017-221000-Geom.igs` | `phd_package/geometry/SMC017-221000-Geom.igs` | 31,488 B | `690d82d91e440581b4eba152c02dc1cfeab646877c2f211732524bc6c758c96e` | DesignModeler IGES (200 directory entries: 70 lines, 14 arcs, 60 B-splines, 28 composite curves, 14 curve-on-surface, 14 trimmed surfaces). Geometry reference. |

Convergence plot: supplied as text only; no image file was received. Its content is recorded in §5.

---

## 2. Mesh facts (from the ASCII file)

| Item | Value |
|---|---|
| Conversion | `fluentMeshToFoam SMC017-221000-Mesh-ASCII.msh` → exit 0 |
| Cells / points / faces | 221,000 / 444,812 / 885,405 |
| Bounding box | x −0.2305…2.032, y 0…1.524, z ±0.02728 (metres, inferred) |
| Reference scale | 40D × 30D domain ⇒ **D = 0.0508 m (2 inch)**; x inlet ≈ −4.54D |
| Fluent header | `(2 2)`, 2D axisymmetric |
| Conversion result | 3D slab, `empty` front/back patches, axis patch type `symmetry` — **not an OpenFOAM wedge** |
| Patches | `jet-inlet` (velocity-inlet), `nozzle-wall` (wall), `axis`, `inflow` (wall), `outlet` (pressure-outlet), `frontAndBackPlanes` |
| `checkMesh` | non-orthogonality max **65.94°** (pass); max skewness **4.1057** on 25 faces (fail); **811** cells with determinant <0.001 (fail) |
| Implication | Rebuild an axisymmetric wedge from the profile; resolve or document the two failed checks before BASE |

---

## 3. Supplied case setup (SMC017)

| Item | Value |
|---|---|
| Turbulence model | SST k-ω |
| Approach | RANS, steady |
| Discretisation | Second Order Upwind |
| NPR | 4.44 |
| Jet Mach Mj | 1.63 |
| Operating pressure | 99,280 Pa |
| Jet total temperature | 799.4 K |
| Jet static temperature | 521.9 K |
| Ambient static temperature | 288.9 K |
| ΔT | 233 K = jet static − ambient (not T₀ − T_static = 277.5 K) |
| Domain | Axisymmetric; 25D / 40D / 30D indicated |

Boundary conditions (his Fluent setup):

| Zone | Type | Values |
|---|---|---|
| `jet-inlet` | Pressure inlet | Total gauge pressure 341,523.2 Pa; total temperature 799.4 K |
| `inflow` | Pressure far field | M 0.01; 0 Pa gauge; 288.9 K |
| `outlet` | Pressure outlet | 0 Pa gauge; 288.9 K |
| `nozzle-wall` | Wall | Stationary, no-slip, **adiabatic** |
| `axis` | Symmetry axis | — |

Additional replies: viscosity ratio **10**; turbulence intensity **2%** at far field and outlet, **2–5%** at jet inlet.

---

## 4. Consistency checks and derived values

| Check | Result |
|---|---|
| p₀ absolute | 341,523.2 + 99,280 = 440,803.2 Pa |
| NPR | 440,803.2 / 99,280 = **4.44** ✓ |
| Isentropic p₀/p at M 1.63 | 4.444 ✓ |
| T₀ from M 1.63 and T_static = 521.9 K | 799.23 K (given 799.4 K) ✓ |
| Jet static pressure at NPR 4.44 | ≈ 99,280 Pa (ideally expanded) |
| Speed of sound at jet static | 457.9 m/s |
| Jet velocity | **746.4 m/s** |
| Far-field velocity (M 0.01) | **3.41 m/s** |
| Gas | γ = 1.4, R = 287 J/kgK, Cp = 1005 J/kgK |

---

## 5. Convergence plot (text description only)

Scaled residuals, ANSYS Fluent. Variables: continuity, x-velocity, y-velocity, energy, k, ω. About **65,000 iterations** shown; major residual reduction near **45,000**; residuals continue fluctuating afterwards, especially velocity. Final numerical values not readable. This is qualitative context only — not a convergence target for our run.

---

## 6. OpenFOAM inlet turbulence values (computed from his inputs)

Formulae: k = 1.5 (U I)²; ν_t = (μ_t/μ) μ/ρ; ω = k/ν_t; μ from Sutherland; ρ = p/(RT); viscosity ratio = 10.

| Patch | Intensity | k (m²/s²) | ν_t (m²/s) | ω (1/s) |
|---|---:|---:|---:|---:|
| `jet-inlet` BASE | 2% | 334.3 | 4.148e−4 | 8.06e5 |
| `jet-inlet` sensitivity | 5% | 2089 | 4.148e−4 | 5.04e6 |
| `inflow` | 2% | 6.965e−3 | 1.497e−4 | 46.5 |
| `outlet` | 2% | 6.965e−3 | 1.497e−4 | 46.5 |

Decision: BASE uses 2% at the jet; 5% is a later sensitivity run. All values logged here, not guessed silently.

---

## 7. OpenFOAM translation of his setup

| His Fluent BC | OpenFOAM treatment |
|---|---|
| Pressure inlet, supersonic M 1.63 | `fixedValue` on U (746.4 m/s axial), p (99,280 Pa), T (521.9 K), k, ω — all characteristics enter; `totalPressure` is for subsonic inflow |
| Pressure far field M 0.01 | `fixedValue` U ≈ 3.41 m/s, p 99,280 Pa, T 288.9 K, k, ω |
| Pressure outlet | `waveTransmissive` (gamma 1.4) or fixed static p 99,280 Pa; test outlet placement sensitivity |
| Adiabatic no-slip wall | `noSlip` U; `zeroGradient` T; `kqRWallFunction` k, `omegaWallFunction` ω, `nutkWallFunction` nut |
| Symmetry axis | `wedge` patches in the rebuilt wedge mesh (not `symmetry`/`empty` slab) |

Solver: steady BASE = `foamRun -solver fluid` with `ddtSchemes steadyState` and RAS k-ω SST. TRANS = `shockFluid` transient, separate investigation.

---

## 8. Decisions and assumptions

- SMC017 is **C0**; a single primary jet. There is no secondary annular stream — `inflow` is the ambient far field, not a second inlet.
- These are the real SMC017 conditions. **Paper Table I is not the fallback** for operating conditions; the 2020 paper is context only.
- D = 50.8 mm is inferred from the 40D × 30D domain and metre coordinates. Confirm if a different value emerges from the IGES geometry.
- Jet inlet intensity 2% (BASE), 5% (sensitivity); viscosity ratio 10; far-field/outlet intensity 2%; adiabatic stationary no-slip walls.
- Mesh quality failures and the slab-to-wedge conversion remain open; no geometry or mesh changes have been made yet.

---

## 9. Optional, not needed to proceed

- His `.dat` solution or centreline/core-length monitor data, for code-to-code comparison after BASE.
- A labelled screenshot of the nozzle profile to identify IGES curves.

Nothing else is required from the PhD student.

---

## 10. Current execution interpretation (plan v5)

The production BASE is now the **exit-plane C0 wedge**, not the nozzle-resolved facility copy.

- Jet radius for the exit-plane mesh: `rA = 0.03935 m`, taken from the supplied `jet-inlet` patch radius. This is an equivalent radius, not a confirmed physical nozzle exit diameter.
- Domain: x = 0 at the jet exit plane to x = 2.032 m outlet; outer radius `rB = 1.524 m`.
- No `nozzle-wall`, wall functions, STL, snappy, or y⁺ gate in production. The PhD wall data in §7 remains historical evidence only.
- Supplied physics values in §§3–6 are still the production inputs.
- Final v7 route: `shockFluid` density-based SST; p fixed at jet-inlet, freestreamPressure at inflow/farField, waveTransmissive at outlet. Earlier `fluid` steady pressure treatments were abandoned after failed tests.
- Sutherland/omega-wall combination is retired after the reproduced FPE; steady BASE uses official `const` transport from `aerofoilNACA0012Steady`. Sutherland is reserved for TRANS.
- The ASCII/binary mesh and IGES remain archived source data, not production mesh inputs.

@696@
