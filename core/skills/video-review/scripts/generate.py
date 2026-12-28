"""Writes an offline review page and a storyboard board next to a video.

Output, next to VIDEO: <Episode>-<Version>-Review.html (the page) and <Episode>-<Version>-Storyboard.jpg (one frame per
clip). The page plays the video file next to it, so move the three files together.

Usage:
  python generate.py VIDEO [--timeline timeline.json] [--chapters chapters.json]
                     [--brand Studio] [--episode "My film"] [--version V1] [--interval 5] [--ffmpeg <bin folder>]

Needs Pillow, and ffmpeg + ffprobe (found with --ffmpeg, the FFMPEG_BIN variable, the PATH, or a winget install).
timeline.json: contiguous clips in frames, [{"at":0,"f":60},{"at":60,"f":30}, ...]; optional extra keys ("k", "file")
are kept for bind_notes.py. chapters.json: {"1":"Opening","4":"Part two"} with clip numbers counted from 1.
Without a timeline the page proposes one clip every --interval seconds.
"""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import argparse, math, base64, io, json, os, re, hashlib, shutil, subprocess, tempfile
from fractions import Fraction
from urllib.parse import quote


def find_ffmpeg(given):
    """Folder holding ffmpeg and ffprobe."""
    exe = ".exe" if os.name == "nt" else ""
    candidates = [given, os.environ.get("FFMPEG_BIN")]
    found = shutil.which("ffmpeg")
    if found:
        candidates.append(Path(found).parent)
    local = os.environ.get("LOCALAPPDATA")
    if local:  # winget install Gyan.FFmpeg puts it here and only new terminals see the PATH change
        candidates += sorted(Path(local, "Microsoft", "WinGet", "Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin"))
    for c in candidates:
        if c and (Path(c) / f"ffmpeg{exe}").exists() and (Path(c) / f"ffprobe{exe}").exists():
            return Path(c)
    raise SystemExit("ffmpeg and ffprobe not found: install FFmpeg or pass --ffmpeg <folder with both>")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("video", type=Path)
p.add_argument("--timeline", type=Path)
p.add_argument("--chapters", type=Path)
p.add_argument("--brand", default="Video Review")
p.add_argument("--episode")
p.add_argument("--version", default="V1")
p.add_argument("--interval", type=float, default=5)
p.add_argument("--ffmpeg", type=Path, help="folder with ffmpeg and ffprobe")
a = p.parse_args()
ff = find_ffmpeg(a.ffmpeg)
vid = a.video.resolve()
probe = subprocess.run([str(ff / "ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets",
                        "-show_entries", "stream=r_frame_rate,nb_read_packets", "-of", "json", str(vid)],
                       capture_output=True, text=True, check=True)
pr = json.loads(probe.stdout)["streams"][0]
fps = float(Fraction(pr["r_frame_rate"]))
end = int(pr.get("nb_read_packets", 0))
if fps <= 0 or end < 1 or a.interval <= 0:
    p.error("invalid video or interval")
episode = a.episode or re.sub(r"[^\w .()\-]", "_", vid.stem)
brand = a.brand.upper()
version = a.version
for t in (brand, episode, version):
    if not re.fullmatch(r"[\w .()\-]+", t):
        p.error("titles may hold letters, digits, spaces, dots, brackets and hyphens only")
stem = (episode + "-" + version).replace(" ", "-")
edition = episode + " " + version
key = "review." + hashlib.sha256((brand + edition + str(end) + vid.name).encode()).hexdigest()[:24]


def read(f):
    return json.loads(f.read_text(encoding="utf-8-sig"))


step = max(1, round(fps * a.interval))
D = ([dict(at=int(c["at"]), f=int(c["f"])) for c in read(a.timeline)] if a.timeline
     else [dict(at=n, f=min(step, end - n)) for n in range(0, end, step)])
pos = 0
for c in D:
    if c["at"] != pos or c["f"] < 1:
        p.error(f"timeline is not contiguous at frame {pos}")
    pos += c["f"]
if pos != end:
    p.error(f"timeline has {pos} frames, the video {end}")
count = len(D)
chap = read(a.chapters) if a.chapters else {"1": episode}
if "1" not in chap or any(not 1 <= int(j) <= count or not isinstance(x, str) for j, x in chap.items()):
    p.error("chapters: numbers must be clip numbers from 1, and chapter 1 must exist")
chapters = json.dumps(chap).replace("<", r"<")
idx = {c["at"] + min(8, c["f"] // 3): j for j, c in enumerate(D)}
rows = math.ceil(count / 6)


def font(n):
    for name in ["arialbd.ttf", "DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(name, n)
        except OSError:
            pass
    return ImageFont.load_default(size=n)


def tc(f):
    t = round(100 * f / fps)
    return f"{t // 6000:02}:{t // 100 % 60:02}.{t % 100:02}"


im = Image.new("RGB", (2840, 226 + rows * 311), "#111416")
d = ImageDraw.Draw(im)
d.text((40, 26), brand + "   /   " + episode.upper(), font=font(60), fill="#fff5df")
d.text((43, 109), f"{version}     •     {count} CLIPS     /     {tc(end)}                       NUMBER     +     START TIME     /     mm:ss.cc",
       font=font(26), fill="#ffca57")
thumb = Image.new("RGB", (1920, rows * 180), "#111416")
want = sorted(idx)
tmp = Path(tempfile.mkdtemp(prefix="review_"))
sel = "+".join(f"eq(n\\,{f})" for f in want)
subprocess.run([str(ff / "ffmpeg"), "-v", "error", "-threads", "2", "-i", str(vid), "-an", "-vf", f"select='{sel}'",
                "-fps_mode", "passthrough", "-q:v", "2", str(tmp / "%04d.jpg")], check=True)
shots = sorted(tmp.glob("*.jpg"))
if len(shots) != len(want):
    raise SystemExit(f"extracted {len(shots)} frames of {len(want)}")
for n, path in zip(want, shots):
    j = idx[n]
    frame = Image.open(path).convert("RGB")
    x = 35 + j % 6 * 466
    y = 184 + j // 6 * 311
    im.paste(frame.resize((448, 252), Image.Resampling.LANCZOS), (x, y))
    thumb.paste(frame.resize((320, 180), Image.Resampling.LANCZOS), (j % 6 * 320, j // 6 * 180))
    d.text((x, y + 260), f"{j + 1:03}", fill="#ffca57", font=font(26))
    d.text((x + 95, y + 260), tc(D[j]["at"]), fill="#e7e8ea", font=font(26))
shutil.rmtree(tmp, ignore_errors=True)

im.save(vid.with_name(stem + "-Storyboard.jpg"), quality=92)
buf = io.BytesIO()
thumb.save(buf, "JPEG", quality=86)
params = dict(total=tc(end), brand=brand, episode=episode, version=version, stem=stem, edition=edition, key=key,
              label=edition, video=quote(vid.name), image=base64.b64encode(buf.getvalue()).decode(), count=count,
              cuts=json.dumps(D), height=rows * 100, divisor=max(1, rows - 1), end=end, last=end - 1, fps=fps,
              chapters=chapters)
s = Path(__file__).with_name("template.html").read_text(encoding="utf8")
s = re.sub(r"@@(\w+)@@", lambda m: str(params[m[1]]), s)
dest = vid.with_name(stem + "-Review.html")
dest.write_text(s, encoding="utf8")
print(dest, f"{count} clips, {end} frames, {fps:g} fps")
