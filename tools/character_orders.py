"""Expand episode cast budget into independently seeded, resumable concept work orders."""
import argparse,json,math,random
from pathlib import Path
import studio,cast_plan,art

def head_appearances(folder, families):
    path = folder / "art" / "appearance.json"
    if not path.is_file():
        return {}
    profile = studio.read(path)
    if profile["schema"] != 1 or profile["episode"] != folder.name:
        raise ValueError("Invalid episode appearance profile")
    axes = tuple(profile["face_axes"].items())
    if not axes or any(len(values) < 2 or len(set(values)) != len(values) for _, values in axes):
        raise ValueError("Appearance axes require distinct choices")
    sources = profile["sources"]
    grooms = profile["grooms"]
    restricted = profile["restricted_references"]
    if grooms.keys() & restricted.keys():
        raise ValueError("Restricted grooms cannot be assigned automatically")
    for reference in (*grooms.values(), *restricted.values()):
        if any(source not in sources for source in reference["sources"]):
            raise ValueError("Unknown grooming reference")

    population = sum(family["heads"] for family in families)
    variants = iter(random.Random(308).sample(range(math.prod(len(values) for _, values in axes)), population))
    result = {}
    for family in families:
        name = family["id"]
        palette = profile["role_grooms"][name].copy()
        if not palette or any(key not in grooms for key in palette) or len(set(palette)) != len(palette):
            raise ValueError("Invalid role groom palette: " + name)
        shuffle = random.Random("teutoburg-grooms:" + name)
        shuffle.shuffle(palette)
        beard = profile["facial_hair"].copy()
        shuffle.shuffle(beard)
        for index in range(family["heads"]):
            variant = next(variants)
            face = {}
            for axis, values in axes:
                variant, choice = divmod(variant, len(values))
                face[axis] = values[choice]
            groom = palette[index % len(palette)]
            result[f"{name}-head-{index + 1:02d}"] = {
                "face": face,
                "groom": groom,
                "groom_direction": grooms[groom]["direction"],
                "groom_basis": grooms[groom]["basis"],
                "facial_hair": beard[index % len(beard)],
                "groom_sources": {key: sources[key] for key in grooms[groom]["sources"]},
                "scope": profile["scope"],
            }
    return result

def jobs(folder):
    p=cast_plan.plan(folder);e=studio.read(folder/"art"/"character-evidence.json")
    if e["schema"]!=1 or not e["sources"]:raise ValueError("Missing evidence")
    appearances = head_appearances(folder, p["families"])
    result=[]
    def add(ident,kind,family,i,direction,hero=False):
        appearance = appearances.get(ident)
        row = {"id":ident,"seed":10000+len(result),"prompt":direction,
               "asset_kind":kind,"family":family,"hero_upgrade":hero,"index":i}
        if appearance:
            row.update(appearance=appearance, evidence=appearance["scope"],
                       evidence_ids=list(appearance["groom_sources"]))
        else:
            row["prompt"] += " "+e["rules"][family]+" Museum-quality photographic reference, isolated neutral background, no lettering, no weapon in frame."
            row.update(evidence=e["uncertainty"],evidence_ids=[s["id"] for s in e["sources"]])
        result.append(row)
    for f in p["families"]:
        family=f["id"]
        for kind,number in (("body",f["bodies"]),("head",f["heads"]),("wardrobe",f["wardrobes"])):
            for i in range(1,number+1):
                ident=f"{family}-{kind}-{i:02d}"
                if kind=="body":
                    prompt="Full body adult male anatomical reference in modest plain fitted linen undergarment, neutral A pose, feet visible, realistic human proportions, no armor; varied build and age, no exaggerated musculature."
                elif kind=="head":
                    prompt="Head and neck portrait, neutral expression, visible ears, natural pores, realistic age variation, varied facial morphology and hair, no headwear, no modern grooming."
                    if ident in appearances:
                        appearance = appearances[ident]
                        face = appearance["face"]
                        direction = ", ".join(face[key] for key in (
                            "age", "face_shape", "nose", "eyes", "iris", "skin_detail"
                        ))
                        prompt = (
                            f"Anonymous head and neck portrait, neutral expression, {direction}. "
                            f"Complexion {face['complexion']}. Hair {face['hair_color']}, "
                            f"{face['hair_texture']}. {appearance['groom_direction']}. "
                            f"Facial hair {appearance['facial_hair']}. Natural skin and facial asymmetry. "
                            "Plain neutral background, no headwear, lettering or equipment."
                        )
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
    report = {"schema":1,"episode":folder.name,"jobs":rows,
              "cast_sha256":studio.digest(folder/"art"/"cast.json"),
              "evidence_sha256":studio.digest(folder/"art"/"character-evidence.json")}
    profile = folder / "art" / "appearance.json"
    if profile.is_file():
        report["appearance_sha256"] = studio.digest(profile)
    art.record(out/"character-orders.json", report)
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print("Exported",len(export(studio.episode_folder(a.episode),a.out.resolve()/a.episode)),"candidate art orders")
