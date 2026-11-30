#!/bin/bash
# Full shockFluid + SST run on exactly 2 MPI ranks, starting from the clean BASE.
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

CASE=cases/SHOCK_SST
echo "--- preflight ---"
grep -n -E '^(solver|startFrom|startTime|stopAt|endTime|deltaT|writeInterval|writeFormat)' "$CASE/system/controlDict"
grep -n 'numberOfSubdomains' "$CASE/system/decomposeParDict"
grep -n 'fluxScheme\|default *localEuler' "$CASE/system/fvSchemes"
grep -n 'kOmegaSST' "$CASE/constant/momentumTransport"

rm -rf "$CASE"/processor*
decomposePar -case "$CASE" > "$CASE/log.decomposePar" 2>&1
echo "DECOMPOSE_EXIT=$?"

nohup mpirun -np 2 foamRun -parallel -case "$CASE" -solver shockFluid \
  > "$CASE/log.foamRun" 2>&1 &
echo $! > "$CASE/run.pid"
echo "SHOCK_SST launched, pid $(cat "$CASE/run.pid")"
