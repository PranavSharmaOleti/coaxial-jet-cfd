# Report figure package

Single-case figures `01`–`06` and `field_*` were regenerated from `cases/SHOCK_SST_8_100k` at run label 1.0 (100,000 LTS iterations, 8 MPI ranks). They represent `BASE_IDEAL`.

Comparison figures `08`–`11` were generated from all three completed configurations at run label 1.0:

- `BASE_IDEAL` — `cases/SHOCK_SST_8_100k`
- `UND_150` — `cases/UND_150_8`
- `UND_200` — `cases/UND_200_8`

Figure `07_vortex_identification.png` and `../animations/plume_mach_evolution.mp4` were generated from the earlier 50k reference case `cases/SHOCK_SST_8` at label 0.5. They are illustrative vortex-identification and transient-development visuals, not final convergence evidence.

Figure list:
- `01_centreline_profiles.png` — BASE centreline Mach, pressure, Ux, T.
- `02_shock_cells.png` — BASE positive pressure-gradient peaks.
- `03_radial_profiles.png` — BASE radial Mach/T profiles with bin medians.
- `04_jet_plume_mach.png` — BASE Mach plume with nozzle overlay.
- `05_turbulence_centreline.png` — BASE k, omega, nut along centreline.
- `06_mass_balance.png` — BASE patch mass-flow histories.
- `07_vortex_identification.png` — vorticity, Q, Lambda-2 from 50k reference.
- `field_Ma.png`, `field_p.png`, `field_T.png`, `field_rho.png` — BASE axial/radial field contours.
- `08_config_centreline.png` — three-configuration centreline Mach/pressure comparison.
- `09_config_shock_cells.png` — three-configuration shock-cell comparison.
- `10_config_mass_balance.png` — three-configuration imbalance history.
- `11_config_plume_mach.png` — three-configuration Mach plume comparison.

Regenerate with:
```bash
python3 research_package/scripts/generate_report_figures.py cases/SHOCK_SST_8_100k 1
python3 research_package/scripts/compare_configs.py
python3 research_package/scripts/generate_vortex_animation.py
```
