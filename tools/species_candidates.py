"""Independent, original regional leaf-morphology studies, not species-certified trees.
Original species-shaped crown and leaf meshes; no change to production forest pins.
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
CROWNS={
"oak":dict(stems=1,start=.24,spread=.37,radius=.037,rise=.075,branches=17,bark=(.20,.16,.12),ridge=.19),
"beech":dict(stems=1,start=.30,spread=.29,radius=.029,rise=.11,branches=18,bark=(.41,.40,.37),ridge=.035),
"birch":dict(stems=1,start=.38,spread=.20,radius=.016,rise=.065,branches=19,bark=(.72,.70,.65),ridge=.05),
"alder":dict(stems=1,start=.30,spread=.24,radius=.025,rise=.12,branches=15,bark=(.22,.20,.18),ridge=.13),
"hazel":dict(stems=5,start=.18,spread=.23,radius=.015,rise=.13,branches=7,bark=(.35,.30,.25),ridge=.055)
}
def blade_outline(spec):
    # Round lobes rather than using sawtooth oak silhouettes. Retain birch teeth.
    side=spec["side"]
    if spec["latin"]=="Corylus avellana":
        side=[(.015,.18),(.018,.30),(.075,.43),(.18,.52),(.29,.51),(.41,.47),(.55,.43),(.70,.34),(.83,.20),(.93,.10)]
        base=(0.,.09)
    else:base=(0.,0.)
    ring=[base]+[(w*spec["ratio"],t) for t,w in side]+[(0.,spec["tip"])]+[(-w*spec["ratio"],t) for t,w in reversed(side)]
    if spec["latin"] in ("Quercus robur","Fagus sylvatica","Alnus glutinosa","Corylus avellana"):
        refined=[]
        for i,a in enumerate(ring):
            b=ring[(i+1)%len(ring)]
            refined.extend(((.78*a[0]+.22*b[0],.78*a[1]+.22*b[1]),(.22*a[0]+.78*b[0],.22*a[1]+.78*b[1])))
        return refined
    return ring

def crown(name,seed,leaf_count,dense=False):
    spec=SPECIES[name];c=CROWNS[name];rng=random.Random(seed);wood=f.Surface();old=f.Surface()
    h=spec["height"];tips=[];segments=[]
    for stem in range(c["stems"]):
        theta=stem*math.tau/c["stems"]+rng.uniform(-.2,.2)
        radial=(math.cos(theta),0,math.sin(theta))
        height=h*(rng.uniform(.70,1.) if c["stems"]>1 else 1.)
        lean=height*(.22 if c["stems"]>1 else rng.uniform(.015,.055))
        radius=h*c["radius"]
        def trunk(t):
            return (radial[0]*(lean*t*t+radius*.16*math.sin(t*8)),height*t,radial[2]*(lean*t*t+radius*.16*math.sin(t*8)))
        ts=[i/12 for i in range(13)]
        wood.tube([trunk(t) for t in ts],[radius*((1-t)**.78+.025+.25*math.exp(-25*t)) for t in ts],16,rng,c["bark"])
        for j in range(c["branches"]):
            v=j/max(1,c["branches"]-1);t=c["start"]+(.91-c["start"])*v
            if dense:t=max(c["start"],min(.94,t+rng.uniform(-.035,.035)))
            angle=j*2.39996+theta+rng.uniform(-.35,.35)
            direction=(math.cos(angle),0,math.sin(angle));side=(-direction[2],0,direction[0])
            # A broad oak crown, narrow birch, dense upright beech, wet-ground alder,
            # and independent outward-growing hazel stems.
            shape=(.65+.35*math.sin(math.pi*v))*(1-.72*v)
            reach=height*c["spread"]*shape*rng.uniform(.8,1.22)
            origin=trunk(t)
            rise=height*c["rise"]*(1-.35*v)
            def branch(u):
                droop=-height*.035*u**3 if name=="birch" else 0.
                return f.add(f.add(f.add(origin,f.mul(direction,reach*u)),f.mul(side,reach*.10*math.sin(math.pi*u))),(0,rise*u**1.6+droop,0))
            wood.tube([branch(k/5) for k in range(6)],[radius*(1-.45*v)*x for x in (.37,.29,.21,.13,.06,.012)],8,rng,c["bark"])
            for k in range(6):
                u=.32+.66*k/5
                if dense:u=max(.24,min(.99,u+rng.uniform(-.09,.09)))
                start=branch(u);a=angle+rng.uniform(-1.2,1.2)
                twig=f.add(start,(math.cos(a)*height*.055,height*rng.uniform(.02,.05),math.sin(a)*height*.055))
                wood.tube([start,twig],[radius*.06,radius*.005],5,rng,c["bark"])
                for k2 in range(3):
                    a2=a+(k2-1)*.7
                    tip=f.add(twig,(math.cos(a2)*height*.021,height*.018,math.sin(a2)*height*.021))
                    wood.tube([twig,tip],[radius*.018,radius*.002],4,rng,c["bark"])
                    tips.append(tip)
                    segments.append((twig,tip))
                    if dense:
                        fork=f.add(twig,f.mul(f.sub(tip,twig),rng.uniform(.3,.75)))
                        off=f.add(fork,(math.cos(a2+.9)*height*.015,height*rng.uniform(.008,.024),math.sin(a2+.9)*height*.015))
                        wood.tube([fork,off],[radius*.008,radius*.0015],4,rng,c["bark"])
                        segments.append((fork,off))
    # Original bark color variation; not photographic or species-certified.
    for i,(x,y,z) in enumerate(wood.p):
        value=math.sin(x*27+z*19+y*2.1)*.5+.5
        band=math.sin(y*42+x*5)*.5+.5
        strength=c["ridge"]
        if name=="birch":strength=.72 if band>.92 else .04
        wood.c[i]=tuple(max(.025,min(1,v*(1-strength*value))) for v in c["bark"])
    for i in range(leaf_count):
        tip=tips[i%len(tips)]
        scale=h*.009
        if dense:
            a,b=segments[i%len(segments)]
            tip=f.add(a,f.mul(f.sub(b,a),rng.uniform(.18,1.0)))
            scale=h*.0065*rng.uniform(.7,1.45)
        old.leaf(f.add(tip,(rng.gauss(0,scale),rng.gauss(0,scale*.8),rng.gauss(0,scale))),rng)
    return wood,old
def build_tree(name,seed,leaf_count,dense=False):
    spec=SPECIES[name];wood,original=crown(name,seed,leaf_count,dense)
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
def build(out,leaf_count=7200,dense=False):
    if not 100<=leaf_count<=(21600 if dense else 7200):raise ValueError("Invalid independent species budget")
    out.mkdir(parents=True)
    rows=[]
    for i,(name,spec) in enumerate(SPECIES.items()):
        if dense and name not in ("oak","beech"):continue
        surfaces=build_tree(name,601+i,leaf_count,dense)
        path=out/(name+".glb");f.glb(path,surfaces);art.glb(path)
        rows.append({"id":name,"latin":spec["latin"],"habitat":spec["habitat"],"file":path.name,"sha256":studio.digest(path),"leaf_count":leaf_count,"leaf_triangles":len(surfaces[1].p)//3,"wood_triangles":len(surfaces[0].p)//3,"nominal_height_m":spec["height"],"outline":blade_outline(spec),"crown":CROWNS[name],"actual_bounds_m":[[min(p[k] for p in surfaces[0].p+surfaces[1].p) for k in range(3)],[max(p[k] for p in surfaces[0].p+surfaces[1].p) for k in range(3)]]})
    record={"crown_policy":"distributed-twig-density-v1" if dense else "original-regional-crown-v2","status":"regional-crown-and-leaf-candidate","source":"https://forest.jrc.ec.europa.eu/en/european-atlas/atlas-download-page/","species":rows,"source_code_sha256":studio.digest(Path(__file__)),"branch_source_sha256":studio.digest(Path(f.__file__)),"historical_approved":False,"visual_approved":False,"production_approved":False,"note":"Original species-directed branch and leaf geometry, procedural bark color only; species bark scans and historical distribution not validated."}
    art.record(out/"species.json",record)
    return record
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--leaf-count",type=int,default=7200);p.add_argument("--dense",action="store_true");a=p.parse_args();print(build(a.out,a.leaf_count,a.dense))
