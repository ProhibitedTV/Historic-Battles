"""Original metre-scale deciduous tree mesh candidates. Geometry, not historical vegetation evidence."""
import argparse,json,math,random,struct
from pathlib import Path
import studio,art

def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def sub(a,b):return add(a,mul(b,-1))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    n=math.sqrt(sum(x*x for x in a))
    if n<1e-8:raise ValueError("Degenerate geometry")
    return mul(a,1/n)
def basis(axis):
    u=unit(cross(axis,(0,1,0) if abs(axis[1])<0.95 else (1,0,0)))
    return u,cross(axis,u)

class Surface:
    def __init__(self):self.p=[];self.n=[];self.c=[];self.uv=[]
    def tri(self,a,b,c,color,uv=((0,0),(1,0),(0,1)),normals=None):
        normal=unit(cross(sub(b,a),sub(c,a)))
        self.p.extend((a,b,c));self.n.extend(normals if normals is not None else (normal,)*3);self.c.extend((color,)*3);self.uv.extend(uv)
    def tube(self,points,radii,sides,rng,color):
        rings=[];radials=[];previous_u=None
        ridge=[rng.uniform(.86,1.14) for _ in range(sides)]
        for i,(point,radius) in enumerate(zip(points,radii)):
            axis=unit(sub(points[min(i+1,len(points)-1)],points[max(i-1,0)]))
            if previous_u is None:u,v=basis(axis)
            else:
                projected=sub(previous_u,mul(axis,dot(previous_u,axis)))
                u,v=basis(axis) if dot(projected,projected)<1e-8 else (unit(projected),cross(axis,unit(projected)))
            previous_u=u;ring=[];normals=[]
            for j in range(sides):
                angle=2*math.pi*j/sides
                radial=unit(add(mul(u,math.cos(angle)),mul(v,math.sin(angle))))
                ring.append(add(point,mul(radial,radius*ridge[j])));normals.append(radial)
            rings.append(ring);radials.append(normals)
        distance=0.0
        for i in range(len(rings)-1):
            next_distance=distance+math.sqrt(sum(v*v for v in sub(points[i+1],points[i])))
            # Longitudinal bark pattern repeats in physical metre units; seam wraps at circumference.
            repeats=max(1,round(math.tau*max(radii)/0.5))
            for j in range(sides):
                k=(j+1)%sides
                shade=rng.uniform(.77,1.15)
                c=tuple(min(1,x*shade) for x in color)
                a,b,c1,d=rings[i][j],rings[i][k],rings[i+1][j],rings[i+1][k]
                u0=j*repeats/sides;u1=(j+1)*repeats/sides
                v0=distance;v1=next_distance
                self.tri(a,b,c1,c,((u0,v0),(u1,v0),(u0,v1)),(radials[i][j],radials[i][k],radials[i+1][j]));self.tri(b,d,c1,c,((u1,v0),(u1,v1),(u0,v1)),(radials[i][k],radials[i+1][k],radials[i+1][j]))
            distance=next_distance
    def leaf(self,point,rng):
        axis=unit((rng.uniform(-1,1),rng.uniform(-.9,.9),rng.uniform(-1,1)))
        side,_=basis(axis);length=rng.uniform(.09,.19);width=length*rng.uniform(.52,.78)
        # Six-corner blade with a raised midrib and subtly unequal shoulders.
        normal=unit(cross(axis,side));ridge=add(point,mul(normal,length*.065))
        outline=[add(point,mul(axis,-length*.5)),
                 add(add(point,mul(axis,-length*.18)),mul(side,width*.44)),
                 add(add(point,mul(axis,length*.21)),mul(side,width*.52)),
                 add(point,mul(axis,length*.5)),
                 add(add(point,mul(axis,length*.16)),mul(side,-width*.47)),
                 add(add(point,mul(axis,-length*.20)),mul(side,-width*.42))]
        color=(rng.uniform(.09,.24),rng.uniform(.20,.40),rng.uniform(.035,.10))
        uv=[(.5,0),(0,.32),(0,.71),(.5,1),(1,.66),(1,.30)]
        for i in range(6):
            j=(i+1)%6;shade=1.0 if i<3 else .86
            self.tri(outline[i],outline[j],ridge,tuple(v*shade for v in color),(uv[i],uv[j],(.5,.5)))

def tree(seed,height,leaf_count=2400):
    rng=random.Random(seed);wood=Surface();leaves=Surface()
    bark=(.22,.15,.095);form=seed%3;radius=height*rng.uniform(.022,.036);spread=(1.0,1.22,.78)[form];crown_start=(.28,.36,.44)[form]
    lean=(rng.uniform(-.065,.065)*height,0,rng.uniform(-.065,.065)*height)
    def trunk(t):
        return (lean[0]*t+radius*.34*math.sin(t*5),height*t,lean[2]*t+radius*.26*math.sin(t*7))
    points=[trunk(i/10) for i in range(11)]
    wood.tube(points,[radius*(1-t)**.78+.02*radius+(radius*.48*math.exp(-t*30)) for t in (i/10 for i in range(11))],20,rng,bark)
    for j in range(7):
        a=j*math.tau/7+rng.uniform(-.25,.25);direction=(math.cos(a),0,math.sin(a))
        wood.tube([(0,radius*.25,0),add(mul(direction,radius*.9),(0,radius*.09,0)),add(mul(direction,radius*1.7),(0,-radius*.08,0)),add(mul(direction,radius*rng.uniform(2.2,3.5)),(0,-radius*.24,0))],[radius*.32,radius*.20,radius*.09,radius*.012],9,rng,bark)
    tips=[]
    for j in range(15):
        t=crown_start+(.94-crown_start)*j/14
        a=j*2.39996+rng.uniform(-.48,.48);direction=(math.cos(a),0,math.sin(a));side=(-direction[2],0,direction[0])
        reach=height*rng.uniform(.18,.30)*spread*(1-.036*j)
        start=trunk(t)
        def branch(u):
            return add(add(add(start,mul(direction,reach*u)),mul(side,reach*.13*math.sin(u*math.pi))), (0,height*(.05*u+.11*u*u),0))
        wood.tube([branch(i/5) for i in range(6)],[radius*x*(1-.024*j) for x in (.38,.31,.24,.16,.09,.018)],10,rng,bark)
        for k in range(6):
            theta=a+rng.uniform(-1.40,1.40);u=(math.cos(theta),0,math.sin(theta));anchor=branch(.32+.64*k/5)
            tip=add(add(anchor,mul(u,height*rng.uniform(.045,.10))),(0,height*rng.uniform(.025,.085),0))
            mid=add(add(anchor,mul(sub(tip,anchor),.5)),(0,-height*.012,0))
            wood.tube([anchor,mid,tip],[radius*.095,radius*.04,radius*.006],6,rng,bark)
            for n in range(3):
                theta2=theta+(-.8,0,.8)[n]+rng.uniform(-.2,.2)
                twig_anchor=add(mid,mul(sub(tip,mid),n/3))
                twig_tip=add(twig_anchor,(math.cos(theta2)*height*.028,height*rng.uniform(.015,.038),math.sin(theta2)*height*.028))
                wood.tube([twig_anchor,twig_tip],[radius*.025,radius*.003],4,rng,bark)
                tips.append(twig_tip)
    # Distributed small leaf clusters follow 270 actual twig endpoints instead of a sparse crown cloud.
    for i in range(leaf_count):
        tip=tips[i%len(tips)]
        p=add(tip,(rng.gauss(0,height*.013),rng.gauss(0,height*.011),rng.gauss(0,height*.013)))
        leaves.leaf(p,rng)
    return wood,leaves

def irregular_tree(seed,height,leaf_count=2400):
    rng=random.Random(seed);wood=Surface();leaves=Surface()
    bark=(.22,.15,.095);form=seed%3;radius=height*rng.uniform(.022,.036);spread=(1.0,1.22,.78)[form];crown_start=(.28,.36,.44)[form]
    lean=(rng.uniform(-.085,.085)*height,0,rng.uniform(-.085,.085)*height)
    phase=rng.uniform(0,math.tau);sweep=rng.uniform(.45,.9)*radius
    def trunk(t):
        return (lean[0]*t+sweep*(math.sin(t*5+phase)-math.sin(phase))*t,height*t,lean[2]*t+radius*.56*math.sin(t*8)*t)
    levels=(0,.014,.035,.07,.13,.22,.35,.49,.64,.81,1)
    points=[trunk(t) for t in levels]
    wood.tube(points,[radius*((1-t)**.78+.02+.62*math.exp(-t*38))*(1+.045*math.sin(t*19+phase)*min(1,t*12)) for t in levels],20,rng,bark)
    for j in range(7):
        a=j*math.tau/7+rng.uniform(-.37,.37);direction=(math.cos(a),0,math.sin(a));side=(-direction[2],0,direction[0]);reach=rng.uniform(2.4,3.7)*radius
        wood.tube([add(mul(direction,radius*.43),(0,radius*.65,0)),add(mul(direction,reach*.36),(0,radius*.18,0)),add(add(mul(direction,reach*.70),mul(side,radius*.18)),(0,radius*.025,0)),add(mul(direction,reach),(0,-radius*.12,0))],[radius*.37,radius*.25,radius*.105,radius*.012],9,rng,bark)
    tips=[]
    for j in range(15):
        t=min(.95,max(.18,crown_start+(.94-crown_start)*j/14+rng.uniform(-.035,.035)))
        a=j*2.39996+phase+rng.uniform(-.72,.72);direction=(math.cos(a),0,math.sin(a));side=(-direction[2],0,direction[0])
        reach=height*rng.uniform(.14,.34)*spread*(1-.036*j)
        rise=rng.uniform(.09,.21);curve=rng.uniform(-.23,.23);droop=rng.uniform(-.035,.02)
        start=trunk(t)
        def branch(u):
            return add(add(add(start,mul(direction,reach*u)),mul(side,reach*curve*math.sin(u*math.pi))), (0,height*(droop*math.sin(u*math.pi)+rise*u*u),0))
        wood.tube([branch(i/5) for i in range(6)],[radius*x*(1-.024*j) for x in (.43,.32,.23,.15,.075,.014)],10,rng,bark)
        for k in range(6):
            theta=a+rng.uniform(-1.40,1.40);u=(math.cos(theta),0,math.sin(theta));anchor=branch(min(.99,.26+.70*k/5+rng.uniform(-.045,.045)))
            tip=add(add(anchor,mul(u,height*rng.uniform(.045,.10))),(0,height*rng.uniform(.025,.085),0))
            mid=add(add(anchor,mul(sub(tip,anchor),.5)),(0,-height*.012,0))
            wood.tube([anchor,mid,tip],[radius*.095,radius*.04,radius*.006],6,rng,bark)
            for n in range(3):
                theta2=theta+(-.8,0,.8)[n]+rng.uniform(-.2,.2)
                twig_anchor=add(mid,mul(sub(tip,mid),n/3))
                twig_tip=add(twig_anchor,(math.cos(theta2)*height*.028,height*rng.uniform(.015,.038),math.sin(theta2)*height*.028))
                wood.tube([twig_anchor,twig_tip],[radius*.025,radius*.003],4,rng,bark)
                tips.append((twig_anchor,twig_tip))
    # Distributed small leaf clusters follow 270 actual twig endpoints instead of a sparse crown cloud.
    for i in range(leaf_count):
        anchor,tip=tips[i%len(tips)]
        centre=add(anchor,mul(sub(tip,anchor),rng.uniform(.40,1.2)))
        p=add(centre,(rng.gauss(0,height*.008),rng.gauss(0,height*.007),rng.gauss(0,height*.008)))
        leaves.leaf(p,rng)
    return wood,leaves

def glb(path,surfaces,bark=None):
    blob=bytearray();views=[];accessors=[];primitives=[]
    for i,s in enumerate(surfaces):
        attributes={}
        colors=[(1.0,1.0,1.0)]*len(s.p) if bark and i==0 else s.c
        for key,values in (("POSITION",s.p),("NORMAL",s.n),("COLOR_0",colors),("TEXCOORD_0",s.uv)):
            offset=len(blob)
            for v in values:blob.extend(struct.pack("<"+"f"*len(v),*v))
            views.append({"buffer":0,"byteOffset":offset,"byteLength":len(blob)-offset,"target":34962})
            acc={"bufferView":len(views)-1,"componentType":5126,"count":len(values),"type":"VEC2" if key=="TEXCOORD_0" else "VEC3"}
            if key=="POSITION":
                acc.update(min=[min(v[k] for v in values) for k in range(3)],max=[max(v[k] for v in values) for k in range(3)])
            accessors.append(acc);attributes[key]=len(accessors)-1
        primitives.append({"attributes":attributes,"material":i,"mode":4})
    doc={"asset":{"version":"2.0","generator":"Historic Battles original procedural candidates"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],"meshes":[{"primitives":primitives}],
         "materials":[{"name":"Bark","pbrMetallicRoughness":{"metallicFactor":0,"roughnessFactor":.94}},{"name":"Foliage","doubleSided":True,"pbrMetallicRoughness":{"metallicFactor":0,"roughnessFactor":.82}}],
         "buffers":[{"byteLength":len(blob)}],"bufferViews":views,"accessors":accessors}
    if bark:
        images=[];textures=[]
        for name in ("basecolor.png","normal.png","roughness.png"):
            raw=(bark/name).read_bytes();offset=len(blob);blob.extend(raw)
            views.append({"buffer":0,"byteOffset":offset,"byteLength":len(raw)})
            blob.extend(b"\0"*(-len(blob)%4))
            images.append({"bufferView":len(views)-1,"mimeType":"image/png"});textures.append({"source":len(images)-1,"sampler":0})
        doc["images"]=images;doc["textures"]=textures;doc["samplers"]=[{"wrapS":10497,"wrapT":10497}]
        doc["materials"][0]["pbrMetallicRoughness"].update(baseColorTexture={"index":0},metallicRoughnessTexture={"index":2},roughnessFactor=1.0)
        doc["materials"][0]["normalTexture"]={"index":1}
        doc["buffers"][0]["byteLength"]=len(blob)
    data=json.dumps(doc,separators=(",",":")).encode();data+=b" "*(-len(data)%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+8+len(data)+8+len(blob))+struct.pack("<I4s",len(data),b"JSON")+data+struct.pack("<I4s",len(blob),b"BIN\x00")+blob)

def build(out,count=6,leaf_count=7200,bark=None,geometry_policy="dense-twig-crown-v3"):
    if geometry_policy not in ("dense-twig-crown-v3","irregular-architecture-v4"):raise ValueError("Unknown tree geometry policy")
    if not 1<=count<=12 or not 100<=leaf_count<=10000:raise ValueError("Invalid candidate budget")
    out.mkdir(parents=True,exist_ok=True);manifest=out/"forest.json"
    bark_record=None
    if bark:
        bark_record=studio.read(bark/"material.json")
        if bark_record["source"]["license"]!="CC0-1.0" or any(studio.digest(bark/name)!=h for name,h in bark_record["files"].items()):raise ValueError("Unverified bark source")
    spec={"geometry_policy":geometry_policy,"bark":bark_record,"count":count,"leaf_count":leaf_count,"code_sha256":studio.digest(Path(__file__))}
    if manifest.exists():
        record=studio.read(manifest)
        if record["spec"]!=spec or any(studio.digest(out/r["file"])!=r["sha256"] for r in record["trees"]):raise ValueError("Existing forest differs; preserve candidate version")
        return record
    if list(out.glob("*.glb")):raise ValueError("Unsealed forest candidate")
    rows=[]
    for i in range(count):
        height=(9.5,12.5,15.5,18.0,11.0,16.5)[i%6];surfaces=(irregular_tree if geometry_policy=="irregular-architecture-v4" else tree)(308+i,height,leaf_count)
        path=out/f"deciduous-{i+1:02d}.glb";tmp=path.with_suffix(".tmp.glb");glb(tmp,surfaces,bark);art.glb(tmp);tmp.replace(path)
        rows.append({"file":path.name,"sha256":studio.digest(path),"nominal_height_m":height,"triangles":sum(len(s.p)//3 for s in surfaces),"leaf_count":leaf_count})
    result={"status":"candidate","spec":spec,"trees":rows,"note":"Original procedural temperate deciduous geometry; not species-validated, scanned or historical ecology evidence."}
    art.record(manifest,result);return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--count",type=int,default=6);p.add_argument("--leaf-count",type=int,default=7200);p.add_argument("--bark",type=Path);p.add_argument("--geometry-policy",choices=("dense-twig-crown-v3","irregular-architecture-v4"),default="dense-twig-crown-v3");a=p.parse_args();print(json.dumps(build(a.out,a.count,a.leaf_count,a.bark,a.geometry_policy),indent=2))
