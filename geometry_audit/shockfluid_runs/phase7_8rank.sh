#!/bin/bash
# Reproducibility run of the stable shockFluid+SST case on exactly 8 MPI ranks.
# Physics/BCs/schemes are identical to cases/SHOCK_SST; only decomposition changes.
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

SRC=cases/SHOCK_SST
CASE=cases/SHOCK_SST_8

rm -rf "$CASE"
mkdir -p "$CASE/0" "$CASE/constant" "$CASE/system"
cp -a "$SRC/0/." "$CASE/0/"
cp -a "$SRC/constant/." "$CASE/constant/"
cp -a "$SRC/system/." "$CASE/system/"

python3 - <<'PY'
from pathlib import Path
p = Path("cases/SHOCK_SST_8/system/decomposeParDict")
s = p.read_text()
old = "numberOfSubdomains  2;"
new = "numberOfSubdomains  8;"
n = s.count(old)
assert n == 1, f"expected one numberOfSubdomains, found {n}"
p.write_text(s.replace(old, new))
print("EDIT_OK: decomposeParDict numberOfSubdomains 8")

c = Path("cases/SHOCK_SST_8/system/controlDict").read_text()
for key in ("solver          shockFluid;", "startFrom       startTime;",
            "endTime         0.5;", "deltaT          1e-05;",
            "writeInterval   0.05;", "writeFormat     ascii;"):
    assert key in c, f"missing expected controlDict entry: {key}"

f = Path("cases/SHOCK_SST_8/system/fvSolution").read_text()
assert "maxDeltaT       1e-06;" in f
print("PREFLIGHT_OK: shockFluid, 0.5 label, ASCII, maxDeltaT 1e-06")
PY

rm -rf "$CASE"/processor*
decomposePar -case "$CASE" > "$CASE/log.decomposePar" 2>&1
echo "DECOMPOSE_EXIT=$?"

nohup mpirun -np 8 --map-by :OVERSUBSCRIBE foamRun -parallel -case "$CASE" -solver shockFluid \
  > "$CASE/log.foamRun" 2>&1 &
echo $! > "$CASE/run.pid"
echo "SHOCK_SST_8 launched on 8 ranks, pid $(cat "$CASE/run.pid")"
