"""Shared native SDR render finishing contract."""
import subprocess,json
from pathlib import Path
WARMUP=16
CRF=12
SETTINGS={
    "anti_aliasing/quality/use_taa":True,
    "anti_aliasing/quality/use_debanding":True,
    "textures/default_filters/anisotropic_filtering_level":4,
    "lights_and_shadows/directional_shadow/size":4096,
    "lights_and_shadows/directional_shadow/soft_shadow_filter_quality":4,
    "environment/volumetric_fog/volume_size":96,
    "environment/volumetric_fog/volume_depth":96,
    "environment/ssao/half_size":False,
    "environment/ssao/quality":3,
    "environment/ssil/half_size":False,
    "environment/ssil/quality":3,
    "environment/subsurface_scattering/subsurface_scattering_quality":2,
}
FILTER="format=gbrp,zscale=matrixin=gbr:transferin=iec61966-2-1:primariesin=709:rangein=full:matrix=709:transfer=709:primaries=709:range=limited:dither=error_diffusion,format=yuv420p"
COLOR={"pix_fmt":"yuv420p","color_range":"tv","color_space":"bt709","color_transfer":"bt709","color_primaries":"bt709"}
def settings_text():
    return "\n"+"\n".join(k+"="+str(v).lower() for k,v in SETTINGS.items())+"\n"
def validate_runtime(witness,warmup=WARMUP):
    if witness.get("settings")!=SETTINGS or witness.get("taa") is not True or witness.get("debanding") is not True or witness.get("warmup_frames")!=warmup:raise ValueError("Native renderer settings not satisfied")
def encode_args(ffmpeg,frames,output,count,start):
    return [ffmpeg,"-nostdin","-v","error","-y","-framerate","30","-start_number",str(start),"-i",frames,"-frames:v",str(count),"-vf",FILTER,"-c:v","libx264","-preset","slow","-crf",str(CRF),"-pix_fmt","yuv420p","-color_range","tv","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-movflags","+faststart",output]
def verify_color(stream):
    if any(stream.get(k)!=v for k,v in COLOR.items()):raise ValueError("Unexpected SDR encoding color contract")
    return dict(COLOR)
def preflight(ffmpeg):
    subprocess.run([ffmpeg,"-nostdin","-v","error","-f","lavfi","-i","testsrc=size=32x32:rate=30:duration=0.1","-vf",FILTER,"-c:v","libx264","-frames:v","1","-f","null","-"],check=True,stdin=subprocess.DEVNULL)
