"""Verify exact decoded derivatives and original source provenance before native reuse."""
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]);pins={"red-fox":["723899724003ed76eb680c4cdd8df96edccdf7c00e90967d901bf7b08c735939","b2d33248fc585e6846efc92c5c0cf573af5f65446fcc055664bbd22fe5ebb40c","48abdd89b2324520a9b0c5902ead5b9511599af0f127451b0d848318278d34b8"],"roe-deer":["2f427a8e02dc50daa88762a50303bbdad4f1594a47c75ee0ccc04a9634b735b4","251068f0519c7133ccc49c9f5e2a286307c95de36591107528681ddbb43494c9","6a834cb26c2da592054e1c5b43576a42e1a8a01e39f2ad6f778267a0a38cce32"]}
source=json.loads(Path("battles/rome/009-teutoburg-forest/art/external-source-pins.json").read_text())["assets"]
for species,rows in pins.items():
    for i,pin in enumerate(rows):
        p=root/species/f"lod{i}"
        r=json.loads((p/"receipt.json").read_text())
        if r["species"]!=species or r["lod"]!=i or r["source_sha256"]!=source[species][f"lod{i}.glb"]:raise ValueError("Wrong original source")
        if r["decoded_sha256"]!=pin or hashlib.sha256((p/"decoded.glb").read_bytes()).hexdigest()!=pin:raise ValueError("Changed derivative")
        for j,im in enumerate(r["textures"]):
            if hashlib.sha256((p/f"texture-{j}.png").read_bytes()).hexdigest()!=im["png_sha256"]:raise ValueError("Changed source texture derivative")
print("Verified all six exact decoded derivatives")
