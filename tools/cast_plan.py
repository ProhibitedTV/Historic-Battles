"""Deterministic documentary cast inventory; no tactical placements or casualty claims."""
import argparse,json,random
from pathlib import Path
import studio,produce

def plan(folder):
    p=studio.read(folder/"art"/"cast.json")
    if p["schema"]!=1 or p["episode"]!=folder.name:raise ValueError("Invalid cast plan")
    f={studio.slug(x["id"]):x for x in p["families"]}
    if len(f)!=4 or set(f)!={"roman-legionary","roman-auxiliary","roman-cavalry","germanic"}:raise ValueError("Missing role family")
    for row in f.values():
        if any(type(row[k]) is not int or row[k]<1 for k in ("bodies","heads","wardrobes","hero")) or row["hero"]>row["bodies"]:raise ValueError("Invalid asset budget")
    return p

def units(p,germanic=None):
    s=p["scenario"]
    n=s["germanic_strength"] if germanic is None else germanic
    if type(n) is not int or n not in s["germanic_sensitivity"]:raise ValueError("Select declared illustrative coalition scenario")
    return [(f"legio-{i}","roman-legionary",s["roman_legion_strength"]) for i in (17,18,19)]+[(f"aux-{i:02}","roman-auxiliary",s["auxiliary_cohort_strength"]) for i in range(1,7)]+[(f"ala-{i:02}","roman-cavalry",s["cavalry_ala_strength"]) for i in range(1,4)]+[("coalition","germanic",n)]

def cast(p,seed=308,germanic=None):
    families={r["id"]:r for r in p["families"]}
    rng=random.Random(seed)
    for unit,family,count in units(p,germanic):
        f=families[family]
        for i in range(count):
            yield {"id":f"{unit}-{i+1:05d}","unit":unit,"family":family,
                   "body":f"{family}-body-{rng.randrange(1,f['bodies']+1):02d}",
                   "head":f"{family}-head-{rng.randrange(1,f['heads']+1):02d}",
                   "wardrobe":f"{family}-wardrobe-{rng.randrange(1,f['wardrobes']+1):02d}",
                   "variation_seed":rng.getrandbits(32),
                   "mount":f"horse-{rng.randrange(1,p['animals']['horse_models']+1):02d}" if family=="roman-cavalry" else None}

def generate(folder,out,seed,germanic=None):
    p=plan(folder);out.mkdir(parents=True,exist_ok=True)
    people=list(cast(p,seed,germanic))
    rows=out/"cast.jsonl";tmp=rows.with_suffix(".tmp")
    with tmp.open("w",encoding="utf-8",newline="\n") as f:
        for row in people:f.write(json.dumps(row,sort_keys=True)+"\n")
    tmp.replace(rows)
    summary={"status":"illustrative population / not approved models","seed":seed,"plan_sha256":studio.digest(folder/"art"/"cast.json"),
             "cast_sha256":studio.digest(rows),"population":len(people),"units":dict((u,n) for u,_,n in units(p,germanic)),
             "asset_budget":{k:sum(r[k] for r in p["families"]) for k in ("bodies","heads","wardrobes","hero")},
             "horse_models":p["animals"]["horse_models"],"mounted_people":sum(r["mount"] is not None for r in people)}
    produce.write_json(out/"cast-summary.json",summary);return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);p.add_argument("--seed",type=int,default=308);p.add_argument("--germanic",type=int);a=p.parse_args()
    print(json.dumps(generate(studio.episode_folder(a.episode),a.out.resolve()/a.episode,a.seed,a.germanic),indent=2))
