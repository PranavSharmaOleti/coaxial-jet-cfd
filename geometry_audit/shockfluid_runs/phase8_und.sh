#!/bin/bash
# Build a separate underexpanded shockFluid+SST case from the clean 100k BASE dictionaries.
# Usage: phase8_und.sh CASE_NAME JET_P JET_OMEGA
# Example: phase8_und.sh UND_150_8 150000 1.218e6
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

NAME="$1"
PJET="$2"
OMEGAJET="$3"
test -n "$NAME" && test -n "$PJET" && test -n "$OMEGAJET"

SRC=cases/SHOCK_SST_8_100k
CASE="cases/$NAME"

rm -rf "$CASE"
mkdir -p "$CASE/0" "$CASE/constant" "$CASE/system"
cp -a "$SRC/0/." "$CASE/0/"
cp -a "$SRC/constant/." "$CASE/constant/"
cp -a "$SRC/system/." "$CASE/system/"

python3 - "$NAME" "$PJET" "$OMEGAJET" <<'PY'
from pathlib import Path
import re, sys
name, pjet, omegajet = sys.argv[1], sys.argv[2], sys.argv[3]
case = Path("cases") / name

# Verify source provenance from copied dictionaries.
c = (case / "system/controlDict").read_text()
for key in ("solver          shockFluid;", "startFrom       startTime;",
            "startTime       0;", "endTime         1;",
            "deltaT          1e-05;", "writeInterval   0.05;",
            "writeFormat     ascii;"):
    assert key in c, f"missing controlDict entry: {key}"
f = (case / "system/fvSolution").read_text()
assert "maxDeltaT       1e-06;" in f
d = (case / "system/decomposeParDict").read_text()
assert "numberOfSubdomains  8;" in d

def set_jet_value(field, old_value, new_value):
    p = case / "0" / field
    s = p.read_text()
    m = re.search(r"(jet-inlet\s*\{.*?value\s+uniform\s+)([^;]+)(;)", s, re.S)
    assert m, f"could not find jet-inlet value in {field}"
    assert m.group(2).strip() == old_value, f"unexpected old value in {field}: {m.group(2).strip()!r}"
    s = s[:m.start(2)] + new_value + s[m.end(2):]
    p.write_text(s)

set_jet_value("p", "99280", pjet)
set_jet_value("omega", "8.06e+05", omegajet)

# Verify landed edits.
p = (case / "0/p").read_text()
assert re.search(r"jet-inlet\s*\{.*?value\s+uniform\s+" + re.escape(pjet) + r"\s*;", p, re.S)
o = (case / "0/omega").read_text()
assert re.search(r"jet-inlet\s*\{.*?value\s+uniform\s+" + re.escape(omegajet) + r"\s*;", o, re.S)

# Verify ambient p values unchanged.
for line in ("value           uniform 99280;", "freestreamValue uniform 99280;"):
    assert line in p
print(f"BUILD_OK {name}: p={pjet}, omega={omegajet}")
PY

rm -rf "$CASE"/processor*
decomposePar -case "$CASE" > "$CASE/log.decomposePar" 2>&1
echo "DECOMPOSE_EXIT=$?"

nohup mpirun -np 8 --map-by :OVERSUBSCRIBE foamRun -parallel -case "$CASE" -solver shockFluid \
  > "$CASE/log.foamRun" 2>&1 &
echo $! > "$CASE/run.pid"
echo "$NAME launched on 8 ranks, pid $(cat "$CASE/run.pid")"
