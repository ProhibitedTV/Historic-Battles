"""Render exact-duration, source-attributed historical graphic candidates.
Original typography and abstract diagrams only. No new historical claims, maps,
reconstructed event chronology, simulated footage or final approval.
"""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
import editorial_assembly as assembly, editorial_clock, frame_audit, studio

EPISODE="009-teutoburg-forest"
# Only graphic-only storyboard shots. Do not substitute cards for shots that
# call for characters, landscapes, objects or unresolved credits.
PAGES={
    "source-perspectives":[
        ("The surviving accounts","Two Roman perspectives",
         [("Velleius Paterculus","Wrote close to the events. He had served in the Roman military."),
          ("Cassius Dio","Wrote much later. His account is not an eyewitness chronology.")]),
        ("Reading the record","What the sources can tell us",
         [("Written evidence","Roman accounts preserve context, but reflect Roman assumptions and literary conventions."),
          ("Limits","Neither provides a complete independent record of individual experiences.")])],
    "historical-uncertainty":[
        ("The limits of certainty","Written accounts and archaeology",
         [("Ancient testimony","Cassius Dio provides a later Roman account, not a minute-by-minute eyewitness record."),
          ("Archaeological evidence","Modern investigations can test parts of the written tradition.")]),
        ("Evidence is not reconstruction","What remains unknown",
         [("Documented","Surviving texts and material evidence provide partial historical context."),
          ("Unresolved","Individual experiences, exact event chronology and the interpretation of some evidence remain uncertain.")])],
    "interpretation":[
        ("Archaeology and interpretation","Material evidence is not a finished narrative",
         [("Kalkriese","The site is central to the historical debate. Material evidence needs context before attribution."),
          ("Geoarchaeology","Recent research questions how some features should be understood.")]),
        ("An open historical question","What can change our understanding?",
         [("Evidence","Compare archaeological findings with written accounts, without forcing agreement."),
          ("Interpretation","A reconstruction remains provisional when the evidence is incomplete.")])]
}
NAMES={"dio":"Cassius Dio, Roman History, Book 56","paterculus":"Velleius Paterculus, Roman History",
       "geoarchaeology":"Geoarchaeology  |  DOI 10.1002/gea.22031","research":"Research notice  |  idw-online.de / 865236"}
W,H=1920,1080
FONTROOT=Path("/usr/share/fonts/truetype/dejavu")
def write(path,obj):
    path.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
def git_revision():
    root=studio.ROOT
    rev=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=no"],text=True).strip():
        raise ValueError("Tracked checkout modified")
    return rev
def orders(folder):
    clock=editorial_clock.compile_plan(folder)
    board=studio.read(folder/"research"/"film-storyboard.json")
    sources={s["id"]:s for s in board["sources"]}
    rows={s["shot"]:s for s in clock["shots"]}
    result=[]
    for ident,pages in PAGES.items():
        row=rows[ident]
        if row["required_assets"]!=["source-graphics"] or row["kind"]!="reflection" or row["audio_mode"]!="narrated":
            raise ValueError("Graphic-only storyboard contract changed: "+ident)
        frames=row["end_frame_exclusive"]-row["start_frame"]
        if frames%clock["fps"]:raise ValueError("Nonintegral graphic duration")
        seconds=frames//clock["fps"]
        result.append({"shot":ident,"chapter":row["chapter"],"frames":frames,"page_seconds":[seconds//2,seconds-seconds//2],
                       "sources":[sources[s] for s in row["sources"]],"pages":pages,"evidence_label":row["evidence_label"]})
    return clock,result
def render_page(order,index,path,fontroot):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new("RGB",(W,H),(23,28,30));d=ImageDraw.Draw(im)
    def font(name,size):return ImageFont.truetype(str(fontroot/name),size)
    regular=lambda n:font("DejaVuSans.ttf",n)
    serif=lambda n:font("DejaVuSerif.ttf",n)
    bold=lambda n:font("DejaVuSans-Bold.ttf",n)
    ink=(235,229,210); muted=(186,194,187); gold=(203,167,100)
    def wrap(text,f,maxwidth):
        lines=[];line=""
        for word in text.split():
            nextline=(line+" "+word).strip()
            if d.textlength(nextline,font=f)>maxwidth and line:lines.append(line);line=word
            else:line=nextline
        if line:lines.append(line)
        return lines
    def paragraph(x,y,text,f,color,width,step):
        for line in wrap(text,f,width):
            if d.textlength(line,font=f)>width:raise ValueError("Text overflow")
            d.text((x,y),line,font=f,fill=color);y+=step
        return y
    # Quiet original editorial graphic: measured margins, subtle rules,
    # typography instead of invented archaeological imagery.
    d.rectangle((116,95,1804,985),outline=(65,79,76),width=2)
    d.text((160,122),"HISTORIC BATTLES  /  TEUTOBURG",font=bold(25),fill=gold)
    title,subtitle,panels=order["pages"][index]
    d.text((160,205),title,font=serif(76),fill=ink)
    d.text((164,310),subtitle,font=regular(40),fill=muted)
    d.line((160,393,1760,393),fill=gold,width=3)
    for j,(label,body) in enumerate(panels):
        x=160+j*820
        d.rectangle((x,439,x+780,776),fill=(33,42,43),outline=(65,79,76),width=2)
        d.text((x+30,476),label,font=bold(36),fill=gold)
        stop=paragraph(x+30,548,body,regular(35),ink,710,49)
        if stop>755:raise ValueError("Panel overflow")
    d.text((160,803),"SOURCES  /  "+str(index+1)+" OF 2",font=bold(23),fill=gold)
    for i,source in enumerate(order["sources"]):
        d.text((160,839+i*28),NAMES[source["id"]],font=regular(21),fill=muted)
    d.line((160,949,1760,949),fill=(75,89,85),width=2)
    d.text((1260,918),"DOCUMENTARY GRAPHIC",font=bold(22),fill=muted)
    im.save(path)
def run(args):
    assembly.run(args)
def generate(folder,out,ffmpeg,ffprobe,fontroot):
    clock,work=orders(folder);key=assembly.plan_key(clock);revision=git_revision()
    if out.exists():raise ValueError("Output exists; preserve prior candidate")
    out.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out.parent).free<2*1024**3:raise ValueError("Need 2 GiB for isolated graphic lane")
    if not shutil.which(ffmpeg) or not shutil.which(ffprobe):raise ValueError("FFmpeg and FFprobe required")
    fonts={n:studio.digest(fontroot/n) for n in ("DejaVuSans.ttf","DejaVuSerif.ttf","DejaVuSans-Bold.ttf")}
    with tempfile.TemporaryDirectory(prefix="graphics-",dir=out.parent) as td:
        temp=Path(td);publish=temp/"publish";publish.mkdir()
        manifest={"schema":1,"editorial_sha256":key,"clips":{}}
        for order in work:
            ident=order["shot"];dest=publish/ident;dest.mkdir()
            segments=[]
            for index,seconds in enumerate(order["page_seconds"]):
                image=dest/f"page-{index+1}.png";render_page(order,index,image,fontroot)
                segment=temp/f"{ident}-{index}.mp4";segments.append(segment)
                # Moving reading-progress marker across a fixed, legible layout.
                # It conveys page duration and avoids artificial camera motion.
                vf=f"[0:v][1:v]overlay=x='160+1588*t/{seconds}':y=944:eval=frame,setsar=1"
                run([ffmpeg,"-nostdin","-v","error","-y","-loop","1","-framerate","30","-i",image,
                     "-f","lavfi","-i","color=c=0xcba764:s=12x12:r=30","-filter_complex_threads","2",
                     "-filter_complex",vf,"-frames:v",seconds*30,"-an","-c:v","libx264","-preset","veryfast",
                     "-crf","16","-threads","4","-pix_fmt","yuv420p",segment])
            listing=temp/f"{ident}.txt"
            listing.write_text("".join("file '"+p.name+"'\n" for p in segments),encoding="utf-8")
            video=dest/"picture.mp4"
            run([ffmpeg,"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",listing,
                 "-c:v","copy","-movflags","+faststart",video])
            assembly.check_clip(video,order,30,ffprobe,output=True)
            assembly.check_audio(video,ffmpeg,ffprobe,order["frames"],False)
            audit=frame_audit.decode(video,order["frames"],ffmpeg)
            # Retain actual decoded frames, not only designed page images.
            stills=[]
            for i,sec in enumerate([1,order["page_seconds"][0]+1]):
                still=dest/f"decoded-{i+1}.png"
                run([ffmpeg,"-nostdin","-v","error","-ss",sec,"-i",video,"-frames:v","1",still])
                stills.append(still)
            receipt={"shot":ident,"source_revision":revision,"video_sha256":studio.digest(video),
                     "frames":order["frames"],"fps":30,"editorial_sha256":key,"resolution":[W,H],
                     "kind":"native-typographic-graphic","sources":order["sources"],"page_seconds":order["page_seconds"],
                     "source_hashes":clock["source_hashes"],"font_sha256":fonts,
                     "ffmpeg_identity":assembly.tool_identity(ffmpeg),"frame_audit":audit,
                     "audio":"pending-draft-narration-and-mix","visual_approved":False,"historical_approved":False,
                     "publication_approved":False,"review_frames":{p.name:studio.digest(p) for p in stills}}
            rec=dest/"receipt.json";write(rec,receipt)
            manifest["clips"][ident]={"shot":ident,"status":"unapproved-candidate","source_revision":revision,
                 "path":str(video.relative_to(publish)),"sha256":receipt["video_sha256"],
                 "receipt_path":str(rec.relative_to(publish)),"receipt_sha256":studio.digest(rec)}
        report=assembly.schedule(clock,manifest,publish)
        write(publish/"media.json",manifest);write(publish/"editorial-report.json",report)
        publish.rename(out)
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ffmpeg",default="ffmpeg");p.add_argument("--ffprobe",default="ffprobe")
    p.add_argument("--font-root",type=Path,default=FONTROOT)
    a=p.parse_args();print(json.dumps(generate(studio.episode_folder(EPISODE),a.out.resolve(),a.ffmpeg,a.ffprobe,a.font_root),indent=2))
if __name__=="__main__":main()
