---
name: motion-video
description: Make a branded motion-graphics video entirely from code with Remotion (React + TypeScript) and a synthesized music track, then check it by looking at its frames. Use it whenever someone asks for an explainer, a product or company story, a launch or milestone film, an intro, an animated timeline, or any video built from data, text and graphics rather than filmed footage, even if they do not say "Remotion" or "skill". Pairs with screen-recording-edit (shots of a real app inside the film) and video-review (notes from the reviewer).
---

Before changing this library, resolve the real skill directory and read [the shared maintenance rules](../../../AGENTS.md). Keep production files outside the kit.

# Motion video from code



## Remotion workflow

Everything is code: the story is data, React scenes animate it, a Python synthesizer writes the music from a cue sheet
taken from the same timing, Remotion renders the MP4. No editor, stock footage or sample library.

`PIPELINE.md` (next to this file) is the full method: tools, machine setup, the eleven steps, the problems already hit.
Read it before the first video on a machine. `starter/` is a small working project (about 40 seconds, invented
content) that runs every step: build it once before changing anything.

## Workflow

1. **Brief and rules.** Audience, purpose, length, language, where it is shown, brand (palette, fonts, logos) and the
   list of what must never appear (names, amounts, clients, partners, internal wording, logins). Repeat the list at
   the top of the storyboard and of the story data. Every review adds rules; a rule given once holds for every cut.
2. **Facts.** `TIMELINE.md`: one row per fact with date, source, confirmed or not. Only confirmed rows reach the
   screen. Never invent a number; mark sample values "Illustrative values".
3. **Storyboard.** `STORYBOARD.md`: scenes, timing, exact text. One visual metaphor for the whole film, drawn by real
   data. Show timeline and storyboard to the owner before writing scenes: most review notes are about words and facts.
4. **Build.** Copy `starter/` into a new project folder, then follow PIPELINE.md steps 4 to 7: content in
   `src/data/story.ts`, look in `src/theme.ts`, every scene exports its timing, the cue sheet and the music follow it.
5. **Render and look.** `npx tsc`, `npm run cues`, the score, `npm run render`. Then stills and a contact sheet; open
   them and fix overlaps, clipped text, early or late captions and anything on the never-show list before showing a cut.
6. **Review.** `npm run review -- out/review/V1` writes the timeline of the cut for the **video-review** skill. Number
   the cuts, never overwrite one somebody has seen, write the reviewer's decisions at the top of the storyboard.
7. **Export.** Master for projection, share copy for sending (PIPELINE.md step 10).

## Rules that keep it clean

- One source of truth for time: scenes export their timing; animation and cue sheet both read it.
- Everything is a pure function of `useCurrentFrame()`: no CSS transitions, timers or `Math.random()`.
- One continuous music track from first to last frame; layers enter at chapters and stay. Effects sit on top.
- One thing moves at a time; never cross-fade two texts; captions stay at least 2.5 s.
- Rebuild interfaces as simple animated drawings, or use real recordings through screen-recording-edit; never
  screenshots with real data.
- Keep every `remotion` and `@remotion/*` package on exactly the same version.

## Heavy jobs

A render can take every processor and freeze a workstation. Run renders and ffmpeg one at a time, and on a machine
that struggles through `run_light.ps1` (Windows) or `run_light.sh` (macOS, Linux) from the screen-recording-edit
skill, with `--concurrency 2` on `remotion render`.

## Before an external release

Check [Remotion licensing](https://www.remotion.dev/docs/license) before use. Check the rights to every logo and name shown. edge-tts (optional
voice-over) is an online service: never send it confidential text.
