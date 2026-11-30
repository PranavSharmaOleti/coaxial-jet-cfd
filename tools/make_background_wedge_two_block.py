import math

x0 = -0.1998
x1 = 2.032
r0 = 1e-3
rj = 0.0400
rf = 1.524
half = math.radians(2.5)
nx = 120
nr_in = 10
nr_out = 46

def v(x, r, sgn):
    t = sgn * half
    return (x, r*math.cos(t), r*math.sin(t))

verts = []
for sgn in (-1, 1):
    for r in (r0, rj, rf):
        verts.append(v(x0, r, sgn))
        verts.append(v(x1, r, sgn))

def vid(side, j, i):
    return side*6 + j*2 + i

inner = [vid(0,0,0), vid(0,0,1), vid(0,1,1), vid(0,1,0),
         vid(1,0,0), vid(1,0,1), vid(1,1,1), vid(1,1,0)]

outer = [vid(0,1,0), vid(0,1,1), vid(0,2,1), vid(0,2,0),
         vid(1,1,0), vid(1,1,1), vid(1,2,1), vid(1,2,0)]

def face(ids):
    return "        (" + " ".join(map(str, ids)) + ")"

patches = [
    ("jet-inlet", "patch", [
        face([vid(0,0,0), vid(0,1,0), vid(1,1,0), vid(1,0,0)]),
    ]),
    ("inflow", "patch", [
        face([vid(0,1,0), vid(0,2,0), vid(1,2,0), vid(1,1,0)]),
    ]),
    ("outlet", "patch", [
        face([vid(0,0,1), vid(0,1,1), vid(1,1,1), vid(1,0,1)]),
        face([vid(0,1,1), vid(0,2,1), vid(1,2,1), vid(1,1,1)]),
    ]),
    ("farField", "patch", [
        face([vid(0,2,0), vid(0,2,1), vid(1,2,1), vid(1,2,0)]),
    ]),
    ("axis", "symmetry", [
        face([vid(0,0,0), vid(0,0,1), vid(1,0,1), vid(1,0,0)]),
    ]),
    ("wedgeFront", "wedge", [
        face([vid(1,0,0), vid(1,0,1), vid(1,1,1), vid(1,1,0)]),
        face([vid(1,1,0), vid(1,1,1), vid(1,2,1), vid(1,2,0)]),
    ]),
    ("wedgeBack", "wedge", [
        face([vid(0,0,0), vid(0,0,1), vid(0,1,1), vid(0,1,0)]),
        face([vid(0,1,0), vid(0,1,1), vid(0,2,1), vid(0,2,0)]),
    ]),
]

print("FoamFile")
print("{")
print("    format      ascii;")
print("    class       dictionary;")
print("    location    \"system\";")
print("    object      blockMeshDict;")
print("}")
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
print("    hex (" + " ".join(map(str, inner)) + f") ({nx} {nr_in} 1) simpleGrading (((0.02 0.30 3) (0.98 0.70 1)) 1 1)")
print("    hex (" + " ".join(map(str, outer)) + f") ({nx} {nr_out} 1) simpleGrading (((0.02 0.30 3) (0.98 0.70 1)) 1 1)")
print(");")
print()
print("edges ();")
print()
print("boundary")
print("(")
for name, typ, fs in patches:
    print(f"    {name}")
    print("    {")
    print(f"        type {typ};")
    print("        faces")
    print("        (")
    for f in fs:
        print(f)
    print("        );")
    print("    }")
print(");")
print()
print("mergePatchPairs ();")
