"""Prove final soundtrack assembly preserves every decoded source picture, in order."""
import hashlib,re,subprocess
from contextlib import contextmanager
from pathlib import Path
import studio

@contextmanager
def hashes(path,ffmpeg="ffmpeg"):
    cmd=[ffmpeg,"-nostdin","-v","error","-xerror","-i",str(path),"-map","0:v:0","-an","-sn","-dn","-pix_fmt","yuv420p","-vsync","0","-f","framehash","-hash","sha256","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stdin=subprocess.DEVNULL,text=True,encoding="ascii") as child:
        def frames():
            for line in child.stdout:
                if line.startswith("#") or not line.strip():continue
                fields=line.strip().split(",")
                digest=fields[-1].strip()
                if len(fields)!=6 or fields[0].strip()!="0" or not re.fullmatch("[0-9a-f]{64}",digest):raise ValueError("Unexpected decoded picture hash record")
                yield digest
        iterator=frames()
        try:
            yield iterator
            if next(iterator,None) is not None:raise ValueError("Unconsumed decoded pictures")
            if child.wait():raise ValueError("Native picture hash decode failed")
        finally:
            if child.poll() is None:child.kill();child.wait()

def verify(final,work,rows,ffmpeg="ffmpeg"):
    expected=sum(row["frames"] for row in rows)
    if not rows or expected<1:raise ValueError("No expected picture sequence")
    total=0;sequence=hashlib.sha256();shots=[]
    with hashes(final,ffmpeg) as delivered:
        for row in rows:
            ident=studio.slug(row["id"]);n=row["frames"]
            if type(n) is not int or n<1:raise ValueError("Invalid shot frame count")
            clip=work/"studies"/ident/"survey-study.mp4"
            shot=hashlib.sha256()
            with hashes(clip,ffmpeg) as source:
                for i in range(n):
                    original=next(source,None);actual=next(delivered,None)
                    if original is None or actual is None or original!=actual:raise ValueError(f"Final picture differs at frame {total} ({ident}:{i})")
                    value=bytes.fromhex(original);shot.update(value);sequence.update(value);total+=1
            shots.append({"id":ident,"frames":n,"decoded_sequence_sha256":shot.hexdigest(),"source_video_sha256":studio.digest(clip)})
    if total!=expected:raise ValueError("Final picture count mismatch")
    return {"status":"decoded-picture-identical","frames":total,"pixel_format":"yuv420p","decoded_sequence_sha256":sequence.hexdigest(),"shots":shots}
