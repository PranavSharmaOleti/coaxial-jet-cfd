import math

x0 = -0.1998
x1 = 2.032
r_axis = 1e-3
r_far = 1.524
half = math.radians(2.5)
nx = 120
nr = 56
grading = 1.05

def v(x, r, sgn):
    t = sgn * half
    return (x, r*math.cos(t), r*math.sin(t))

verts = []
for sgn in (-1, 1):
    for r in (r_axis, r_far):
        verts.append(v(x0, r, sgn))
        verts.append(v(x1, r, sgn))

def vid(side, j, i):
    return side*4 + j*2 + i

hexv = [
    vid(0,0,0), vid(0,0,1), vid(0,1,1), vid(0,1,0),
    vid(1,0,0), vid(1,0,1), vid(1,1,1), vid(1,1,0),
]

def face(ids):
    return "        (" + " ".join(map(str, ids)) + ")"

inletAll = face([vid(0,0,0), vid(0,1,0), vid(1,1,0), vid(1,0,0)])
outlet   = face([vid(0,0,1), vid(0,1,1), vid(1,1,1), vid(1,0,1)])
farField = face([vid(0,1,0), vid(0,1,1), vid(1,1,1), vid(1,1,0)])
axis     = face([vid(0,0,0), vid(0,0,1), vid(1,0,1), vid(1,0,0)])
front    = face([vid(1,0,0), vid(1,0,1), vid(1,1,1), vid(1,1,0)])
back     = face([vid(0,0,0), vid(0,0,1), vid(0,1,1), vid(0,1,0)])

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
print(f"    hex ({' '.join(map(str,hexv))}) ({nx} {nr} 1) simpleGrading (1 {grading} 1)")
print(");")
print()
print("edges ();")
print()
print("boundary")
print("(")
for name, typ, f in [
    ("inletAll", "patch", inletAll),
    ("outlet", "patch", outlet),
    ("farField", "patch", farField),
    ("axis", "symmetry", axis),
    ("wedgeFront", "wedge", front),
    ("wedgeBack", "wedge", back),
]:
    print(f"    {name}")
    print("    {")
    print(f"        type {typ};")
    print("        faces")
    print("        (")
    print(f)
    print("        );")
    print("    }")
print(");")
print()
print("mergePatchPairs ();")
