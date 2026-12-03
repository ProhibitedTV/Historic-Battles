"""Inspect every decoded frame at a common analysis resolution, and save review stills.
The metrics detect technical defects, not historical accuracy or subjective beauty."""
import math,subprocess
from pathlib import Path
import studio

WIDTH=160
HEIGHT=90
PIXELS=WIDTH*HEIGHT
MAX_REPEAT=15

class FrameExposureError(ValueError):
    def __init__(self,index,mean,stddev):
        self.index=index
        super().__init__(f"Blank or low-variation frame {index} (mean luma {mean:.3f}, standard deviation {stddev:.3f})")

def read_frame(stream):
    data=bytearray()
    while len(data)<PIXELS:
        block=stream.read(PIXELS-len(data))
        if not block:break
        data.extend(block)
    if data and len(data)!=PIXELS:raise ValueError("Truncated decoded frame")
    return bytes(data)

def inspect(stream,expected):
    if type(expected) is not int or expected<1:raise ValueError("Invalid frame count")
    count=0;previous=None;repeat=0;longest=0
    darkest=255.;brightest=0.;lowest_contrast=255.
    black_fraction=0.;white_fraction=0.;motion=0.;peak_jump=0.
    while True:
        frame=read_frame(stream)
        if not frame:break
        count+=1
        if count>expected:raise ValueError("Unexpected extra decoded frame")
        # Histogram statistics preserve technical exposure/contrast evidence.
        hist=[0]*256
        for value in frame:hist[value]+=1
        mean=sum(i*n for i,n in enumerate(hist))/PIXELS
        std=math.sqrt(sum((i-mean)**2*n for i,n in enumerate(hist))/PIXELS)
        if not 8<mean<245 or std<9:raise FrameExposureError(count-1,mean,std)
        darkest=min(darkest,mean);brightest=max(brightest,mean);lowest_contrast=min(lowest_contrast,std)
        black_fraction=max(black_fraction,sum(hist[:5])/PIXELS)
        white_fraction=max(white_fraction,sum(hist[251:])/PIXELS)
        if previous is not None:
            delta=sum(abs(a-b) for a,b in zip(frame,previous))/PIXELS
            motion+=delta;peak_jump=max(peak_jump,delta)
            repeat=repeat+1 if frame==previous else 0
            longest=max(longest,repeat)
            if longest>MAX_REPEAT:raise ValueError("Frozen decoded sequence")
        previous=frame
    if count!=expected:raise ValueError("Decoded frame count mismatch")
    return {"frames":count,"analysis_resolution":[WIDTH,HEIGHT],"min_mean_luma":round(darkest,6),"max_mean_luma":round(brightest,6),"min_luma_stddev":round(lowest_contrast,6),"max_near_black_fraction":round(black_fraction,6),"max_near_white_fraction":round(white_fraction,6),"longest_repeat_transitions":longest,"mean_adjacent_delta":round(motion/max(1,count-1),6),"max_adjacent_delta":round(peak_jump,6)}

def decode(clip,expected,ffmpeg="ffmpeg"):
    cmd=[ffmpeg,"-nostdin","-v","error","-xerror","-i",str(clip),"-map","0:v:0","-vf",f"scale={WIDTH}:{HEIGHT}:flags=area","-pix_fmt","gray","-f","rawvideo","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.DEVNULL) as child:
        try:
            result=inspect(child.stdout,expected)
            if child.wait():raise ValueError("Native frame decode failed")
        except BaseException:
            child.kill();child.wait();raise
    result["video_sha256"]=studio.digest(clip)
    return result

def contact_sheet(paths,dest):
    from PIL import Image,ImageDraw
    if not paths:raise ValueError("No retained frames")
    indices=sorted({round(i*(len(paths)-1)/7) for i in range(8)})
    cell_w,cell_h=480,292
    canvas=Image.new("RGB",(cell_w*2,cell_h*((len(indices)+1)//2)),(23,23,23))
    draw=ImageDraw.Draw(canvas)
    for n,index in enumerate(indices):
        with Image.open(paths[index]) as image:
            image=image.convert("RGB");image.thumbnail((cell_w,270),Image.Resampling.LANCZOS)
            x=(n%2)*cell_w;y=(n//2)*cell_h
            canvas.paste(image,(x+(cell_w-image.width)//2,y))
            draw.text((x+8,y+273),f"Frame {index:06d} / {index/30:.2f} s",fill=(230,230,230))
    canvas.save(dest,format="PNG")
    return {"frames":indices,"sha256":studio.digest(dest)}

def validate(report,clip,expected):
    if report.get("frames")!=expected or report.get("analysis_resolution")!=[WIDTH,HEIGHT] or report.get("video_sha256")!=studio.digest(clip):raise ValueError("Decoded frame evidence mismatch")
    if not 8<report.get("min_mean_luma",0)<=report.get("max_mean_luma",255)<245 or report.get("min_luma_stddev",0)<9:raise ValueError("Invalid exposure/contrast evidence")
    if not 0<=report.get("longest_repeat_transitions",MAX_REPEAT+1)<=MAX_REPEAT:raise ValueError("Invalid freeze evidence")
    if any(not 0<=report.get(k,-1)<=1 for k in ("max_near_black_fraction","max_near_white_fraction")):raise ValueError("Invalid clipping measurements")
    if not 0<=report.get("mean_adjacent_delta",-1)<=report.get("max_adjacent_delta",-1)<=255:raise ValueError("Invalid motion measurements")
    sheet=report.get("review_sheet") or {}
    expected_indices=sorted({round(i*(expected-1)/7) for i in range(8)})
    if sheet.get("frames")!=expected_indices or sheet.get("sha256")!=studio.digest(clip.parent/"review-sheet.png"):raise ValueError("Missing or changed visual review sheet")
    return report
