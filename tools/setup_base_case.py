from pathlib import Path
import textwrap

case = Path("cases/BASE")
for d in ("0", "constant", "system"):
    (case / d).mkdir(parents=True, exist_ok=True)

BANNER = r"""/*--------------------------------*- C++ -*----------------------------------*\
|  OpenFOAM dictionary                                                       |
\*---------------------------------------------------------------------------*/
"""

def header(obj, cls="dictionary"):
    return BANNER + f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    object      {obj};
}}
// ************************************************************************* //

"""

def w(rel, text, cls="dictionary", obj=None):
    if obj is None:
        obj = Path(rel).name
    (case / rel).write_text(header(obj, cls) + textwrap.dedent(text).lstrip())

w("system/controlDict", """
application     foamRun;
solver          fluid;

startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         80000;
deltaT          1;

writeControl    timeStep;
writeInterval   5000;
purgeWrite      2;
writeFormat     ascii;
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   8;
runTimeModifiable true;
adjustTimeStep  no;

""")

w("constant/physicalProperties", """
thermoType
{
    type            hePsiThermo;
    mixture         pureMixture;
    transport       sutherland;
    thermo          hConst;
    equationOfState perfectGas;
    specie          specie;
    energy          sensibleEnthalpy;
}

mixture
{
    specie
    {
        molWeight       28.9;
    }
    thermodynamics
    {
        Cp              1005;
        Hf              0;
    }
    transport
    {
        As              1.458e-06;
        Ts              110.4;
        Pr              0.71;
    }
}
""")

w("constant/momentumTransport", """
simulationType  RAS;

RAS
{
    model           kOmegaSST;
    turbulence      on;
    printCoeffs     on;
}
""")

w("system/functions", """
#include "MachNo"
#include "yPlus"
#include "mfJet"
#include "mfInflow"
#include "mfOutlet"
""")

w("system/MachNo", """
type            MachNo;
libs            ("libfieldFunctionObjects.so");
writeControl    timeStep;
writeInterval   5000;
log             false;
""")

w("system/yPlus", """
type            yPlus;
libs            ("libfieldFunctionObjects.so");
writeControl    timeStep;
writeInterval   5000;
log             true;
""")

for name, patch in (("mfJet", "jet-inlet"), ("mfInflow", "inflow"), ("mfOutlet", "outlet")):
    w(f"system/{name}", f"""
type            surfaceFieldValue;
libs            ("libfieldFunctionObjects.so");
fields          (phi);
operation       sum;
regionType      patch;
name            {patch};
log             true;
writeFields     false;
""")

w("0/U", """
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (10 0 0);
boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform (746.4 0 0);
    }
    inflow
    {
        type            fixedValue;
        value           uniform (3.41 0 0);
    }
    outlet
    {
        type            waveTransmissive;
        phi             phi;
        rho             rho;
        gamma           1.4;
        lInf            0.01;
        fieldInf        (0 0 0);
        value           uniform (0 0 0);
    }
    nozzle-wall
    {
        type            noSlip;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volVectorField")

w("0/p", """
dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 99280;
boundaryField
{
    jet-inlet
    {
        type            fixedValue;
        value           uniform 99280;
    }
    inflow
    {
        type            fixedValue;
        value           uniform 99280;
    }
    outlet
    {
        type            waveTransmissive;
        phi             phi;
        rho             rho;
        gamma           1.4;
        lInf            0.01;
        fieldInf        99280;
        value           uniform 99280;
    }
    nozzle-wall
    {
        type            zeroGradient;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volScalarField")

w("0/T", """
dimensions      [0 0 0 1 0 0 0];
internalField   uniform 300;
boundaryField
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
    outlet
    {
        type            waveTransmissive;
        phi             phi;
        rho             rho;
        gamma           1.4;
        lInf            0.01;
        fieldInf        288.9;
        value           uniform 288.9;
    }
    nozzle-wall
    {
        type            zeroGradient;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volScalarField")

w("0/k", """
dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 1;
boundaryField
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
    outlet
    {
        type            zeroGradient;
    }
    nozzle-wall
    {
        type            kqRWallFunction;
        value           uniform 0;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volScalarField")

w("0/omega", """
dimensions      [0 0 -1 0 0 0 0];
internalField   uniform 100;
boundaryField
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
    outlet
    {
        type            zeroGradient;
    }
    nozzle-wall
    {
        type            omegaWallFunction;
        value           uniform 0;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volScalarField")

w("0/nut", """
dimensions      [0 2 -1 0 0 0 0];
internalField   uniform 1e-04;
boundaryField
{
    jet-inlet
    {
        type            calculated;
        value           uniform 1e-04;
    }
    inflow
    {
        type            calculated;
        value           uniform 1e-04;
    }
    outlet
    {
        type            calculated;
        value           uniform 1e-04;
    }
    nozzle-wall
    {
        type            nutkWallFunction;
        value           uniform 0;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volScalarField")

w("0/alphat", """
dimensions      [0 2 -1 0 0 0 0];
internalField   uniform 1e-05;
boundaryField
{
    jet-inlet
    {
        type            calculated;
        value           uniform 1e-05;
    }
    inflow
    {
        type            calculated;
        value           uniform 1e-05;
    }
    outlet
    {
        type            calculated;
        value           uniform 1e-05;
    }
    nozzle-wall
    {
        type            alphatWallFunction;
        value           uniform 0;
    }
    axis
    {
        type            symmetry;
    }
    wedgeFront
    {
        type            wedge;
    }
    wedgeBack
    {
        type            wedge;
    }
}
""", cls="volScalarField")

print("Wrote headed dictionaries and fields into cases/BASE")