"""Audit complete native sampled motion evidence, without granting art approval."""
import argparse, hashlib, json, math
from pathlib import Path
from PIL import Image, ImageStat

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(images, cache):
    receipt = json.loads((images / 'render.json').read_text())
    meta = json.loads((cache / 'cloth.json').read_text())
    n = meta['frames']
    if not receipt.get('continuous_motion') or receipt.get('fps') != meta['fps'] or meta['fps'] != 30:
        raise ValueError('Not continuous native motion at the source rate')
    if receipt.get('actor_sha256') != meta['actor_sha256'] or receipt.get('wrap_sha256') != meta['sources']['wrap'] or receipt.get('cache_binary_sha256') != meta['binary_sha256'] or sha(cache / 'cloth.bin') != meta['binary_sha256']:
        raise ValueError('Changed native source or cache')
    start = receipt.get('source_start_seconds', float('nan'))
    if not math.isfinite(start) or abs(start - meta['actor_start_seconds']) > 1e-7:
        raise ValueError('Shifted source motion clock')
    rows = receipt['frames']
    names = [f'frame-{i:04d}.png' for i in range(n)]
    if [r['cache_index'] for r in rows] != list(range(n)) or [r['path'] for r in rows] != names or sorted(p.name for p in images.glob('frame-*.png')) != names:
        raise ValueError('Incomplete, reordered or extra native frames')
    previous = None
    contrasts = []
    for row in rows:
        path = images / row['path']
        digest = sha(path)
        if digest != row['sha256'] or digest == previous:
            raise ValueError('Changed or repeated consecutive native frame')
        previous = digest
        with Image.open(path) as image:
            if image.size != (1280, 720):
                raise ValueError('Wrong native motion dimensions')
            contrast = ImageStat.Stat(image.convert('L')).stddev[0]
            if contrast < 9.0:
                raise ValueError('Native frame contrast below existing floor')
            contrasts.append(contrast)
    if n < 2:
        raise ValueError('Not a motion sequence')
    result = {'frames': n, 'fps': 30, 'dimensions': [1280,720], 'source_start_seconds': start,
              'minimum_luma_stddev': min(contrasts), 'repeated_consecutive_frames': 0,
              'render_receipt_sha256': sha(images / 'render.json'), 'visual_approved': False,
              'historical_approved': False, 'publication_approved': False}
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('images', type=Path)
    parser.add_argument('cache', type=Path)
    args = parser.parse_args()
    result = verify(args.images, args.cache)
    (args.images / 'motion-review.json').write_text(json.dumps(result, indent=2) + '\n')
    print('NATIVE_CLOTH_MOTION', json.dumps(result))
