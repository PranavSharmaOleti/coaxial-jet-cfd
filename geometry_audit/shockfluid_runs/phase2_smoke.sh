#!/bin/bash
# Short 2-rank shockFluid + SST smoke on the fresh exit-plane case.
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

SRC=cases/SHOCK_SST
CASE=cases/SHOCK_SST_smoke
rm -rf "$CASE"
cp -a "$SRC" "$CASE"

python3 - <<'PY'
from pathlib import Path
p = Path("cases/SHOCK_SST_smoke/system/controlDict")
s = p.read_text()
for old, new in [("endTime         0.02;", "endTime         0.005;"),
                 ("writeInterval   0.002;", "writeInterval   0.001;")]:
    assert s.count(old) == 1, f"missing {old!r}"
    s = s.replace(old, new)
p.write_text(s)
print("SMOKE controlDict: endTime=0.005, writeInterval=0.001")
PY

decomposePar -case "$CASE" > "$CASE/log.decomposePar" 2>&1
echo "DECOMPOSE_EXIT=$?"

set +e
mpirun -np 2 foamRun -parallel -case "$CASE" -solver shockFluid > "$CASE/log.foamRun" 2>&1
RUN_EXIT=$?
set -e
echo "RUN_EXIT=$RUN_EXIT"

echo "--- fatal/nan ---"
grep -a -E "FOAM FATAL|nan|NaN|inf" "$CASE/log.foamRun" | head -20 || true
echo "--- model active ---"
grep -a -iE "Using LTS|kOmegaSST|fluxScheme|Kurganov" "$CASE/log.foamRun" | head -20 || true
echo "--- last residuals / Courant ---"
grep -a -E "Solving for|Courant Number|Time = " "$CASE/log.foamRun" | tail -40 || true
echo "--- function objects ---"
find "$CASE/postProcessing" -maxdepth 3 -type f -name '*.dat' 2>/dev/null | head -20 || true

if [ "$RUN_EXIT" -ne 0 ]; then
  echo "STOP: solver did not complete; tail:"
  tail -50 "$CASE/log.foamRun"
  exit 1
fi
