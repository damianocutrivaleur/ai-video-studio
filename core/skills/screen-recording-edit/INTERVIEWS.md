# Batch interviews

Use a dedicated input folder with one subfolder per take. Keep outputs elsewhere. Run
`python scripts/interview_sync.py INPUT > delays.json` using FFmpeg and NumPy. Each subfolder needs one camera recording with reference sound and one external mic. The script loads audio into memory and works best for short interviews. Output contains local folder names. Keep it private.

The five rows per take give camera seconds, microphone offset in seconds and normalized correlation. A positive offset means microphone time equals camera time plus offset. For a negative offset trim the camera lead or pad the mic. Inspect weak matches, edge hits, repeated content, drift and missing files manually. Check speech at the start, middle and end even for candidates. The command proposes offsets and never renders.

## Repeatable edit

1. Freeze sources. Record the frame rate as a fraction and store keep ranges in camera frames with exclusive ends. Apply the offset once. Check joins for clicks and clipped syllables, and add short fades. Preserve a map from source to output frames.
2. Share framing, titles and color defaults across takes. Keep overrides per voice and take. Compare dry and processed speech on identical words after loudness matching and peak checks. Preserve a reversible approved mix.
3. Preview foreground masks at moving edges, glasses and hands. Protect overlays. Compare color variants on the same frame. Save the chosen look and radius with the version.
4. Time words in the spoken language, mark translation timings as estimates and remap after each cut. Keep separate subtitle tracks.
5. Generate one offline review page per cut with video-review. Preserve version, frame rate and timeline with exported JSON. Recheck notes against source frames after recuts. Render from sources and verify duration, sync, audio, captions and export playback.
6. Keep client assets, model weights, third-party LUTs and review notes outside this kit. Document dependencies separately. The tools below cover the subsequent steps.

## Portable tools

Use Python 3.11+, FFmpeg and NumPy. The optional voice and person plugins require onnxruntime. The voice plugin also needs scipy. Install in the project environment and keep models outside the kit. Use local, trusted, appropriately licensed model files. Execute heavy jobs one at a time.

1. Pair and verify offsets as above. Run `python scripts/pause_candidates.py mic.wav --words words.json > suggestions.json`. The transcript is optional. It is a list of objects with word, start and end in mic seconds. Inspect proposed pauses and filler words in context. Subtract the signed mic offset to map to camera seconds. Preserve breaths, meaningful hesitation and speaker handoffs. Use approved keep ranges only.
2. For an optional cleaned mic run `python scripts/voice_clean.py mic.wav model.onnx mix.wav --wet 0.65`. This adapter expects the 48 kHz MossFormer2 export with features input, 180 features and a spectral mask. Compare the same phrase at equal perceived loudness and check for artifacts. Keep the dry file. A separate room model is not bundled.
3. Use constant-rate source video, a full-length mic and a plan file relative to its own directory. Example for a 25 fps source with two approved ranges, first frame included and last excluded.

```json
[{"id":"take01","camera":"camera.mp4","mic":"mix.wav","fps":"25","mic_trim_s":0.5,"keep":[[0,150],[175,300]]}]
```

Run `python scripts/interview_batch.py plan.json NEW_OUTPUT`. Each range needs five milliseconds of audio handles at internal joins. The renderer crossfades audio for 10 ms without shortening the video, writes a frame map and checks the output. Inspect failures before use. Keep the input filenames local.

4. Grade and/or blur before overlaying titles with `python scripts/interview_look.py video.mp4 alt-grade.mp4 --cube look.cube --people people.onnx --radius 12`. The model must accept pixel_values RGB floats 0–1 in NCHW at 256 by 144 and return foreground probabilities N×1×144×256. Use CFR inputs with MP4-compatible audio. Verify hair, hands, glasses and motion. Render alternatives separately.
5. See [the advanced offline editor](../video-review/STUDIO.md) for subtitles, side-by-side project organization and timed JSON feedback. Keep model versions and approvals with the project. Archive source, revision notes, final clips and separate subtitle tracks by cut.
