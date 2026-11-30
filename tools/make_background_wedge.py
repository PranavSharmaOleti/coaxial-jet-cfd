import math

x0 = -0.1998
x1 = 2.032
r_axis = 1e-3
r_split = 0.04935
r_far = 1.524
half = math.radians(2.5)

nx_near = 120
nx_far = nx_near
nr_core = 24
nr_amb = 32

def v(x, r, sgn):
    t = sgn * half
    return (x, r*math.cos(t), r*math.sin(t))

# Radial levels: 0=r_axis, 1=r_split, 2=r_far
rlev = [r_axis, r_split, r_far]

verts = []
# side 0 = theta-, side 1 = theta+
for sgn in (-1, 1):
    for j, r in enumerate(rlev):
        # two x positions: x0, x1
        verts.append(v(x0, r, sgn))
        verts.append(v(x1, r, sgn))

def vid(side, j, i):
    return side*6 + j*2 + i

blocks = []
for j in (0, 1):
    nxc = nx_near if j == 0 else nx_far
    nrc = nr_core if j == 0 else nr_amb
    quad = [
        vid(0,j,0), vid(0,j,1), vid(0,j+1,1), vid(0,j+1,0),
        vid(1,j,0), vid(1,j,1), vid(1,j+1,1), vid(1,j+1,0),
    ]
    grading = "(1 1 1)" if j == 0 else "(1 1.35 1)"
    blocks.append(f"    hex ({' '.join(map(str,quad))}) ({nxc} {nrc} 1) simpleGrading {grading}")

def face(ids):
    return "        (" + " ".join(map(str, ids)) + ")"

jet_inlet = face([vid(0,0,0), vid(0,1,0), vid(1,1,0), vid(1,0,0)])

inflow_faces = [
    face([vid(0,1,0), vid(0,2,0), vid(1,2,0), vid(1,1,0)]),
    face([vid(0,2,0), vid(0,2,1), vid(1,2,1), vid(1,2,0)]),
]

outlet_faces = [
    face([vid(0,0,1), vid(0,1,1), vid(1,1,1), vid(1,0,1)]),
    face([vid(0,1,1), vid(0,2,1), vid(1,2,1), vid(1,1,1)]),
]

axis_faces = [
    face([vid(0,0,0), vid(0,0,1), vid(1,0,1), vid(1,0,0)]),
]

wedge_front = []
wedge_back = []
for j in (0,1):
    wedge_front.append(face([vid(1,j,0), vid(1,j,1), vid(1,j+1,1), vid(1,j+1,0)]))
    wedge_back.append(face([vid(0,j,0), vid(0,j,1), vid(0,j+1,1), vid(0,j+1,0)]))

print("/*--------------------------------*- C++ -*----------------------------------*\\")
print("  =========                 |")
print("  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox")
print("   \\\\    /   O peration     | Website:  https://openfoam.org")
print("    \\\\  /    A nd           | Version:  13")
print("     \\\\/     M anipulation  |")
print("\\*---------------------------------------------------------------------------*/")
print("FoamFile")
print("{")
print("    format      ascii;")
print("    class       dictionary;")
print("    location    \"system\";")
print("    object      blockMeshDict;")
print("}")
print("// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //")
print()
print("convertToMeters 1;")
print()
print("vertices")
print("(")
for p in verts:
    print(f"    ({p[0]:.10g} {p[1]:.10g} {p[2]:.10g})")
print(");")
print()
print("blocks")
print("(")
for b in blocks:
    print(b)
print(");")
print()
print("edges ();")
print()
print("boundary")
print("(")
print("    jet-inlet")
print("    {")
print("        type patch;")
print("        faces")
print("        (")
print(jet_inlet)
print("        );")
print("    }")
print("    inflow")
print("    {")
print("        type patch;")
print("        faces")
print("        (")
for f in inflow_faces:
    print(f)
print("        );")
print("    }")
print("    outlet")
print("    {")
print("        type patch;")
print("        faces")
print("        (")
for f in outlet_faces:
    print(f)
print("        );")
print("    }")
print("    axis")
print("    {")
print("        type symmetry;")
print("        faces")
print("        (")
for f in axis_faces:
    print(f)
print("        );")
print("    }")
print("    wedgeFront")
print("    {")
print("        type wedge;")
print("        faces")
print("        (")
for f in wedge_front:
    print(f)
print("        );")
print("    }")
print("    wedgeBack")
print("    {")
print("        type wedge;")
print("        faces")
print("        (")
for f in wedge_back:
    print(f)
print("        );")
print("    }")
print(");")
print()
print("mergePatchPairs ();")
print()
print("// ************************************************************************* //")
