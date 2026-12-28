# Recording a screen at full quality

Measured on a dense web page (small text, coloured badges), comparing the recording with the browser itself:

| Variant | Similarity (SSIM, PSNR) |
|---|---|
| 1:1, 4:2:0 colour, quality 23 (a typical "high quality" preset) | 0.9929, 34.3 dB |
| 1:1, 4:2:0 colour, quality 16 | 0.9942, 34.5 dB |
| 1:1, **4:4:4 colour**, quality 16 | **0.9990, 50.1 dB** |
| 1.33x zoom on a detail, recorded on a 1920x1080 screen | 0.859, 20.5 dB (visibly blurred) |
| 1.33x zoom on a detail, recorded on a 2560x1440 screen | **0.995, 34.5 dB** |

What matters most: record 1:1 (no scaling), keep full colour resolution (4:4:4: coloured text and badges stay sharp),
and record a larger screen than the film if any detail will be enlarged. The quality level matters little on a still
page and more while the page scrolls.

## Screen and browser

- Best: a 2560x1440 screen with the browser at 133% zoom. The page lays out exactly as on a 1920x1080 screen, drawn
  with a third more pixels: full-frame shots come out sharper and a detail can be enlarged up to 1.33x without loss.
- A 1920x1080 screen gives a perfect 1:1 full frame for a 1080p film, but any enlargement is soft.
- Own browser profile, full screen, no tabs, address bar (the domain stays off screen) or extensions, demo account.
  Close notification sources and turn on Do Not Disturb.

## OBS settings (a new profile, so the usual one stays as it is)

Settings, Video
- Base (canvas) resolution = output (scaled) resolution = the screen's native resolution; 60 fps.

Settings, Advanced
- Colour format **I444**, colour space **Rec. 709**, colour range **Partial**.
- Recording: **Automatically remux to MP4** on.

Settings, Output, mode **Advanced**, Recording
- Type Standard, format **MKV** (survives a crash; remuxed to MP4 at the end; use the MP4).
- Encoder: the hardware H.264 encoder (NVIDIA NVENC, AMD AMF, Apple VideoToolbox) or x264; rescale output off.
- Rate control **CQP**, level **16**, keyframe interval **1 s**, a slow/high-quality preset, profile high
  (High 4:4:4 Predictive is chosen automatically with I444).
- If the hardware encoder refuses I444: HEVC with I444, or NV12 at CQ 14.

Settings, Audio
- Desktop audio and microphone off: the music is added in the edit, and notification sounds stay out.

Scene
- One source: display capture of that screen, position 0,0, scale 1.0, no other source. Cursor capture on for a
  person driving with calm movements, off when an agent drives (the motion then comes from scripted scrolling).

## Every take

1. Do Not Disturb on, page loaded and settled for a second.
2. Start recording, wait 2 s, perform the shot list slowly: rest before each click, scroll slowly. Wait 2 s at the end.
3. After the first take, check the OBS log for skipped or lagged frames and the file with ffprobe: native size,
   60 fps, yuv444p. An empty audio track (no sources) is harmless: the cutter ignores audio.
4. Keep heavy jobs (renders, cuts) off the machine while it records.
