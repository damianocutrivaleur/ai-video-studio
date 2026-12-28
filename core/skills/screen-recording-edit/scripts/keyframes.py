"""Makes one small frame per second of a recording and flags the seconds worth a look before editing.

Usage: python keyframes.py RECORDING.mp4 [--work DIR] [--width 1280] [--content x0,y0,x1,y1] [--bar x0,y0,x1,y1]
                           [--dark 0.01] [--ffmpeg <bin folder>]

1. Extracts DIR/kf/k00001.jpg ... (k00001 = second 0) once; delete the folder to extract again.
2. Writes DIR/scan.tsv, one row per second:
   motion   mean change from the previous second (0 = nothing moved: a wait, a spinner, a pause to cut)
   dark     share of near-black pixels in the content area (a terminal or a black window over a light page)
   bar      how busy the bottom strip is (an OS task bar or a notification showing)
   luma     mean brightness (a black flash, a screen saver)
3. Prints the runs of still seconds and of dark seconds as m:ss ranges.

Areas are fractions of the frame (0..1): --content is where the page is (default 0.05,0.06,0.99,0.95),
--bar the strip where a task bar would be (default 0.1,0.965,0.9,1). The dark test fits light pages; for a dark
interface read the motion and bar columns only.
Then look at the flagged ranges with contact_sheet.py before choosing in and out points.
"""
from pathlib import Path
import argparse, os, shutil, subprocess
import numpy as np
from PIL import Image


def find_ffmpeg(given):
    exe = ".exe" if os.name == "nt" else ""
    candidates = [given, os.environ.get("FFMPEG_BIN")]
    found = shutil.which("ffmpeg")
    if found:
        candidates.append(Path(found).parent)
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates += sorted(Path(local, "Microsoft", "WinGet", "Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin"))
    for c in candidates:
        if c and (Path(c) / f"ffmpeg{exe}").exists():
            return Path(c) / f"ffmpeg{exe}"
    raise SystemExit("ffmpeg not found: install FFmpeg or pass --ffmpeg <folder>")


def frac(s):
    v = [float(x) for x in s.split(",")]
    if len(v) != 4 or not (0 <= v[0] < v[2] <= 1 and 0 <= v[1] < v[3] <= 1):
        raise argparse.ArgumentTypeError("x0,y0,x1,y1 as fractions with x0 < x1 and y0 < y1")
    return v


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("recording", type=Path)
p.add_argument("--work", type=Path, default=Path("work"))
p.add_argument("--width", type=int, default=1280)
p.add_argument("--content", type=frac, default=frac("0.05,0.06,0.99,0.95"))
p.add_argument("--bar", type=frac, default=frac("0.1,0.965,0.9,1"))
p.add_argument("--dark", type=float, default=0.01, help="dark share above which a second is flagged")
p.add_argument("--still", type=float, default=0.6, help="motion below which a second counts as still")
p.add_argument("--ffmpeg", type=Path)
a = p.parse_args()

kf = a.work / "kf"
if not any(kf.glob("k*.jpg")):
    kf.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(find_ffmpeg(a.ffmpeg)), "-v", "error", "-threads", "2", "-i", str(a.recording), "-an",
                    "-vf", f"fps=1,scale={a.width}:-2", "-q:v", "4", str(kf / "k%05d.jpg")], check=True)


def region(arr, r):
    h, w = arr.shape[:2]
    return arr[int(r[1] * h):max(int(r[1] * h) + 1, int(r[3] * h)), int(r[0] * w):max(int(r[0] * w) + 1, int(r[2] * w))]


rows, prev = [], None
for path in sorted(kf.glob("k*.jpg")):
    t = int(path.stem[1:]) - 1
    arr = np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)
    content = region(arr, a.content)
    dark = float((content.max(axis=2) < 28).mean())
    strip = region(arr, a.bar)
    bar = float((np.abs(strip - strip.mean(axis=(0, 1))).sum(axis=2) > 60).mean())
    motion = float(np.abs(arr - prev).mean()) if prev is not None and prev.shape == arr.shape else 0.0
    rows.append((t, motion, dark, bar, float(arr.mean())))
    prev = arr

(a.work / "scan.tsv").write_text("t\tmotion\tdark\tbar\tluma\n" + "".join(
    f"{t}\t{m:.2f}\t{d:.4f}\t{b:.3f}\t{lu:.1f}\n" for t, m, d, b, lu in rows), encoding="utf-8")


def runs(ts, min_len=1):
    out, s, last = [], None, None
    for t in ts:
        if s is None:
            s = last = t
        elif t == last + 1:
            last = t
        else:
            out.append((s, last))
            s = last = t
    if s is not None:
        out.append((s, last))
    return [r for r in out if r[1] - r[0] + 1 >= min_len]


fmt = lambda t: f"{t // 60}:{t % 60:02d}"
show = lambda rs: ", ".join(f"{fmt(x)}-{fmt(y)}" for x, y in rs) or "none"
print(f"{len(rows)} seconds -> {a.work / 'scan.tsv'}")
print("still for 3 s or more:", show(runs([r[0] for r in rows[1:] if r[1] < a.still], 3)))
print(f"dark areas over {a.dark:.0%}:", show(runs([r[0] for r in rows if r[2] > a.dark])))
