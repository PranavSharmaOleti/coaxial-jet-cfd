#!/bin/bash
# Fresh exit-plane C0 jet: shockFluid density-based + kOmegaSST.
# Donors: axisymmetricJet mesh, shockFluid/biconic25-55Run35 LTS control,
# shockFluid/diffuserIntake SST numerics/fields, fluid/angledDuct thermo.
source /opt/OpenFOAM/OpenFOAM-13/etc/bashrc
set -e
cd /home/sankara/Projects/coaxial-jet-cfd

CASE=cases/SHOCK_SST
TPL="$FOAM_ETC/templates/axisymmetricJet"
SFL="$FOAM_TUTORIALS/shockFluid/LadenburgJet60psi"
SLT="$FOAM_TUTORIALS/shockFluid/biconic25-55Run35"
SST="$FOAM_TUTORIALS/shockFluid/diffuserIntake"
THM="$FOAM_TUTORIALS/fluid/angledDuct"
DP="$FOAM_ETC/templates/nonConformalCHT/system/decomposeParDict"
for d in "$TPL" "$SFL" "$SLT" "$SST" "$THM"; do test -d "$d"; done
test -f "$DP"

rm -rf "$CASE"
mkdir -p "$CASE/0" "$CASE/constant" "$CASE/system"

cp "$TPL/system/blockMeshDict" "$CASE/system/"
cp "$TPL/system/extrudeMeshDict" "$CASE/system/"
cp "$SLT/system/controlDict" "$CASE/system/"
cp "$SST/system/fvSchemes" "$CASE/system/"
cp "$SST/system/fvSolution" "$CASE/system/"
cp "$THM/constant/physicalProperties" "$CASE/constant/"
cp "$SST/constant/momentumTransport" "$CASE/constant/"
cp "$DP" "$CASE/system/decomposeParDict"
cp "$FOAM_ETC/templates/compressibleInflowOutflow/system/meshQualityDict" "$CASE/system/"
for f in p T U k omega nut alphat; do cp "$SST/0/$f" "$CASE/0/"; done

cat > "$CASE/system/functions" <<'EOF'
/*--------------------------------*- C++ -*----------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     | Website:  https://openfoam.org
    \\  /    A nd           | Version:  13
     \\/     M anipulation  |
\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       dictionary;
    object      functions;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#includeFunc residuals
#includeFunc MachNo
#includeFunc patchFlowRate(name=jetInletFlow, patch=jet-inlet)
#includeFunc patchFlowRate(name=inflowFlow, patch=inflow)
#includeFunc patchFlowRate(name=outletFlow, patch=outlet)
#includeFunc patchFlowRate(name=farFieldFlow, patch=farField)

// ************************************************************************* //
EOF

python3 - <<'PY'
from pathlib import Path
import re
case = Path("cases/SHOCK_SST")

# Mesh: official template pattern, geometry/patch values only.
p = case / "system/blockMeshDict"
s = p.read_text()
s, n = re.subn(r"(?s)backgroundMesh\s*\{.*?\n\}", """backgroundMesh
{
    length       2.032;
    rA           0.03935;
    rB           1.524;
    lengthCells  200;
    rAcells      12;
    rBcells      48;
}""", s, count=1)
assert n == 1, "backgroundMesh replacement failed"
boundary = """boundary
(
    jet-inlet
    {
        type patch;
        faces ( (0 6 8 2) );
    }
    inflow
    {
        type patch;
        faces ( (2 8 10 4) );
    }
    farField
    {
        type patch;
        faces ( (4 5 11 10) );
    }
    outlet
    {
        type patch;
        faces ( (5 3 9 11) (3 1 7 9) );
    }
    front
    {
        type symmetry;
        faces ( (6 7 9 8) (8 9 11 10) );
    }
    back
    {
        type symmetry;
        faces ( (0 1 3 2) (2 3 5 4) );
    }
);"""
s, n = re.subn(r"(?s)boundary\s*\(.*?\n\);", boundary, s, count=1)
assert n == 1, "boundary replacement failed"
p.write_text(s)

p = case / "system/extrudeMeshDict"
s = p.read_text()
assert "angle           1;" in s
p.write_text(s.replace("angle           1;", "angle           5;"))

# Control: biconic donor already shockFluid/localEuler; set run window.
p = case / "system/controlDict"
s = p.read_text()
for old, new in [
    ("startFrom       latestTime;", "startFrom       startTime;"),
    ("endTime         1e-3;", "endTime         0.02;"),
    ("deltaT          1e-7;", "deltaT          1e-06;"),
    ("writeInterval   5e-5;", "writeInterval   0.002;"),
    ("writeFormat     binary;", "writeFormat     ascii;"),
]:
    assert s.count(old) == 1, f"controlDict missing {old!r}"
    s = s.replace(old, new)
assert "solver          shockFluid;" in s
assert "writeFormat     ascii;" in s
p.write_text(s)

# Schemes: SST donor, switch Euler to localEuler pseudo-time.
p = case / "system/fvSchemes"
s = p.read_text()
assert "default         Euler;" in s
s = s.replace("default         Euler;", "default         localEuler;")
assert "fluxScheme      Kurganov;" in s
p.write_text(s)

# Linear solvers: SST donor + LTS controls from biconic.
p = case / "system/fvSolution"
s = p.read_text()
anchor = "PIMPLE\n{\n"
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + "    maxCo           0.5;\n    maxDeltaT       2e-08;\n")
p.write_text(s)

# Decomposition: 2 ranks.
p = case / "system/decomposeParDict"
s = p.read_text()
assert "numberOfSubdomains  4;" in s
p.write_text(s.replace("numberOfSubdomains  4;", "numberOfSubdomains  2;"))

# Thermo donor: hePsiThermo + hConst + perfectGas + sensibleInternalEnergy.
t = (case / "constant/physicalProperties").read_text()
for key in ("hePsiThermo", "hConst", "perfectGas", "sensibleInternalEnergy", "Cp          1005", "mu          1.82e-05", "Pr          0.71"):
    assert key in t, f"physicalProperties missing {key}"

m = (case / "constant/momentumTransport").read_text()
assert "kOmegaSST" in m

def set_block(name, internal, boundary):
    p = case / "0" / name
    s = p.read_text()
    s, n = re.subn(r"^internalField\s+[^;]+;", f"internalField   {internal};", s, count=1, flags=re.M)
    assert n == 1, f"internalField replacement failed in {name}"
    s, n = re.subn(r"(?s)boundaryField\s*\{.*?\n\}", boundary, s, count=1)
    assert n == 1, f"boundaryField replacement failed in {name}"
    p.write_text(s)

set_block("U", "uniform (0 0 0)", """boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform (746.4 0 0);
    }
    inflow
    {
        type            freestreamVelocity;
        freestreamValue uniform (3.41 0 0);
        value           uniform (3.41 0 0);
    }
    farField
    {
        type            freestreamVelocity;
        freestreamValue uniform (3.41 0 0);
        value           uniform (3.41 0 0);
    }
    outlet
    {
        type            inletOutlet;
        inletValue      uniform (0 0 0);
        value           uniform (0 0 0);
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

set_block("p", "uniform 99280", """boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform 99280;
    }
    inflow
    {
        type            freestreamPressure;
        freestreamValue uniform 99280;
    }
    farField
    {
        type            freestreamPressure;
        freestreamValue uniform 99280;
    }
    outlet
    {
        type            waveTransmissive;
        field           p;
        psi             psi;
        gamma           1.4;
        fieldInf        99280;
        lInf            2.032;
        value           uniform 99280;
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

set_block("T", "uniform 288.9", """boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform 521.9;
    }
    inflow
    {
        type            fixedValue;
        value           uniform 288.9;
    }
    farField
    {
        type            inletOutlet;
        inletValue      uniform 288.9;
        value           uniform 288.9;
    }
    outlet
    {
        type            inletOutlet;
        inletValue      uniform 288.9;
        value           uniform 288.9;
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

set_block("k", "uniform 6.965e-03", """boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform 334.3;
    }
    inflow
    {
        type            fixedValue;
        value           uniform 6.965e-03;
    }
    farField
    {
        type            inletOutlet;
        inletValue      uniform 6.965e-03;
        value           uniform 6.965e-03;
    }
    outlet
    {
        type            inletOutlet;
        inletValue      uniform 6.965e-03;
        value           uniform 6.965e-03;
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

set_block("omega", "uniform 46.5", """boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform 8.06e+05;
    }
    inflow
    {
        type            fixedValue;
        value           uniform 46.5;
    }
    farField
    {
        type            inletOutlet;
        inletValue      uniform 46.5;
        value           uniform 46.5;
    }
    outlet
    {
        type            inletOutlet;
        inletValue      uniform 46.5;
        value           uniform 46.5;
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

set_block("nut", "uniform 0", """boundaryField
{
    jet-inlet
    {
        type            calculated;
        value           uniform 0;
    }
    inflow
    {
        type            calculated;
        value           uniform 0;
    }
    farField
    {
        type            calculated;
        value           uniform 0;
    }
    outlet
    {
        type            calculated;
        value           uniform 0;
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

set_block("alphat", "uniform 0", """boundaryField
{
    jet-inlet
    {
        type            calculated;
        value           uniform 0;
    }
    inflow
    {
        type            calculated;
        value           uniform 0;
    }
    farField
    {
        type            calculated;
        value           uniform 0;
    }
    outlet
    {
        type            calculated;
        value           uniform 0;
    }
    #includeEtc "caseDicts/setConstraintTypes"
}""")

expected = {
    "p": "[1 -1 -2 0 0 0 0]",
    "T": "[0 0 0 1 0 0 0]",
    "U": "[0 1 -1 0 0 0 0]",
    "k": "[0 2 -2 0 0 0 0]",
    "omega": "[0 0 -1 0 0 0 0]",
    "nut": "[0 2 -1 0 0 0 0]",
    "alphat": "[1 -1 -1 0 0 0 0]",
}
for name, dims in expected.items():
    text = (case / "0" / name).read_text()
    assert dims in text, f"wrong dimensions in {name}"
    assert not re.search(r"(?m)^boundaryField\.", text), f"stray top-level boundaryField in {name}"

s = (case / "0" / "U").read_text()
assert "freestreamVelocity" in s and "(746.4 0 0)" in s
s = (case / "0" / "p").read_text()
assert "freestreamPressure" in s and "waveTransmissive" in s
print("BUILD_DICTIONARIES_OK")
PY

blockMesh -case "$CASE" > "$CASE/log.blockMesh" 2>&1
extrudeMesh -case "$CASE" > "$CASE/log.extrudeMesh" 2>&1
checkMesh -case "$CASE" -allGeometry -allTopology -meshQuality -writeSurfaces -writeSets \
  -nonOrthThreshold 70 -skewThreshold 4 > "$CASE/log.checkMesh" 2>&1
echo "CHECKMESH_EXIT=$?"
grep -E "Failed|Wedge wedge|Max skewness|determinant|Concave|interpolation|volume ratio" "$CASE/log.checkMesh" | head -30 || true
