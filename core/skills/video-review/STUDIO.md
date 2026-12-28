# Video Studio | Advanced offline editor

The default for a new review project requiring grading, subject masks, alternate mixes, subtitle editing or notes across several videos. The controls are in Italian. Use Python 3.11+, Pillow and FFmpeg with ffprobe. Optional dependencies are NumPy and onnxruntime for segmentation, and Tk for the file picker. Chrome or Edge with WebGL 2 renders live effects. Install dependencies in a separate environment, outside the kit.

## Start from the core directory

Run `python skills/video-review/scripts/studio_start.py` for the file picker. For a reproducible build use the following commands. Use new output folders outside the kit. Open the resulting Editor.html directly. Keep the media folder alongside it.

```text
python skills/video-review/scripts/studio_demo.py ../../sample-takes
python skills/video-review/scripts/studio.py ../../sample-takes ../../sample-review --project "Studio demo" --version V1
python skills/video-review/scripts/studio.py ../../standalone ../../quick-review --project "Clips" --version V1 --flat
python skills/video-review/scripts/studio.py ../../takes ../../review-V2 --project "Film" --version V2 --people ../../models/people.onnx --luts ../../looks
```

The last two switches are optional and independent. Flat mode reads all top-level MP4s as separate takes, with no sidecars. For full control, use one folder per take under the input directory. The folder name is the take ID. The generator never modifies the sources. It stops on invalid input. A failed build may leave an incomplete output folder. Check errors before using a fresh destination.

## Take folder

| File | Meaning |
|---|---|
| video.mp4 | Required H.264 CFR web proxy with rotation baked in, preferably AAC audio. Different takes can have different frame rates and aspect ratios. |
| timeline.json | Optional array of contiguous clips in zero-based frames, e.g. [{"at":0,"f":50},{"at":50,"f":50}] for a 100-frame video. Defaults to a single clip. |
| karaoke.json | Language keys mapped to lists of cues with a and b in milliseconds, text and optional word starts. Use the final cut. |
| en.srt, es.srt, etc. | Additional languages. Supply en.words.json with word start times by cue number if available. Otherwise word positions are estimated. Existing karaoke tracks take precedence. |
| mask.mp4 | Aligned foreground matte with white subjects, black background and the same frame count and fps. Overrides inference. |
| alt-LABEL.mp4 | Aligned alternative mixes or visual versions with identical dimensions and timing. Shared masks require identical framing and movement. |
| mix-LABEL.wav | Final-cut audio for direct A/B switching. M4A, FLAC and MP3 are also accepted. Supply loudness-matched mixes. |
| mic.wav | Optional standalone raw microphone link. It need not be aligned. |
| studio.json | Optional title, bookmarked excerpts, protected top fraction, exposure preference in [0,1] and preview fade lengths in frames. |

Example for studio.json

```json
{"title":"First take","pins":[{"frame":24,"label":"Listen to the join","seconds":3}],"protectTop":0.1,"brightness":0.5,"fadeIn":0,"fadeOut":0}
```

Use 33-point 3D .cube profiles in the standard 0–1 domain. The editor quantizes them to 8-bit RGB previews. The optional ONNX model must take pixel_values, RGB float NCHW 1×3×144×256 in [0,1], and return foreground probabilities 1×1×144×256. The generator samples alternate frames for review, softens the matte and stores mask sheets. Without a matte, color and caption tools still work. Always check moving edges and titles. Model weights are never bundled.

## Review

- Select a take. Play, scrub, step by frame, change speed and volume, open fullscreen or jump through the thumbnail board. Raccordi replays each boundary with context. Optional pins play the requested excerpt.
- Compare full alternate videos with Scambia A/B. Confronta audio A/B switches audio at the current position, with restart, bookmarked excerpts and return to video. Review at matched loudness.
- Colore compares the original and five selective grades. Mostra tutte le LUT adds eight additional profiles plus local LUTs. Set intensity, inspect the matte, adjust background blur from 0 to 30 px and copy the look to all takes. A missing mask disables blur on that take. Check WebGL status before approving.
- Modelli sottotitoli compares nine styles, with per-word and per-phrase stepping, scale, vertical position, reset and batch application. Edit one language at a time and download corrected SRT files separately. Edited phrases retain their cue bounds and use estimated word highlighting until realigned.
- Add notes on a frame, range, clip, take or selected takes. Drag a rectangle on the picture. Use the overview for jumps, edits and deletions. Browser storage is a convenience. Export JSON before moving folders or closing. Import merges notes by ID and restores subtitle edits and settings. Use a distinct project and revision per build. The editor rejects unrelated snapshots. Old bespoke project JSON and other review formats are separate. After recuts, rebind notes against the old and new source maps and verify them before carrying decisions forward.
- JSON captures decisions. It does not encode a final MP4. Keep a separate approved render pipeline. The basic FFmpeg look helper does not reproduce the full selective shader. Do not treat a global LUT alone as a match for the preview.
- A generated review includes the source proxies, audio and subtitles as local data. Keep private builds outside the portable toolkit. Allow space for base64 media and use short review proxies for long sources. Never distribute the project without permission.

## Profile credits

The Amber, Fade, Neon, Film and Portrait LUTs are adapted from [slay](https://www.slaycamera.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), converted to 33³ RGB preview textures. Retain the credits in derived copies. The other eight generated profiles are part of the studio workflow. No project-specific media, proprietary fonts or model weights are required to open the generated demo.
