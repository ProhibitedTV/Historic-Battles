"""Measure a fixed receiver crop in matched GI-off/on images."""
import argparse,json
from pathlib import Path
import studio,produce
def compare(folder):
    from PIL import Image
    import numpy as np
    def crop(name):
        with Image.open(folder/name) as im:
            a=np.asarray(im.convert("RGB"),dtype=np.float32)/255.0
        h,w=a.shape[:2]
        a=a[int(h*.43):int(h*.57),int(w*.45):int(w*.55)]
        return a@np.array([.2126,.7152,.0722],dtype=np.float32)
    b=crop("gi-off.png");c=crop("gi-on.png")
    if b.shape!=c.shape:raise ValueError("Unmatched receiver images")
    off=float(np.median(b));on=float(np.median(c));delta=on-off
    if off>.03 or delta<.015 or on>.9:raise ValueError(f"Indirect illumination not demonstrated: off={off}, on={on}")
    result={"status":"controlled-indirect-light-candidate","receiver_crop_normalized":[.45,.43,.55,.57],"off_median_luma":off,"on_median_luma":on,"delta":delta,"files":{n:studio.digest(folder/n) for n in ("gi-off.png","gi-on.png")},"historical_approved":False,"visual_approved":False}
    produce.write_json(folder/"indirect-receipt.json",result);return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);a=p.parse_args();print(json.dumps(compare(a.folder)))
