"""Packs the parts that design/still-03/move.py renders into the app's film.
python tools/reel/reel.py <folder> [width, 0 for as rendered] [quality 2 best .. 31]   (needs ffmpeg)

The haze round the name is added here: the hot parts of each picture, blurred and laid back over. The layout of
the file is described in Billet/Engine/Reel.swift."""
import json, pathlib, struct, subprocess, sys, tempfile
folder = pathlib.Path(sys.argv[1]); width = int(sys.argv[2]) if len(sys.argv) > 2 else 0; quality = sys.argv[3] if len(sys.argv) > 3 else '4'
OUT = pathlib.Path(__file__).resolve().parents[2] / 'Billet/Resources/press.reel'; times = json.loads((folder / 'times.json').read_text())
size = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(folder / 'hold/0000.png')], capture_output=True, text=True, check=True).stdout.strip().split(',')
W, H = map(int, size); w = (width or W) // 2 * 2; h = round(w * H / W / 2) * 2; blur = W / 401; hot = 'colorchannelmixer=rr=1:rb=-1.25:gr=0.34:gg=0:gb=-0.425:br=0.05:bb=-0.0625,lutrgb=r=val-70:g=val-23.8:b=val-3.5'
haze = (f"[0]format=gbrp,split[pic][src];[src]{hot},split[a][b];[a]gblur={5.3 * blur:.1f}[c];[b]gblur={26 * blur:.1f}[e];"
        "[c]colorlevels=romax=0.42:gomax=0.42:bomax=0.42[c2];[c2][e]blend=all_mode=screen[g];[pic][g]blend=all_mode=screen,"
        f"scale={w}:{h}:flags=lanczos,format=yuvj444p")
parts = []
with tempfile.TemporaryDirectory() as t:
    def pack(part):
        out = pathlib.Path(t) / part; out.mkdir()
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(folder / part / '%04d.png'), '-filter_complex', haze, '-q:v', quality, '-start_number', '0', str(out / '%04d.jpg')], check=True)
        pictures = [p.read_bytes() for p in sorted(out.glob('*.jpg'))]
        assert len(pictures) == len(times[part]), f'{part}: {len(pictures)} pictures for {len(times[part])} moments'
        return part, times[part], pictures
    parts = [pack(p) for p in times]
at = 8 + sum(12 + 12 * len(ts) for _, ts, _ in parts); head = b'REE2' + struct.pack('<I', len(parts)); body = []
for part, ts, pictures in parts:
    head += part.encode().ljust(8, b'\0') + struct.pack('<I', len(ts))
    for moment, picture in zip(ts, pictures): head += struct.pack('<fII', moment, at, len(picture)); at += len(picture); body.append(picture)
OUT.write_bytes(head + b''.join(body)); print(f'{len(body)} pictures, {w} x {h}, {OUT.stat().st_size / 1e6:.1f} MB: {OUT}')
