# UND_150 case record

Case: `cases/UND_150_8`  
Configuration: moderately underexpanded exit-plane supersonic jet  
Status: completed on exactly 8 MPI ranks; numerical comparison evidence only, not a converged accepted baseline.

## 1. Purpose

This case changes only the jet-exit thermodynamic state relative to the ideal SMC017 baseline. It converts the baseline from an ideally expanded jet into a moderately underexpanded jet by raising the jet-inlet static pressure while keeping exit velocity, static temperature, and turbulent kinetic energy unchanged.

## 2. Solver and numerics

| Item | Value |
|---|---|
| Solver | `foamRun -solver shockFluid` |
| Formulation | density-based compressible, Kurganov flux |
| Ddt / time control | `localEuler` LTS, `maxCo 0.5`, `maxDeltaT 1e-06` |
| Turbulence | RAS `kOmegaSST`, `turbulence on` |
| Thermo | `hePsiThermo`, `perfectGas`, `hConst`, `sensibleInternalEnergy` |
| Gas constants | Cp 1005 J/kgK, mu 1.82e-5 Pa s, Pr 0.71, molWeight 28.9 |
| MPI ranks | 8, using `--map-by :OVERSUBSCRIBE` |

## 3. Run control

| Item | Value |
|---|---|
| startFrom | `startTime` |
| startTime | 0 |
| endTime | 1 |
| deltaT | 1e-05 run-time label only |
| writeControl | timeStep |
| writeInterval | 0.05 |
| writeFormat | ascii |
| Total iterations | 100,000 LTS iterations |

Important: with `localEuler`, `Time = 1` is not 1 physical second.

## 4. Mesh

| Item | Value |
|---|---|
| Mesh route | `blockMesh` slab + `extrudeMesh` wedge |
| Donor | `templates/axisymmetricJet` |
| Domain length | 2.032 m |
| Jet radius rA | 0.03935 m |
| Outer radius rB | 1.524 m |
| Wedge angle | 5 degrees |
| Axial cells | 200 |
| Inner radial cells | 12 |
| Outer radial cells | 48 |
| Total cells | 12,000 |
| checkMesh | passed; max skewness 0.3308; min determinant 0.2287 |

## 5. Underexpanded inlet derivation

| Quantity | Value |
|---|---|
| Ambient pressure p∞ | 99,280 Pa |
| Jet exit Mach Mj | 1.63 |
| Jet static temperature Te | 521.9 K |
| Jet velocity Uj | 746.4 m/s |
| Isentropic factor p0/p at M1.63 | 4.444 |
| Jet exit pressure pe | 150,000 Pa |
| pe/p∞ | 1.5109 |
| Derived p0 | 666,625 Pa |
| Derived NPR p0/p∞ | 6.7146 |
| Derived jet density rho_e | 1.00143 kg/m3 |
| Jet k | 334.3 m2/s2 |
| Jet omega | 1.218e6 1/s |
| Expected jet mass flow | -0.050315 kg/s |

Omega is scaled from the supplied 8.06e5 by the density ratio relative to the ideal case to preserve the inlet turbulence/viscosity assumption.

## 6. Boundary conditions

| Patch | U | p | T | k / omega | nut / alphat |
|---|---|---|---|---|---|
| `jet-inlet` | fixedValue `(746.4 0 0)` | fixedValue `150000` | fixedValue `521.9` | fixedValue `334.3`, `1.218e6` | calculated |
| `inflow` | freestreamVelocity `(3.41 0 0)` | freestreamPressure `99280` | fixedValue `288.9` | fixedValue ambient | calculated |
| `farField` | freestreamVelocity `(3.41 0 0)` | freestreamPressure `99280` | inletOutlet `288.9` | inletOutlet ambient | calculated |
| `outlet` | inletOutlet `(0 0 0)` | waveTransmissive, fieldInf `99280`, gamma 1.4, lInf 2.032 | inletOutlet `288.9` | inletOutlet ambient | calculated |
| wedge `front`/`back` | setConstraintTypes | setConstraintTypes | setConstraintTypes | setConstraintTypes | setConstraintTypes |

Ambient turbulence: k = 6.965e-3, omega = 46.5.

## 7. Function objects

- residuals
- MachNo
- patchFlowRate on `jet-inlet`, `inflow`, `outlet`, `farField`

## 8. Numerical result

| Quantity | Value |
|---|---|
| Final jetInletFlow | -0.05031465 kg/s |
| Final inflowFlow | -0.41190539 kg/s |
| Final outletFlow | +0.46901285 kg/s |
| Final farFieldFlow | -0.00344284 kg/s |
| Final mass imbalance | 0.7248% |
| Last-5% maximum imbalance | 1.654% |
| Last-5% far-field swing | 0.00308 kg/s |
| Last-5% outlet swing | 0.00450 kg/s |
| Fatal / NaN / inf | none |

The final imbalance is below 1% but above the strict 0.5% sustained acceptance gate.

## 9. Extracted QoI

| Quantity | Value |
|---|---|
| Centreline p at x≈0.005 m | 149,995 Pa |
| First expansion minimum on centreline | 43,207 Pa at x≈0.10 m |
| Centreline Mach at inlet | 1.627 |
| Peak centreline Mach | 2.449 at x≈0.0965 m |
| Supersonic core extent | 1.458 m |
| Shock-cell compression peaks | 0.137, 0.269, 0.401, 0.513, 0.625, 0.737, 0.838, 0.930 m |
| Pressure field range | 42,336 to 159,799 Pa |
| Temperature field range | 288.87 to 587.14 K |
| nut maximum | 0.568 m2/s |

## 10. Interpretation

The case shows the expected underexpanded-jet sequence: high exit pressure, immediate expansion fan, Mach overshoot above the nozzle design Mach number, and a shock-cell train. Compared with the ideal baseline, peak Mach increases from 1.781 to 2.449 and the supersonic core length increases from 1.041 m to 1.458 m.

This is numerical evidence of underexpanded jet structure. It is not physical validation.
