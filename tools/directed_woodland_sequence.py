"""Integrated three-shot illustrative woodland study, not a battle reconstruction.
Reuse exact validated character geometry; never promote the candidate or change the frozen film.
"""
import argparse,array,math,subprocess
from pathlib import Path
import studio,produce,production_quality as quality,historical_weather as hw
import picture_integrity,render_finish,preview_ambience as ambience
import editorial_continuity as editorial
SOURCE="8d6bb5ee65509ef1df22f7a9a9e163a45f34fa358257b4606f7d544518c3c4e1"
FRAMES=60
ROWS=({"id":"environment","frames":FRAMES},{"id":"human-scale","frames":FRAMES},{"id":"human-detail","frames":FRAMES})
def validate_shots(out):
    reports=[]
    for row in ROWS:
        folder=out/"studies"/row["id"]
        clip=folder/"survey-study.mp4"
        report=studio.read(folder/"acceptance.json")
        quality.validate(report,clip,FRAMES,1920,1080,photographic_review=True,diversity_review=True,grove_review=True,weather_review=True)
        hw.validate_native(report["historical_weather"],report["historical_weather_native"])
        if report["historical_weather"]["id"]!="overcast" or report.get("historical_bounce") or report.get("historical_sky") or report.get("cinematic47"):raise ValueError("Uncommissioned lighting")
        reports.append(report)
    wide,medium,portrait=reports
    for k in ("source_sha256","bounds","context_terrain","forest_candidate","material_candidate","photographic_comparison","botanical_diversity","botanical_diversity_native","grove_distribution","historical_weather"):
        if wide.get(k)!=portrait.get(k) or wide.get(k)!=medium.get(k):raise ValueError("Changed scene source "+k)
    if medium.get("character_candidate")!=portrait.get("character_candidate"):raise ValueError("Character source changed across edit")
    import survey_cinematic
    survey_cinematic.validate_character_framing(medium["composition"],medium["portrait_focus"],False,True)
    survey_cinematic.validate_character_framing(portrait["composition"],portrait["portrait_focus"],False,False)
    if medium["composition"]["coverage_samples"]<FRAMES-2 or not medium.get("historical_weather_native",{}).get("character_materials"):raise ValueError("Incomplete full-body sequence witnesses")
    editorial.validate_cut(wide,medium,portrait,FRAMES)
    editorial.validate_performance(reports,FRAMES)
    actor=portrait.get("character_candidate") or {}
    if wide.get("character_candidate") is not None or actor.get("original_sha256")!=SOURCE or actor.get("textile_candidate",{}).get("source_glb_sha256")!=SOURCE or not actor.get("hair_witness") or not actor.get("eyes"):raise ValueError("Incorrect character source")
    if not portrait.get("portrait_focus") or not portrait.get("historical_weather_native",{}).get("character_materials"):raise ValueError("Missing integrated character witnesses")
    return reports
def assemble(out,ffmpeg="ffmpeg",ffprobe="ffprobe"):
    reports=validate_shots(out)
    if (out/"sequence.mp4").exists():raise ValueError("Preserve existing sequence")
    n=sum(row["frames"] for row in ROWS)*1600
    wind,leaves,events=ambience.synthesize(n)
    raw=editorial.mix_perspective(wind,leaves,ROWS)
    rms=math.sqrt(sum(x*x for x in raw)/len(raw))
    if rms<1:raise ValueError("Silent ambience")
    scale=min(32768*10**(-32/20)/rms,.8*32767/max(abs(x) for x in raw))
    bed=array.array("h",(round(x*scale) for x in raw))
    for name,data in (("wind",wind),("foliage",leaves),("ambience",bed)):ambience.write_pcm(out/(name+".wav"),2,data)
    # Continuous dry-weather room tone across the edit. No fictional footsteps,
    # battle sounds, dialogue, rain or duplicated footage.
    listing=out/"concat.txt"
    listing.write_text("".join("file 'studies/"+r["id"]+"/survey-study.mp4'\n" for r in ROWS),encoding="utf-8")
    dest=out/"sequence.mp4"
    subprocess.run([ffmpeg,"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",str(listing),"-i",str(out/"ambience.wav"),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","320k","-ar","48000","-movflags","+faststart",str(dest)],check=True)
    info=produce.check_video(argparse.Namespace(ffprobe=ffprobe),dest,sum(row['frames'] for row in ROWS),1920,1080)
    render_finish.verify_color(next(s for s in info["streams"] if s["codec_type"]=="video"))
    decoded=picture_integrity.verify(dest,out,ROWS,ffmpeg)
    result={"editorial":editorial.cut_receipt(reports,ROWS),"status":"integrated-woodland-human-scale-candidate","frames":sum(row['frames'] for row in ROWS),"audio_samples":n,"source_glb_sha256":SOURCE,"picture_integrity":decoded,"ambience_levels":ambience.levels(bed),"foliage_events":len(events),"shots":[{"id":row["id"],"native_receipt_sha256":studio.digest(out/"studies"/row["id"]/"acceptance.json"),"video_sha256":report["video_sha256"]} for row,report in zip(ROWS,reports)],"files":{p.name:studio.digest(p) for p in sorted(out.iterdir()) if p.is_file()},"historical_approved":False,"visual_approved":False,"listening_approved":False,"publication_approved":False}
    produce.write_json(out/"sequence-review.json",result);print(result,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args();assemble(a.out)
