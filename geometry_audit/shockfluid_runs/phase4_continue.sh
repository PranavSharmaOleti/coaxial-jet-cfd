#!/bin/bash
# Continue a freshly built shockFluid+SST case with a longer LTS iteration budget.
# IMPORTANT: decomposePar cleans time dirs according to controlDict, so it must
# run while controlDict still says startFrom startTime / startTime 0.
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

CASE=cases/SHOCK_SST
rm -rf "$CASE"/processor*
decomposePar -case "$CASE" > "$CASE/log.decomposePar_continue" 2>&1
echo "DECOMPOSE_EXIT=$?"

python3 - <<'PY'
from pathlib import Path
p = Path("cases/SHOCK_SST/system/controlDict")
s = p.read_text()
for old, new in [
    ("startFrom       startTime;", "startFrom       startTime;"),
    ("endTime         0.02;", "endTime         0.2;"),
    ("deltaT          1e-06;", "deltaT          1e-05;"),
    ("writeInterval   0.002;", "writeInterval   0.01;"),
]:
    n = s.count(old)
    assert n == 1, f"expected one match for {old!r}, found {n}"
    s = s.replace(old, new)
p.write_text(s)
print("CONTINUE controlDict: startTime 0, endTime 0.2 label, deltaT 1e-05 label")
PY

nohup mpirun -np 2 foamRun -parallel -case "$CASE" -solver shockFluid \
  > "$CASE/log.foamRun_continue" 2>&1 &
echo $! > "$CASE/run_continue.pid"
echo "CONTINUE launched, pid $(cat "$CASE/run_continue.pid")"
