---
name: video-review
description: Build a full offline video editor with live grading, LUTs, masks, audio A/B, editable captions and multi-video notes. Review batches of interviews with subtitles and alternate mixes or turn a finished cut of any video into an offline review page where the reviewer plays it in the browser, marks frames, ranges or areas and writes notes per clip, then bind the exported notes back to the clips to make the next cut. Use it whenever a cut is ready for feedback, someone sends notes exported from such a page (a JSON with version, fps and notes), or asks how to collect precise video feedback, even if they do not say "review page" or "skill".
---

Before changing this library, resolve the real skill directory and read [the shared maintenance rules](../../../AGENTS.md). Keep production files outside the kit.

# Video review page

For new projects requesting the complete editor, use [STUDIO.md](STUDIO.md) and scripts/studio.py by default. Keep project assets and renders outside the skill. Validate actual media, controls, audio sync and JSON round trips. Use the [lightweight collection](COLLECTION.md) only when its simpler player is sufficient. The single-film flow below is a separate page and note schema.

`scripts/generate.py` writes, next to the video, `<Episode>-<Version>-Review.html` (the page) and
`<Episode>-<Version>-Storyboard.jpg` (one frame per clip). The page works offline in Edge or Chrome and plays the
video file next to it. `scripts/bind_notes.py` maps the exported notes onto the clips of the cut. Needs Python with
Pillow (`requirements.txt`) and ffmpeg + ffprobe. The page's own labels are in Italian.

## 1. Make the page

Use a 16:9 H.264 MP4 with a constant frame rate; the light share copy is ideal (same frames as the master).
Put it in its own folder, one folder per version, for example `review/V3/Film-V3.mp4`. Then:

```powershell
python scripts/generate.py review/V3/Film-V3.mp4 --brand Studio --episode "Film" --version V3 --timeline review/V3/timeline.json --chapters review/V3/chapters.json
```

- **Timeline** (recommended): contiguous clips in frames of the cut, one per shot or beat:
  `[{"at":0,"f":60,"k":"opening","file":"scene: Opening"},{"at":60,"f":30,"k":"c01","file":"recording 0:12-0:18"}]`.
  `at` is the first frame counted from 0, `f` the length; they must add up to the video. `k` and `file` are free
  labels that come back with the notes. A Remotion project can write it from its own timing (the motion-video starter:
  `npm run review -- <dir>`).
- **Chapters** (optional): `{"1":"Opening","4":"Part two"}`, clip numbers from 1, chapter 1 required.
- Without a timeline the page proposes a clip every 5 seconds (`--interval 3` to change it).

Send the folder (video, page, board) to the reviewer. Change the version for every cut, so notes stay tied to the
right video; keep each version's timeline until delivery.

## 2. The reviewer

Opens the Review.html, picks a clip or a moment, drags on the video to mark an area if needed, chooses the kind of
note (edit, color, graphics) and the scope (frame, range, whole clip, whole video), and saves it. Notes stay in the
browser. **Esporta note** saves the JSON to send back; it can be imported again into the same version.

## 3. Bind and apply

```powershell
python scripts/bind_notes.py Film-V3-note.json review/V3/timeline.json review/V3/notes-bound.json --version "Film V3" --fps 30
```

Version and fps must match the reviewed page. Frames `frame`, `from`, `to` are frames of the reviewed cut, ends
included; `box` is x, y, width, height as fractions of the video from the top left. The output gives each note per
clip with local frames and the clip's `k`/`file` labels. Then:

1. Make a table: note, clip, decision, change. Ask the reviewer about any note that is unclear or that conflicts with
   an earlier decision; never guess.
2. Apply the changes in the source of the edit (story data, clip plan), not in the rendered file. After internal
   cuts or speed changes, recheck the reference against the source recording.
3. Render the next version, make a new timeline and a new page in a new folder, and check every corrected point,
   the frame count and the audio sync before sending.
4. Write the decisions with their date at the top of the storyboard: they bind every later cut.
