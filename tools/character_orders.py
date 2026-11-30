"""Expand episode cast budget into independently seeded, resumable concept work orders."""
import argparse,json
from pathlib import Path
import studio,cast_plan,art

def jobs(folder):
    p=cast_plan.plan(folder);e=studio.read(folder/"art"/"character-evidence.json")
    if e["schema"]!=1 or not e["sources"]:raise ValueError("Missing evidence")
    result=[]
    def add(ident,kind,family,i,direction,hero=False):
        result.append({"id":ident,"seed":10000+len(result),"prompt":direction+" "+e["rules"][family]+" Museum-quality photographic reference, isolated neutral background, no lettering, no weapon in frame.",
                       "evidence":e["uncertainty"],"evidence_ids":[s["id"] for s in e["sources"]],"asset_kind":kind,"family":family,"hero_upgrade":hero,"index":i})
    for f in p["families"]:
        family=f["id"]
        for kind,number in (("body",f["bodies"]),("head",f["heads"]),("wardrobe",f["wardrobes"])):
            for i in range(1,number+1):
                ident=f"{family}-{kind}-{i:02d}"
                if kind=="body":
                    prompt="Full body adult male anatomical reference in modest plain fitted linen undergarment, neutral A pose, feet visible, realistic human proportions, no armor; varied build and age, no exaggerated musculature."
                elif kind=="head":
                    prompt="Head and neck portrait, neutral expression, visible ears, natural pores, realistic age variation, varied facial morphology and hair, no headwear, no modern grooming."
                else:
                    prompt="Full-length clothing reference on neutral standing mannequin, historically informed natural fiber textile, visible seams and drape, front view, no modern fasteners."
                    if family=="roman-legionary":
                        prompt+=" Explore "+("early imperial ring mail." if i%2 else "early Kalkriese-type articulated plate armour; not later Corbridge styling.")
                add(ident,kind,family,i,prompt,kind=="body" and i<=f["hero"])
    for i in range(1,p["animals"]["horse_models"]+1):
        add(f"horse-{i:02d}","horse","horse",i,"Full body side reference of a realistic riding horse, natural coat variation, all four hooves visible, no tack.")
    if len({x["id"] for x in result})!=len(result):raise ValueError("Duplicate asset order")
    return result

def export(folder,out):
    out.mkdir(parents=True,exist_ok=True)
    rows=jobs(folder)
    art.record(out/"character-orders.json",{"schema":1,"episode":folder.name,"jobs":rows,
         "cast_sha256":studio.digest(folder/"art"/"cast.json"),"evidence_sha256":studio.digest(folder/"art"/"character-evidence.json")})
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print("Exported",len(export(studio.episode_folder(a.episode),a.out.resolve()/a.episode)),"candidate art orders")
