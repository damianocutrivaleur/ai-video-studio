---
name: screen-recording-edit
description: Pair batch interviews with external microphones, estimate audio sync, propose pause and filler cuts, render approved interview batches, clean local voice tracks, apply LUTs and masked background blur, or turn a long screen recording of a real app or website (OBS or similar) into clean, sharp shots for a promo, demo, tutorial or product video - record at full quality, find the good seconds, cut and retime the shots, cover names, emails, ids and test data, show the shots in a Remotion film, and export master and share copies. Use it whenever someone hands over or plans a screen recording for a video, asks to cut bugs, waits, logins or terminal windows out of a take, or to hide personal data in recorded frames, even if they do not say "skill".
---

Before changing this library, resolve the real skill directory and read [the shared maintenance rules](../../../AGENTS.md). Keep production files outside the kit.

# Video from a screen recording

For batch interviews and external audio, start with [INTERVIEWS.md](INTERVIEWS.md).

The recording is the raw material; the film shows short shots of it, full frame and held still, each with one
caption, between motion-graphics scenes (skill **motion-video**). Scripts in `scripts/`: `keyframes.py`,
`contact_sheet.py`, `cut_clips.py`, `run_light.ps1` / `run_light.sh`. Templates in `templates/`: `clips.example.json`
(the clip plan) and `RecordingShot.tsx` (a shot inside a framed panel with its caption). Needs Python with numpy and
Pillow (`requirements.txt`) and ffmpeg. Recording settings and why: `RECORDING.md`.

## 1. Record

- Follow `RECORDING.md`: native screen resolution, no scaling in OBS, 60 fps, 4:4:4 colour, high quality (CQP 16),
  MKV with automatic remux to MP4, no audio sources.
- A clean stage: its own browser profile in full screen (no tabs, address bar or extensions), a demo account with
  demo data only, Do Not Disturb, every other window closed.
- Calm actions: rest before each click, scroll slowly. If an agent drives the browser, turn cursor capture off and
  scroll by script (eased, constant speed); its own "controlled by automation" banner must stay out of the captured
  area or be cut.
- **An agent never performs irreversible actions in a production system for a video** (orders, payments, sends,
  deletions, approvals), whatever the account. A person does those clicks, or they happen on a test system.

## 2. Find the good seconds

```powershell
python scripts/keyframes.py rec.mp4 --work work
python scripts/contact_sheet.py 7:00 7:40 --kf work/kf
```

`keyframes.py` writes one frame per second and flags still runs (waits, spinners) and dark windows (terminals over a
light page). Contact sheets of a range, labelled m:ss, show where each action starts and ends. Write a list of what
must not reach the film, with times: logins and emails, personal data, ids and reference numbers, test or QA names,
error toasts and bugs, raw translation keys, OS notifications and task bar, terminals, anything on the brief's
never-show list. Check single frames of the full recording for the exact in and out points.

## 3. The clip plan

Copy `templates/clips.example.json`. Per shot: `segs` (one or more [in, out] seconds, joined in order: cut the
waits), `frames` (time on screen at the film's fps), `rect` [x, y, w] (part of the frame shown, height follows the
aspect of `size`), and when needed:

- `clones`: copy an empty area of the same frame over a sensitive one (a sidebar block with the user's name and email
  covered by the empty sidebar just above it; it also stays correct under a dimmed modal);
- `covers`: paint a box with an empty sample from one clean frame at time `t` (a toast that ends with an id). Pick
  `t` where no cursor or popup crosses the sample: it is held for the whole shot.

Keep shots readable: speed-ups up to about 2x, captions at least 2.5 s, one action per shot. Prefer full frames held
still: zooms and pans on UI looked restless to reviewers, and zooming beyond the recording's own resolution blurs text.
If a shot cannot be made clean, drop it or re-record it.

## 4. Cut

```powershell
python scripts/cut_clips.py work/clips.json --out public --force c02 c05
```

Writes `public/clips/<id>.mp4` (the panel size, the film's fps, no audio) and `public/stills/<id>.jpg`. Existing files
are kept unless `--force`; ids limit the run. Then look at every cut shot (a contact sheet, or a few frames) before it
enters the film: covers in place, no cursor frozen in a cover, nothing on the never-show list.

## 5. Into the film

Copy `templates/RecordingShot.tsx` into the Remotion project and place each shot in a `<Sequence>` of its length.
Keep the shot list (id, source times, caption) in one data file: it drives the clip plan, the film's timeline and the
review timeline (skill **video-review**), so a change of length moves everything together.

## 6. Export

The film renders without sound if the music is added after; mux it, then make the share copy:

```powershell
npx remotion render src/index.ts Film out/film.mp4 --concurrency 2
ffmpeg -i out/film.mp4 -i public/audio/score.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart out/film_hq.mp4
ffmpeg -i out/film_hq.mp4 -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart out/film_share.mp4
```

Check both with ffprobe (same duration for video and audio, 1920x1080, 4:2:0; Remotion renders show as yuvj420p, full
range, which plays fine) and watch the start, the end and one middle point. Project the HQ file, send the share copy; raise `-crf` by one if it is over a size limit.

## Heavy jobs

Cutting a 1440p 60 fps recording and rendering are heavy. Run one job at a time; on a machine that freezes under full
load use the runner, which limits the job to some logical processors at the lowest priority:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_light.ps1 -Exe python -ArgLine "scripts/cut_clips.py work/clips.json --out public" -Cores 16-27
```

```bash
scripts/run_light.sh -c 8-15 -- python scripts/cut_clips.py work/clips.json --out public
```
