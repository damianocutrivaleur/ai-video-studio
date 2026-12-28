"""Tiles the 1-per-second keyframes of a time range into one image, each labelled m:ss.

Usage: python contact_sheet.py START END [--kf work/kf] [--step 1] [--cols 5] [--width 384] [--out sheet.jpg]
  START, END  seconds (or m:ss) into the recording, both included
Needs the keyframes from keyframes.py. Look at the sheet to choose in and out points to the second,
then at single frames of the full recording (ffmpeg -ss <s> -i rec.mp4 -frames:v 1 f.png) for the exact cut.
"""
from pathlib import Path
import argparse
from PIL import Image, ImageDraw, ImageFont


def seconds(s):
    if ":" in s:
        m, x = s.split(":")
        return int(m) * 60 + int(x)
    return int(float(s))


def font(n):
    for name in ["consola.ttf", "DejaVuSansMono.ttf", "/System/Library/Fonts/Menlo.ttc",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "arial.ttf"]:
        try:
            return ImageFont.truetype(name, n)
        except OSError:
            pass
    return ImageFont.load_default(size=n)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("start", type=seconds)
p.add_argument("end", type=seconds)
p.add_argument("--kf", type=Path, default=Path("work/kf"))
p.add_argument("--step", type=int, default=1)
p.add_argument("--cols", type=int, default=5)
p.add_argument("--width", type=int, default=384)
p.add_argument("--out", type=Path)
a = p.parse_args()
if a.end < a.start or a.step < 1:
    p.error("END must not be before START, and STEP must be 1 or more")
times = [t for t in range(a.start, a.end + 1, a.step) if (a.kf / f"k{t + 1:05d}.jpg").exists()]
if not times:
    raise SystemExit(f"no keyframes for {a.start}-{a.end} s in {a.kf}")
first = Image.open(a.kf / f"k{times[0] + 1:05d}.jpg")
w = a.width
h = round(first.height * w / first.width)
cols = min(a.cols, len(times))
rows = -(-len(times) // cols)
pad = 3
sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + pad) + pad), "black")
draw = ImageDraw.Draw(sheet)
f = font(max(12, w // 21))
for i, t in enumerate(times):
    x = pad + i % cols * (w + pad)
    y = pad + i // cols * (h + pad)
    sheet.paste(Image.open(a.kf / f"k{t + 1:05d}.jpg").convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y))
    label = f"{t // 60}:{t % 60:02d}"
    l, tp, r, b = draw.textbbox((x + 4, y + 4), label, font=f)
    draw.rectangle((l - 3, tp - 2, r + 3, b + 2), fill=(0, 0, 0))
    draw.text((x + 4, y + 4), label, font=f, fill=(255, 220, 0))
out = a.out or a.kf.parent / f"range_{a.start}_{a.end}.jpg"
sheet.save(out, quality=88)
print(out)
