# UND_200 case record

Case: `cases/UND_200_8`  
Configuration: strongly underexpanded exit-plane supersonic jet  
Status: completed on exactly 8 MPI ranks; best mass-balance result among the three configurations.

## 1. Solver and numerics

| Item | Value |
|---|---|
| Solver | `foamRun -solver shockFluid` |
| Formulation | density-based compressible, Kurganov flux |
| Ddt / time control | `localEuler` LTS, `maxCo 0.5`, `maxDeltaT 1e-06` |
| Turbulence | RAS `kOmegaSST`, `turbulence on` |
| Thermo | `hePsiThermo`, `perfectGas`, `hConst`, `sensibleInternalEnergy` |
| Gas constants | Cp 1005 J/kgK, mu 1.82e-5 Pa s, Pr 0.71, molWeight 28.9 |
| MPI ranks | 8, using `--map-by :OVERSUBSCRIBE` |
| startFrom / startTime | startTime / 0 |
| endTime / deltaT | 1 / 1e-05 run-time label |
| writeInterval / format | 0.05 / ascii |
| Total iterations | 100,000 LTS iterations |

`Time = 1` is a run label, not one physical second.

## 2. Mesh and BCs

Mesh: exit-plane axisymmetric 5-degree wedge, 2.032 m length, rA 0.03935 m, rB 1.524 m, 200 axial / 12 inner radial / 48 outer radial cells, 12,000 total cells.

| Patch | U | p | T | k / omega |
|---|---|---|---|---|
| `jet-inlet` | fixedValue `(746.4 0 0)` | fixedValue `200000` | fixedValue `521.9` | fixedValue `334.3`, `1.624e6` |
| `inflow` | freestreamVelocity `(3.41 0 0)` | freestreamPressure `99280` | fixedValue `288.9` | fixedValue ambient |
| `farField` | freestreamVelocity `(3.41 0 0)` | freestreamPressure `99280` | inletOutlet `288.9` | inletOutlet ambient |
| `outlet` | inletOutlet `(0 0 0)` | waveTransmissive fieldInf `99280` | inletOutlet `288.9` | inletOutlet ambient |

## 3. Derived inlet state

| Quantity | Value |
|---|---|
| Ambient pressure | 99,280 Pa |
| Jet exit pressure | 200,000 Pa |
| pe/p∞ | 2.0145 |
| p0 derived | 888,833 Pa |
| NPR derived | 8.9528 |
| Jet density | 1.33524 kg/m3 |
| Jet Mach | 1.63 |
| Jet T | 521.9 K |
| Jet U | 746.4 m/s |
| Jet k | 334.3 m2/s2 |
| Jet omega | 1.624e6 1/s |
| Expected jet mass flow | -0.067086 kg/s |

## 4. Numerical result

| Quantity | Value |
|---|---|
| Final jetInletFlow | -0.06708620 kg/s |
| Final inflowFlow | -0.41253752 kg/s |
| Final outletFlow | +0.48657191 kg/s |
| Final farFieldFlow | -0.00615495 kg/s |
| Final mass imbalance | **0.165%** |
| Last-5% max imbalance | 0.981% |
| Last-5% far-field swing | 0.00548 kg/s |
| Last-5% outlet swing | 0.00581 kg/s |
| Fatal / NaN / inf | none |

## 5. Extracted QoI

| Quantity | Value |
|---|---|
| Centreline p at inlet | 199,973 Pa |
| First expansion minimum | 29,542 Pa |
| Inlet Mach | 1.627 |
| Peak centreline Mach | **2.874** at x≈0.1168 m |
| Supersonic core extent | **1.925 m** |
| Shock-cell compression peaks | 0.178, 0.330, 0.472, 0.605, 0.737, 0.869, 0.991, 1.102, 1.214 m |
| Pressure field range | 28,820 to 219,637 Pa |
| Temperature field range | 288.87 to 563.14 K |
| nut maximum | 0.538 m2/s |

## 6. Interpretation

This is the strongest underexpanded configuration. It shows a larger Mach overshoot, longer supersonic core, and more shock cells than UND_150. It also has the best final mass balance of the three configurations.

It is still a numerical sensitivity case on an exit-plane mesh, not a nozzle-resolved or physically validated jet.
