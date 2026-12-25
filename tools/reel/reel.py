"""Packs the frames of design/still-03/move.py into the app's film.
python tools/reel/reel.py <folder of frames> [width] [quality 2 best .. 31]   (needs ffmpeg)

The haze round the name is added here: the hot parts of each picture, blurred and laid back over."""
import pathlib, struct, subprocess, sys, tempfile
frames = pathlib.Path(sys.argv[1]); width = int(sys.argv[2]) if len(sys.argv) > 2 else 786; quality = sys.argv[3] if len(sys.argv) > 3 else '4'
OUT = pathlib.Path(__file__).resolve().parents[2] / 'Billet/Resources/press.reel'; RATE = 30
w = width // 2 * 2; h = round(width * 2556 / 1179 / 2) * 2; hot = 'clip(r(X,Y)-b(X,Y)*1.25-70,0,255)'
haze = (f"[0]format=gbrp,split[pic][src];[src]geq=r='{hot}':g='{hot}*0.34':b='{hot}*0.05',split[a][b];[a]gblur=5.3[c];[b]gblur=26[e];"
        "[c]colorlevels=romax=0.42:gomax=0.42:bomax=0.42[c2];[c2][e]blend=all_mode=screen[g];[pic][g]blend=all_mode=screen,"
        f"scale={w}:{h}:flags=lanczos,format=yuvj444p")
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['ffmpeg', '-v', 'error', '-framerate', str(RATE), '-i', str(frames / '%04d.png'), '-filter_complex', haze, '-q:v', quality, '-start_number', '0', t + '/%04d.jpg'], check=True)
    pictures = [p.read_bytes() for p in sorted(pathlib.Path(t).glob('*.jpg'))]
at = 12 + 4 * (len(pictures) + 1); starts = [at]
for p in pictures: starts.append(starts[-1] + len(p))
OUT.write_bytes(b'REEL' + struct.pack(f'<II{len(starts)}I', RATE, len(pictures), *starts) + b''.join(pictures))
print(f'{len(pictures)} pictures, {w} x {h}, {OUT.stat().st_size / 1e6:.1f} MB: {OUT}')
