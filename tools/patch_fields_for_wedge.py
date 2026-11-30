import re
import glob

WEDGE_BLOCK = """    wedgeFront
    {
        type            wedge;
    }

    wedgeBack
    {
        type            wedge;
    }
"""

for path in sorted(glob.glob("wedge-case/0/*")):
    s = open(path).read()

    # Remove the old slab front/back patch block
    s = re.sub(
        r"\n\s*frontAndBackPlanes\s*\{[^}]*\}\s*\n",
        "\n",
        s,
        flags=re.S,
    )

    # Insert wedge patches before setConstraintTypes
    s = s.replace(
        '    #includeEtc "caseDicts/setConstraintTypes"',
        WEDGE_BLOCK + '\n    #includeEtc "caseDicts/setConstraintTypes"',
    )

    # inflow must be a far-field patch, not a wall (mesh-level type is set in blockMeshDict)
    open(path, "w").write(s)
    print("patched", path)
