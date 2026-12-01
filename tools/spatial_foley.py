"""Frame-addressed, camera-relative stereo Foley renderer for reviewed picture events.
Coordinates are cinematic scene measurements, not historical positions.
"""
import argparse,array,math
from pathlib import Path
import studio,produce,preview_ambience as audio
RATE=48000
SPF=1600
KINDS={"footstep","cloth","leather","wood","metal"}
def number(x):return type(x) in (int,float) and math.isfinite(x)
def render(picture,events,library,out):
    # A reviewed annotation references the exact decoded picture source.
    # This checks provenance/clock, not whether an annotator's assertion is true.
    p=studio.read(events);receipt=studio.read(library/"sound-receipt.json")
    if p.get("schema")!=1 or p.get("picture_sha256")!=studio.digest(picture) or p.get("fps")!=30 or type(p.get("frames")) is not int or not 1<=p["frames"]<=900:raise ValueError("Changed picture or clock")
    if p.get("review_status")!="picture-events-reviewed" or not isinstance(p.get("reviewer"),str) or not p["reviewer"].strip():raise ValueError("Require explicit picture-event review")
    info=produce.probe(argparse.Namespace(ffprobe="ffprobe"),picture)
    video=[s for s in info["streams"] if s["codec_type"]=="video"]
    if len(video)!=1 or video[0]["avg_frame_rate"]!="30/1" or int(video[0].get("nb_frames",0))!=p["frames"]:raise ValueError("Picture frame mismatch")
    clips={c["kind"]:c for c in receipt["clips"]};n=p["frames"]*SPF
    if not isinstance(p.get("events"),list) or not 1<=len(p["events"])<=256:raise ValueError("Bounded event inventory required")
    mix=array.array("f",[0.])*(n*2);seen=set();applied=[];cache={}
    for e in p["events"]:
        ident=studio.slug(e["id"])
        if ident in seen or e["kind"] not in KINDS or type(e["frame"]) is not int or not 0<=e["frame"]<p["frames"] or not isinstance(e.get("visual_witness"),str) or not e["visual_witness"].strip():raise ValueError("Invalid visual event")
        seen.add(ident);x=e["camera_right_m"];z=e["camera_forward_m"];y=e["camera_up_m"];gain=e["gain_db"]
        if not all(number(v) for v in (x,y,z,gain)) or not -24<=gain<=0 or z<=0:raise ValueError("Invalid source position or gain")
        d=math.sqrt(x*x+y*y+z*z)
        if not .2<=d<=50:raise ValueError("Source distance outside review range")
        c=clips[e["kind"]]
        if e["kind"] not in cache:
            path=library/c["file"]
            if path.name!=c["file"] or studio.digest(path)!=c["sha256"]:raise ValueError("Changed source clip")
            cache[e["kind"]]=audio.read_pcm(path,2,c["samples"])
        src=cache[e["kind"]]
        start=e["frame"]*SPF
        # Align annotated contact to the commissioned source transient.
        onset={"footstep":.18,"cloth":.14,"leather":.22,"wood":.24,"metal":.25}[e["kind"]]
        first=start-round(onset*RATE)
        pan=max(-1.,min(1.,x/d));atten=min(1.,1./d)*10**(gain/20)
        left=math.sqrt((1-pan)/2)*atten;right=math.sqrt((1+pan)/2)*atten
        # Distance low-pass is an illustrative approximation, not an acoustic simulation.
        coeff=1-math.exp(-math.tau*max(1000.,16000./max(1.,d))/RATE);filtered=0.
        for i in range(len(src)//2):
            filtered+=coeff*((src[2*i]+src[2*i+1])*.5-filtered)
            j=first+i
            if 0<=j<n:
                mix[2*j]+=filtered*left;mix[2*j+1]+=filtered*right
        applied.append({"id":ident,"kind":e["kind"],"contact_sample":start,"source_start_sample":first,"distance_m":d,"pan":pan,"left_gain":left,"right_gain":right,"source_sha256":c["sha256"]})
    peak=max(abs(x) for x in mix)
    if peak<1:raise ValueError("Silent event mix")
    scale=min(1.,32767*.75/peak)
    result=array.array("h",(round(x*scale) for x in mix))
    out.mkdir(parents=True,exist_ok=False);audio.write_pcm(out/"foley.wav",2,result)
    report={"status":"spatial-foley-review-candidate","picture_sha256":p["picture_sha256"],"annotation_sha256":studio.digest(events),"library_receipt_sha256":studio.digest(library/"sound-receipt.json"),"frames":p["frames"],"samples":n,"events":applied,"levels":audio.levels(result),"sha256":studio.digest(out/"foley.wav"),"listening_approved":False,"publication_approved":False}
    produce.write_json(out/"foley-review.json",report);return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--picture",type=Path,required=True);p.add_argument("--events",type=Path,required=True);p.add_argument("--library",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();print(render(a.picture,a.events,a.library,a.out))
