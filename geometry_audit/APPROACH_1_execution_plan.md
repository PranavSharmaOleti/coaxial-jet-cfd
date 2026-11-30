# ARCHIVED — Approach 1 execution plan — template-first wedge repair

Superseded by `../../07_execution_plan.md` v5 and `exitplane_runs/phase1_build.sh`. Do not execute.

Approved design: `geometry_audit/APPROACH_1_design.md`.  
This is the execution plan of record for the mesh repair and BASE rebuild. No dates. No Gantt. User runs commands; I interpret outputs and authorize the next phase.

## Non-negotiables

1. Source of truth: `07_execution_plan.md`, `08_smc017_lookup.md`, `geometry_audit/PLAYBOOK.md`, and this plan.
2. Use official templates/examples and their patterns. Do not hand-write OpenFOAM dictionaries from memory.
3. Copy complete known-good files, then change only specific values with asserted in-place edits. Do not use `foamDictionary -entry a.b.c` for nested BC edits.
4. One variable at a time. If three single-variable fixes fail, stop and question the architecture.
5. No solver run until `jet-inlet` exists, `checkMesh` passes, and field dimensions/patches match the verified table.
6. All future solver launches use at least 2 MPI ranks: `mpirun -np 2 foamRun -parallel ...`.

## Official sources to use

- Two-block axisymmetric pattern: `/opt/OpenFOAM/OpenFOAM-13/etc/templates/axisymmetricJet/system/blockMeshDict` and `extrudeMeshDict`.
- Steady compressible RANS dictionaries and field headers: `/opt/OpenFOAM/OpenFOAM-13/tutorials/fluid/aerofoilNACA0012Steady/{system,constant,0}`.
- Sutherland transport values: `/opt/OpenFOAM/OpenFOAM-13/tutorials/shockFluid/diffuserIntake/constant/physicalProperties`.
- Function-object patterns:
  - `#includeFunc MachNo`, `#includeFunc residuals`
  - `#includeFunc yPlus` from `etc/caseDicts/functions/fields/yPlus`
  - `#includeFunc patchFlowRate(name=..., patch=...)` as used in `tutorials/incompressibleFluid/ballValve/system/functions`
- Parallel case pattern: `/opt/OpenFOAM/OpenFOAM-13/etc/templates/nonConformalCHT/system/decomposeParDict`.
- `waveTransmissive` is only for TRANS, from `tutorials/shockFluid/LadenburgJet60psi/0.orig/p`; it is not used in steady BASE.

Current working mesh source: `wedge-clean-case` (two-block, `jet-inlet` exists, one underdetermined cell).  
Current field source of truth: `cases/BASE/0/*` and `08_smc017_lookup.md`.

---

## Phase 0 — freeze current state

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
cd /home/sankara/Projects/coaxial-jet-cfd

mkdir -p geometry_audit/approach1_runs
cp -a wedge-clean-case geometry_audit/approach1_runs/wedge-clean-case.snapshot
cp -a tools/make_background_wedge_two_block.py \
      geometry_audit/approach1_runs/make_background_wedge_two_block.py.snapshot
cp -a tools/make_nozzle_solid.py \
      geometry_audit/approach1_runs/make_nozzle_solid.py.snapshot

sha256sum \
  geometry_audit/approach1_runs/wedge-clean-case.snapshot/constant/geometry/nozzleSolid.stl \
  geometry_audit/approach1_runs/make_background_wedge_two_block.py.snapshot \
  geometry_audit/approach1_runs/make_nozzle_solid.py.snapshot \
  > geometry_audit/approach1_runs/phase0.sha256
```

**Gate:** checksum file written; no edits to originals.

---

## Phase 1 — isolate blockMesh from snappy

Do not run snappy here.

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
cd /home/sankara/Projects/coaxial-jet-cfd

rm -rf wedge-isolate-case
cp -a geometry_audit/approach1_runs/wedge-clean-case.snapshot wedge-isolate-case

rm -rf wedge-isolate-case/constant/polyMesh \
       wedge-isolate-case/postProcessing \
       wedge-isolate-case/VTK
rm -f wedge-isolate-case/log.*

python3 tools/make_background_wedge_two_block.py > wedge-isolate-case/system/blockMeshDict

blockMesh -case wedge-isolate-case > wedge-isolate-case/log.blockMesh 2>&1
echo "BLOCKMESH_EXIT=$?"

checkMesh -case wedge-isolate-case \
  -allGeometry -allTopology -meshQuality \
  -nonOrthThreshold 70 -skewThreshold 4 \
  > wedge-isolate-case/log.checkMesh 2>&1
echo "CHECKMESH_EXIT=$?"

echo "--- patch table ---"
grep -n -A15 'Checking patch topology' wedge-isolate-case/log.checkMesh

echo "--- quality ---"
grep -E "Failed|Max skewness|determinant|Concave|interpolation|volume ratio" \
  wedge-isolate-case/log.checkMesh | head -40

echo "--- underdetermined bounds if present ---"
find wedge-isolate-case/postProcessing/checkMesh -name 'underdeterminedCells.vtk' -exec \
  python3 tools/vtk_bounds.py {} \; 2>/dev/null || true
```

**Decision:**

- `BLOCKMESH_EXIT != 0` or determinant failure → cause is `blockMesh` geometry/grading. Go to Phase 2A.
- `BLOCKMESH_EXIT = 0`, `CHECKMESH_EXIT = 0` → cause is snappy solid cutting. Go to Phase 2B.

---

## Phase 2A — blockMesh-side single-variable fixes

Run each attempt in a fresh duplicate. Change exactly one variable, regenerate `blockMeshDict`, run `blockMesh` + `checkMesh` only, and record the result.

Attempt A1: `nr_in 10 -> 12` in `tools/make_background_wedge_two_block.py`.

```bash
cp -a wedge-isolate-case wedge-a1
# edit nr_in = 10 to nr_in = 12 in tools file or a copied generator, then:
python3 tools/make_background_wedge_two_block.py > wedge-a1/system/blockMeshDict
rm -rf wedge-a1/constant/polyMesh wedge-a1/postProcessing
blockMesh -case wedge-a1 > wedge-a1/log.blockMesh 2>&1
checkMesh -case wedge-a1 -allGeometry -allTopology -meshQuality \
  -nonOrthThreshold 70 -skewThreshold 4 > wedge-a1/log.checkMesh 2>&1
grep -E "Failed|determinant|Concave|interpolation|volume ratio" wedge-a1/log.checkMesh | head -30
```

Attempt A2: if A1 fails, revert `nr_in` and change both block grading entries to official `simpleGrading (1 1 1)`.

Attempt A3: if A2 fails, keep `(1 1 1)` and raise `nx 120 -> 140`.

**Stop:** if all three fail, stop and discuss architecture. Do not try a fourth silent patch.

---

## Phase 2B — snappy-side single-variable fixes

Run each attempt in a fresh duplicate. Keep `blockMeshDict` and generator unchanged. Change one variable in the STL/snappy layer, then run full `blockMesh -> snappyHexMesh -> checkMesh`.

Attempt B1: move the block split outside the solid annulus, `rj 0.0400 -> 0.0420` in the generator. Regenerate `blockMeshDict`; run full chain.

Attempt B2: if B1 fails, set `rj = 0.0450` while keeping all other variables fixed.

Attempt B3: if B2 fails, simplify the nozzle inner contour near the inlet by holding the first three upstream inner-radius stations at the inlet value (`0.03935 m`) in `geometry_audit/nozzle_profile.csv`, then regenerate the STL from that profile. This is a geometry-data edit, not a dictionary edit.

**Stop:** if all three fail, stop and discuss architecture.

---

## Phase 3 — full mesh acceptance and freeze

After the chosen single-variable fix passes the full chain:

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
cd /home/sankara/Projects/coaxial-jet-cfd

rm -rf wedge-accepted-case
cp -a <passing-case> wedge-accepted-case

checkMesh -case wedge-accepted-case \
  -allGeometry -allTopology -meshQuality -writeSurfaces -writeSets \
  -nonOrthThreshold 70 -skewThreshold 4 \
  > wedge-accepted-case/log.checkMesh 2>&1

echo "--- patch table ---"
grep -n -A15 'Checking patch topology' wedge-accepted-case/log.checkMesh

echo "--- acceptance ---"
grep -E "Failed|Wedge wedge|Max skewness|determinant|Concave|interpolation|volume ratio" \
  wedge-accepted-case/log.checkMesh | head -40
```

**Acceptance gate:**

- `jet-inlet` present; radial max ≈ 0.0393–0.0400 m; roughly 10 faces.
- `inflow`, `outlet`, `farField`, `axis`, `nozzle-wall`, `wedgeFront`, `wedgeBack` all present.
- Both wedge patches at 2.5°.
- No failed checks; zero underdetermined cells, concave cells, low-weight faces, low-volume-ratio faces.
- `sha256sum` manifest of accepted STL, generator, `blockMeshDict`, `snappyHexMeshDict`, and `checkMesh` log written to `geometry_audit/approach1_runs/accepted.sha256`.

Do not proceed if any gate fails.

---

## Phase 4 — rebuild BASE from official templates and verified fields

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
cd /home/sankara/Projects/coaxial-jet-cfd

TUT=/opt/OpenFOAM/OpenFOAM-13/tutorials/fluid/aerofoilNACA0012Steady

# Retire the invalid jetless BASE.
mv cases/BASE cases/BASE_invalid_no_jet

rm -rf cases/BASE_v2
mkdir -p cases/BASE_v2/{0,constant,system}

# Accepted mesh and geometry from the accepted wedge case.
cp -a wedge-accepted-case/constant/polyMesh cases/BASE_v2/constant/
cp -a wedge-accepted-case/constant/geometry cases/BASE_v2/constant/

# Official steady-RANS solver dictionaries.
cp "$TUT/system/controlDict" cases/BASE_v2/system/
cp "$TUT/system/fvSchemes" cases/BASE_v2/system/
cp "$TUT/system/fvSolution" cases/BASE_v2/system/
cp "$TUT/system/functions" cases/BASE_v2/system/

# Official thermo/turbulence models, with Sutherland values from an official tutorial.
cp "$TUT/constant/physicalProperties" cases/BASE_v2/constant/
cp "$TUT/constant/momentumTransport" cases/BASE_v2/constant/

# Known-good verified fields from the previous BASE (correct headers/dimensions/values).
cp cases/BASE_invalid_no_jet/0/{p,T,U,k,omega,nut,alphat} cases/BASE_v2/0/

# meshQualityDict from official template.
MQ=$(find "$WM_PROJECT_DIR/etc/templates" -path '*compressibleInflowOutflow/system/meshQualityDict' | head -1)
test -n "$MQ" && cp "$MQ" cases/BASE_v2/system/
```

Then apply targeted value edits with a Python script using assertions:

- `controlDict`: `solver fluid`, `endTime 80000`, `writeInterval 5000`, `purgeWrite 2`.
- `fvSchemes`: keep official steady schemes unchanged.
- `fvSolution`: keep official solver settings; set `nNonOrthogonalCorrectors` to 0 only if accepted mesh has low non-orthogonality; otherwise 1.
- `physicalProperties`: keep `hePsiThermo`, `pureMixture`, `hConst`, `perfectGas`, `sensibleEnthalpy`; change `transport const` to `sutherland` and copy `As`/`Ts` from `shockFluid/diffuserIntake/constant/physicalProperties`.
- `momentumTransport`: `simulationType RAS; model kOmegaSST; turbulence on;`.
- `functions`: copy official `#includeFunc MachNo` and `#includeFunc residuals`; add `#includeFunc yPlus`; add three `patchFlowRate` includes for `jet-inlet`, `inflow`, `outlet` using official syntax. Remove force-coefficient include.

Field BCs must match the verified table in `08_smc017_lookup.md` and the steady-outlet rule in `07_execution_plan.md`:

| Patch | U | p | T | k | omega |
|---|---|---|---|---|---|
| `jet-inlet` | fixedValue `(746.4 0 0)` | fixedValue `99280` | fixedValue `521.9` | fixedValue `334.3` | fixedValue `8.06e5` |
| `inflow` | fixedValue `(3.41 0 0)` | fixedValue `99280` | fixedValue `288.9` | fixedValue `6.965e-3` | fixedValue `46.5` |
| `farField` | same ambient as `inflow` | same | same | same | same |
| `outlet` | zeroGradient | fixedValue `99280` | zeroGradient | zeroGradient | zeroGradient |
| `nozzle-wall` | noSlip | zeroGradient | zeroGradient | kqRWallFunction | omegaWallFunction |
| `axis` | symmetry | symmetry | symmetry | symmetry | symmetry |
| `wedgeFront`/`wedgeBack` | wedge | wedge | wedge | wedge | wedge |

`nut` and `alphat` keep `calculated` at inlets/outlet and official wall functions at `nozzle-wall`.

**Preflight gate before any run:**

```bash
echo "--- dimensions ---"
for f in p T U k omega nut alphat; do
  echo "[$f]"; foamDictionary -entry dimensions -value cases/BASE_v2/0/$f
done

echo "--- stray top-level boundaryField entries ---"
grep -rn '^boundaryField\.' cases/BASE_v2/0 || echo none

echo "--- waveTransmissive in steady BASE ---"
grep -rn 'waveTransmissive' cases/BASE_v2/0 || echo none

echo "--- patch names ---"
grep -n -A3 '^boundaryField' cases/BASE_v2/0/U | head -40
```

Expected dimensions: `p [1 -1 -2]`, `U [0 1 -1]`, `T [0 0 0 1]`, `k [0 2 -2]`, `omega [0 0 -1]`, `nut [0 2 -1]`, `alphat [1 -1 -1]`.

---

## Phase 5 — parallel smoke and full BASE

Copy official `decomposeParDict`, change only `numberOfSubdomains` to 2:

```bash
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
cd /home/sankara/Projects/coaxial-jet-cfd

DPT=/opt/OpenFOAM/OpenFOAM-13/etc/templates/nonConformalCHT/system/decomposeParDict
cp "$DPT" cases/BASE_v2/system/decomposeParDict
python3 - <<'PY'
from pathlib import Path
p = Path("cases/BASE_v2/system/decomposeParDict")
s = p.read_text()
old = "numberOfSubdomains  4;"
assert old in s
p.write_text(s.replace(old, "numberOfSubdomains  2;"))
print("decomposeParDict set to 2 subdomains")
PY

# 100-iteration smoke in a duplicate.
rm -rf cases/BASE_v2_smoke
cp -a cases/BASE_v2 cases/BASE_v2_smoke
python3 - <<'PY'
from pathlib import Path
import re
p = Path("cases/BASE_v2_smoke/system/controlDict")
s = p.read_text()
s = re.sub(r"^endTime\s+[^;]*;", "endTime         100;", s, count=1, flags=re.M)
s = re.sub(r"^writeInterval\s+[^;]*;", "writeInterval   100;", s, count=1, flags=re.M)
p.write_text(s)
PY

decomposePar -case cases/BASE_v2_smoke > cases/BASE_v2_smoke/log.decomposePar 2>&1
mpirun -np 2 foamRun -parallel -case cases/BASE_v2_smoke -solver fluid \
  > cases/BASE_v2_smoke/log.foamRun 2>&1

echo "--- smoke fatal/nan ---"
grep -E "FOAM FATAL|FOAM Warning|nan|NaN|inf" cases/BASE_v2_smoke/log.foamRun | head -30 || true

echo "--- smoke model active ---"
grep -iE "kOmegaSST|RAS|turbulence|nut" cases/BASE_v2_smoke/log.foamRun | head -30 || true

echo "--- smoke residual tail ---"
grep -E "Solving for" cases/BASE_v2_smoke/log.foamRun | tail -40
```

**Smoke gate:** no fatal/NaN, SST active, fluxes written, max Ux near jet inlet ≈746 m/s, T near jet inlet ≈521.9 K. If this fails, stop and report; do not start full BASE.

Full BASE:

```bash
decomposePar -case cases/BASE_v2 > cases/BASE_v2/log.decomposePar 2>&1
nohup mpirun -np 2 foamRun -parallel -case cases/BASE_v2 -solver fluid \
  > cases/BASE_v2/log.foamRun 2>&1 &
echo $! > cases/BASE_v2/run.pid
```

After completion:

```bash
reconstructPar -case cases/BASE_v2 > cases/BASE_v2/log.reconstructPar 2>&1
```

---

## Phase 6 — stop rule and freeze

Stop BASE when all hold over final 500 iterations:

- residuals < 1e-5 or documented scaling exception with stable physical monitors;
- mass imbalance < 0.5% from `mfJet`, `mfInflow`, `mfOutlet`;
- QoI drift < 1% for core length and centreline Mach at fixed stations;
- cap 80000 reached first → record as not converged.

Freeze: tag mesh, solver, properties, turbulence, BCs, schemes, solution, verification results; write manifest. Only then authorize post-processing modules A/B/C/G.

## Definition of done

- Accepted wedge mesh with real `jet-inlet` and clean `checkMesh`.
- BASE_v2 built from official/template-derived dictionaries and verified fields.
- Parallel smoke passes with jet values present in the field.
- Full BASE reaches the stop rule or is documented as capped/not converged.
- Baseline frozen before post-processing.
