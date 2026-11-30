#!/bin/bash
# Rebuild and run with a usable LTS local time step (donor maxDeltaT 2e-08 was ~20 ns).
# Physics, BCs, schemes, mesh unchanged; only PIMPLE maxDeltaT label is raised.
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

CASE=cases/SHOCK_SST
bash geometry_audit/shockfluid_runs/phase1_build.sh > geometry_audit/shockfluid_runs/build.log 2>&1
echo "BUILD_EXIT=$?"

python3 - <<'PY'
from pathlib import Path
p=Path("cases/SHOCK_SST/system/fvSolution")
s=p.read_text()
old="    maxDeltaT       2e-08;"
new="    maxDeltaT       1e-06;"
n=s.count(old); assert n==1, f"expected one maxDeltaT, found {n}"
p.write_text(s.replace(old,new))
print("LTS maxDeltaT 2e-08 -> 1e-06 (time control only)")

p=Path("cases/SHOCK_SST/system/controlDict")
s=p.read_text()
for old,new in [("endTime         0.02;","endTime         0.5;"),
                ("deltaT          1e-06;","deltaT          1e-05;"),
                ("writeInterval   0.002;","writeInterval   0.05;")]:
    n=s.count(old); assert n==1, f"missing {old!r}"
    s=s.replace(old,new)
p.write_text(s)
print("controlDict: endTime 0.5 label = 50000 iterations")
PY

rm -rf "$CASE"/processor*
decomposePar -case "$CASE" > "$CASE/log.decomposePar_lts" 2>&1
echo "DECOMPOSE_EXIT=$?"

nohup mpirun -np 2 foamRun -parallel -case "$CASE" -solver shockFluid \
  > "$CASE/log.foamRun_long" 2>&1 &
echo $! > "$CASE/run_long.pid"
echo "LTS run launched, pid $(cat "$CASE/run_long.pid")"
