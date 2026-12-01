"""Independent, original regional leaf-morphology studies, not species-certified trees.
Reuse the validated metre-scale branch topology; no change to production forest pins.
"""
import argparse,math,random
from pathlib import Path
import studio,art,forest_candidates as f
# Normalized silhouette half-width and axial position, from blade base to apex.
# Oak lobes, beech smooth elliptical, birch triangular serrations, alder rounded
# with a shallow apical notch, hazel broad cordate. Design approximations.
SPECIES={
"oak":{"latin":"Quercus robur","height":16.0,"length":(.075,.135),"ratio":.58,"side":[(.12,.24),(.24,.46),(.30,.23),(.42,.53),(.49,.28),(.61,.50),(.69,.25),(.81,.36),(.91,.15)],"tip":1.0,"color":(.15,.30,.07),"habitat":"mixed broadleaf upland candidate"},
"beech":{"latin":"Fagus sylvatica","height":18.0,"length":(.055,.105),"ratio":.57,"side":[(.12,.19),(.26,.37),(.42,.49),(.60,.48),(.78,.35),(.90,.19)],"tip":1.0,"color":(.13,.32,.065),"habitat":"mixed broadleaf upland candidate"},
"birch":{"latin":"Betula pendula","height":14.0,"length":(.035,.075),"ratio":.76,"side":[(.10,.24),(.20,.49),(.25,.35),(.33,.47),(.40,.30),(.49,.35),(.57,.22),(.66,.25),(.75,.12),(.84,.14)],"tip":1.0,"color":(.19,.38,.085),"habitat":"regional pioneer comparator"},
"alder":{"latin":"Alnus glutinosa","height":13.0,"length":(.055,.105),"ratio":.79,"side":[(.12,.18),(.25,.34),(.43,.48),(.62,.52),(.79,.42),(.91,.26),(1.0,.12)],"tip":.91,"color":(.11,.27,.065),"habitat":"regional wet-ground comparator"},
"hazel":{"latin":"Corylus avellana","height":6.5,"length":(.065,.115),"ratio":.85,"side":[(.04,.15),(.13,.37),(.25,.49),(.32,.41),(.43,.52),(.53,.42),(.65,.46),(.75,.28),(.86,.24)],"tip":1.0,"color":(.19,.35,.08),"habitat":"regional woodland edge comparator"}
}
def blade_outline(spec):
    return [(0.,0.)]+[(w*spec["ratio"],t) for t,w in spec["side"]]+[(0.,spec["tip"])]+[(-w*spec["ratio"],t) for t,w in reversed(spec["side"])]
def build_tree(name,seed,leaf_count):
    spec=SPECIES[name];wood,original=f.tree(seed,spec["height"],leaf_count)
    result=f.Surface();rng=random.Random(seed+2000);outline=blade_outline(spec)
    if len(original.p)!=leaf_count*18:raise ValueError("Unexpected original leaf topology")
    for i in range(leaf_count):
        offset=i*18;base=original.p[offset];tip=original.p[offset+9]
        axis=f.unit(f.sub(tip,base))
        lateral=f.sub(original.p[offset+1],base)
        side=f.unit(f.sub(lateral,f.mul(axis,f.dot(lateral,axis))))
        normal=f.unit(f.cross(axis,side))
        length=rng.uniform(*spec["length"]);ridge=f.add(f.add(base,f.mul(axis,length*.46)),f.mul(normal,length*.045))
        points=[f.add(f.add(base,f.mul(axis,y*length)),f.mul(side,x*length)) for x,y in outline]
        shade=rng.uniform(.75,1.25);color=tuple(min(1,c*shade) for c in spec["color"])
        uv=[(.5+x,y) for x,y in outline]
        for j in range(len(points)):
            k=(j+1)%len(points)
            fcolor=tuple(c*(.89 if j>=len(points)//2 else 1.) for c in color)
            result.tri(points[j],points[k],ridge,fcolor,(uv[j],uv[k],(.5,.46)))
    return wood,result
def build(out,leaf_count=7200):
    if not 100<=leaf_count<=7200:raise ValueError("Invalid independent species budget")
    out.mkdir(parents=True)
    rows=[]
    for i,(name,spec) in enumerate(SPECIES.items()):
        surfaces=build_tree(name,601+i,leaf_count)
        path=out/(name+".glb");f.glb(path,surfaces);art.glb(path)
        rows.append({"id":name,"latin":spec["latin"],"habitat":spec["habitat"],"file":path.name,"sha256":studio.digest(path),"leaf_count":leaf_count,"leaf_triangles":len(surfaces[1].p)//3,"wood_triangles":len(surfaces[0].p)//3,"nominal_height_m":spec["height"],"outline":blade_outline(spec)})
    record={"status":"regional-leaf-morphology-candidate","source":"https://forest.jrc.ec.europa.eu/en/european-atlas/atlas-download-page/","species":rows,"source_code_sha256":studio.digest(Path(__file__)),"branch_source_sha256":studio.digest(Path(f.__file__)),"historical_approved":False,"visual_approved":False,"production_approved":False,"note":"Original leaf geometry on generic branch architecture; species bark, crown architecture and historical distribution not validated."}
    art.record(out/"species.json",record)
    return record
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--leaf-count",type=int,default=7200);a=p.parse_args();print(build(a.out,a.leaf_count))
