"""Cuts the shots of an edit out of one long screen recording, one ffmpeg job at a time.

Usage: python cut_clips.py PLAN.json [--src recording.mp4] [--out DIR] [--force] [--threads 4] [--ffmpeg <bin folder>] [id ...]

PLAN.json (see templates/clips.example.json; paths in it are relative to the plan file):
  "source"      the recording (or --src)
  "fps"         frame rate of the clips (the recording may have another one, for example 60)
  "size"        [w, h] of every clip, for example [1600, 900]: the size at which the edit shows it
  "still_size"  [w, h] of the stills, default [960, 540]
  "clips": [{ "id", "segs": [[in_s, out_s], ...], "frames", "rect": [x, y, w],
              "clones": [{"from": [x, y, w, h], "to": [x, y, w, h]}],
              "covers": [{"t": s, "fill": [x, y, w, h], "box": [x, y, w, h]}] }]
  "stills": [{ "id", "t", "rect": [x, y, w] }]

A clip joins its source segments in order and retimes the whole to "frames" (a 9 s action shown in 5 s plays at 1.8x).
"rect" is the part of the recording on screen, in recording pixels; its height follows the aspect of "size". It is
held still: no zoom, no pan. "clones" copy an area of the same frame over another one (cover a name or an email
with the empty bar just above it: it stays right under a dimmed modal too). "covers" paint a box with an empty sample
taken from one clean frame at time t (a toast with an id, a test label): pick t where no cursor or popup crosses the
sample, because the sample is held for the whole clip. All boxes are in recording pixels.

Writes DIR/clips/<id>.mp4 (H.264, CRF 16, yuv420p, no audio) and DIR/stills/<id>.jpg. DIR defaults to the plan's
folder. Existing outputs are kept unless --force; ids on the command line limit the run to those shots.
On a machine that slows down under load, run it through run_light.ps1 / run_light.sh.
"""
from pathlib import Path
import argparse, json, os, shutil, subprocess, time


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


def box(b, name):
    if len(b) != 4 or min(b[2], b[3]) < 1:
        raise SystemExit(f"{name}: a box is [x, y, w, h] with w, h >= 1, got {b}")
    return [int(round(v)) for v in b]


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("plan", type=Path)
p.add_argument("ids", nargs="*")
p.add_argument("--src", type=Path)
p.add_argument("--out", type=Path)
p.add_argument("--force", action="store_true")
p.add_argument("--threads", type=int, default=4)
p.add_argument("--ffmpeg", type=Path)
a = p.parse_args()

FF = find_ffmpeg(a.ffmpeg)
base = a.plan.resolve().parent
plan = json.loads(a.plan.read_text(encoding="utf-8-sig"))
src = (a.src or base / plan["source"]).resolve()
if not src.exists():
    raise SystemExit(f"recording not found: {src}")
out = (a.out or base).resolve()
fps = plan["fps"]
CW, CH = plan["size"]
SW, SH = plan.get("still_size", [960, 540])
th = str(max(1, a.threads))
(out / "clips").mkdir(parents=True, exist_ok=True)
(out / "stills").mkdir(parents=True, exist_ok=True)
ids = {c["id"] for c in plan.get("clips", [])} | {s["id"] for s in plan.get("stills", [])}
unknown = [i for i in a.ids if i not in ids]
if unknown:
    raise SystemExit(f"unknown ids: {', '.join(unknown)}")


def wanted(path, id_):
    return (a.force or not path.exists()) and (not a.ids or id_ in a.ids)


for s in plan.get("stills", []):
    dest = out / "stills" / f"{s['id']}.jpg"
    if not wanted(dest, s["id"]):
        continue
    x, y, w = s["rect"]
    h = round(w * SH / SW)
    subprocess.run([str(FF), "-v", "error", "-y", "-threads", th, "-ss", str(s["t"]), "-i", str(src), "-frames:v", "1",
                    "-vf", f"crop={w}:{h}:{x}:{y},scale={SW}:{SH}:flags=lanczos", "-q:v", "3", str(dest)], check=True)
    print("still", s["id"], flush=True)

for c in plan.get("clips", []):
    dest = out / "clips" / f"{c['id']}.mp4"
    if not wanted(dest, c["id"]):
        continue
    t0 = time.time()
    segs = c["segs"]
    if not segs or any(b <= a_ for a_, b in segs):
        raise SystemExit(f"{c['id']}: every segment needs out > in")
    span = sum(b - a_ for a_, b in segs)
    factor = (c["frames"] / fps) / span
    x, y, w = c.get("rect", [0, 0, None])
    ins = []
    graph = []
    for i, (s0, s1) in enumerate(segs):
        ins += ["-ss", str(s0), "-to", str(s1), "-i", str(src)]
        graph.append(f"[{i}:v]setpts=PTS-STARTPTS[s{i}]")
    graph.append("".join(f"[s{i}]" for i in range(len(segs)))
                 + f"concat=n={len(segs)}:v=1:a=0,setpts=(PTS-STARTPTS)*{factor:.6f}[m0]")
    last = "m0"
    # covers: one clean frame as an extra input; overlay repeats its last frame for the whole clip
    for k, cv in enumerate(c.get("covers") or []):
        n = len(segs) + k
        ins += ["-ss", str(cv["t"]), "-t", "0.2", "-i", str(src)]
        fx, fy, fw, fh = box(cv["fill"], f"{c['id']} cover fill")
        bx, by, bw, bh = box(cv["box"], f"{c['id']} cover box")
        graph.append(f"[{n}:v]trim=end_frame=1,setpts=0,crop={fw}:{fh}:{fx}:{fy},scale={bw}:{bh}[cv{k}]")
        graph.append(f"[{last}][cv{k}]overlay={bx}:{by}:eof_action=repeat[c{k}]")
        last = f"c{k}"
    # clones: an area of the same frame copied over another one
    for k, cl in enumerate(c.get("clones") or []):
        fx, fy, fw, fh = box(cl["from"], f"{c['id']} clone from")
        bx, by, bw, bh = box(cl["to"], f"{c['id']} clone to")
        graph.append(f"[{last}]split[ka{k}][kb{k}]")
        graph.append(f"[kb{k}]crop={fw}:{fh}:{fx}:{fy},scale={bw}:{bh}[kp{k}]")
        graph.append(f"[ka{k}][kp{k}]overlay={bx}:{by}[k{k}]")
        last = f"k{k}"
    crop = "" if w is None else f"crop={w}:{round(w * CH / CW)}:{x}:{y},"
    graph.append(f"[{last}]{crop}scale={CW}:{CH}:flags=lanczos,tpad=stop_mode=clone:stop_duration=1,"
                 f"fps={fps},format=yuv420p[v]")
    subprocess.run([str(FF), "-v", "error", "-y", "-threads", th, "-filter_threads", "2", *ins,
                    "-filter_complex", ";".join(graph), "-map", "[v]", "-an", "-frames:v", str(c["frames"]),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-g", str(fps), "-threads", th, str(dest)],
                   check=True)
    print(f"clip {c['id']}: {len(segs)} seg, {span:.1f}s -> {c['frames']} f (x{1 / factor:.2f}) "
          f"in {time.time() - t0:.0f}s", flush=True)
print("done")
