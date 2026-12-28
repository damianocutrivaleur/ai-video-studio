# Motion-graphics video pipeline

How to make a branded motion-graphics video entirely from code: animation, editing, music and sound effects.
This guide is written for a person or an AI coding agent on a new machine. The `starter/` folder next to it is a
small working project (about 40 seconds, invented content) that runs every step below. It is part of the video
editing kit: for shots of a real app see the skill `screen-recording-edit`, for reviewer notes the skill `video-review`.

No After Effects, Premiere, Figma, stock footage or sample library is involved. The agent writes code, the code
renders the film, and the film is checked by looking at its frames.

## 1. How it fits together

```
brief + rules ──> TIMELINE.md ──> STORYBOARD.md ──> src/data/story.ts        (the story is data)
                  confirmed facts   scenes, text            │
                                                            ▼
                              buildAct(): milestones ──> frames for every card, chapter and scene
                                            │                              │
                                            ▼                              ▼
                                 React scenes (Remotion)        scripts/plan.ts ──> audio/cues.json
                                            │                                              │
                                            │                         scripts/score.py ──> public/audio/score.wav
                                            ▼                                              │
                                     remotion render  <────────────────────────────────────┘
                                            │
                                            ▼
                        MP4 ──> contact sheet + stills (look at them) ──> fixes ──> share copy
```

The key idea: **one source of truth for time**. Scenes export their timing constants. The same constants drive the
animation and the cue sheet, so when the story changes, picture and sound move together and nobody re-syncs by hand.

## 2. Tools

| Job | Tool | Version used |
|---|---|---|
| Animation, editing, MP4 render | Remotion (React + TypeScript) on Node.js | 4.0.551, Node 24 |
| Graphics | SVG and CSS written in the components | – |
| Scene transitions, path drawing | `@remotion/transitions`, `@remotion/paths` | 4.0.551 |
| Fonts | Google Fonts through `@remotion/google-fonts` | 4.0.551 |
| Music and sound effects | Python synthesizer on numpy and scipy | Python 3.13, numpy 2.5.5, scipy 1.18.1 |
| Cue sheet, still frames | TypeScript scripts run with `tsx` | 4.23.15 |
| Contact sheets, compression, loudness | FFmpeg (full build) | 9.1 |
| Voice-over (optional) | edge-tts | 7.4.2 |

Two conditions to check first:

- Check [Remotion licensing](https://www.remotion.dev/docs/license) before use.
- **edge-tts is an online Microsoft service.** It receives the script text, so never send it confidential content.

Rendering needs internet access the first time (npm packages, the headless browser that Remotion downloads) and for
Google Fonts. Everything else runs locally.

## 3. Set up a new machine

Windows, in PowerShell. On macOS or Linux install the same four programs with the system's package manager and use
`.venv/bin/python` in place of `.venv\Scripts\python.exe`.

```powershell
winget install Git.Git; winget install OpenJS.NodeJS.LTS; winget install Python.Python.3.13; winget install Gyan.FFmpeg
```

Reopen the terminal so the new programs are on the PATH. Then, inside `starter/`:

```powershell
npm ci
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Build the sample film once, before changing anything:

```powershell
npm run cues
.\.venv\Scripts\python.exe scripts\score.py
npm run render
```

The result is `out/story.mp4`. If it plays with picture and sound, the machine is ready.
`npm run studio` opens a live preview with a timeline in the browser.

Keep every `remotion` and `@remotion/*` package on exactly the same version. Mixed versions fail in confusing ways.

## 4. What is in the starter

| File | Role |
|---|---|
| `src/theme.ts` | The whole look: colours, three fonts, cross-fade length, the `clamp` helper |
| `src/data/story.ts` | **The content**: milestones, chapters, data series, pacing, and `buildAct()` |
| `src/data/time.ts` | Dates to frames and back: `makeCursor`, `firstFrameAt`, `fmtDay` |
| `src/Story.tsx` | Puts opening, climb and ending in sequence and adds the audio track |
| `src/scenes/Climb.tsx` | The spine: a ridge drawn from real data, with a camera, cards and overlays |
| `src/scenes/CounterHero.tsx` | Template of a full-screen scene. Copy it to make a new one |
| `src/components/HeroFrame.tsx` | Shared shell of full-screen scenes: date, title, caption, fades |
| `scripts/plan.ts` | Prints the frame plan and writes `audio/cues.json` |
| `scripts/score.py` | Synthesizer, arrangement, effects on cues, mix and mastering |
| `scripts/qa_stills.ts` | Renders single frames for review, bundling only once |
| `scripts/review_timeline.ts` | Writes the timeline of the cut for the review page (`npm run review -- <dir>`) |

## 5. The process, step by step

### Step 1: brief and rules

Write down before any code:

- audience, purpose, language, length, where it will be shown;
- brand: palette, fonts, logo files;
- **a list of what must never appear**: names, amounts, clients, products, partners, wording. Repeat it at the top of
  the storyboard and of `story.ts`. Every review adds rules here; a rule given once holds for every later cut.

### Step 2: collect the facts

Build `TIMELINE.md` with one row per fact: date, fact, source, confirmed or not. Only confirmed rows reach the screen.
When two sources disagree on a date, ask the owner. Good sources are git history, release notes and announcements.

For a film about a software project, the commit history gives a real data series to draw:

```bash
git clone --bare --filter=blob:none <repo-url> repo.git
git -C repo.git log --all --format=%ad --date=short | sort | uniq -c
```

Write down the counting rule next to every number shown (what is included, what is excluded, as of which date), so it
can be recounted the same way for the next version.

### Step 3: storyboard

`STORYBOARD.md`: one row per scene with time, chapter, what is on screen, and the exact text. Find **one visual metaphor**
for the whole film and let real data draw it. Our first film used a mountain whose height was the cumulative work, with a
climber walking up the ridge; the finale zoomed out to the whole mountain. One strong idea beats ten unrelated effects.

Alternate two rhythms: short cards on the spine (about 2 seconds) and full-screen scenes for the moments that matter
(8 to 10 seconds). About one full-screen scene every 20 seconds works well.

### Step 4: the timeline engine

Edit `MILESTONES` and `CHAPTERS` in `src/data/story.ts`. `buildAct()` then assigns the frames:

- travel between two dates is proportional to the days between them, but clamped (18 to 64 frames), so quiet months are
  not dull and busy weeks stay readable;
- the timeline stops on every card (60 frames), chapter title (74) and full-screen scene (`HERO_DWELL`).

Adding a milestone is one line of data. Everything after it shifts by itself, including the sound.

### Step 5: scenes

To add a full-screen scene:

1. Copy `CounterHero.tsx`. Keep `HeroFrame` as its shell.
2. Export a `*_TIMING` constant with every frame at which something lands.
3. Register the scene in three places: `HeroId` and `HERO_DWELL` in `story.ts`, and `HEROES` in `Climb.tsx`.
4. Add its cues in `scripts/plan.ts`, using the exported timing.

Rules that keep the motion clean:

- Everything is a pure function of `useCurrentFrame()`. No CSS transitions or animations, no timers, and no
  `Math.random()` (use Remotion's `random(seed)`). Otherwise the render flickers.
- Use `spring()` for things that arrive (`damping: 200` for calm, about 12 for a small bounce) and `interpolate()` with
  `clamp` for everything that follows a curve.
- One thing moves at a time. Stagger lists by 4 to 10 frames per item.
- Never cross-fade two texts. The old one leaves before the new one arrives (`dim` in `Climb.tsx`).
- Set `fontVariantNumeric: "tabular-nums"` on counters, or the digits jitter.
- Leave text on screen long enough to read it twice. A caption needs at least 2.5 seconds.
- Rebuild interfaces as simple animated drawings instead of screenshots. They look better, and no real data leaks.
  Mark invented numbers as "Illustrative values" (`illustrative` on `HeroFrame`).
- Load images with `<Img>` and `staticFile()`, so the render waits for them. Look at all logos together before choosing:
  some stored logos are blurry or wrong.

### Step 6: the cue sheet

`npm run cues` writes `audio/cues.json`: the sections of the film, and one cue for every event that deserves a sound
(`{ "f": 403, "type": "hero", "v": "counter" }`). Frames are global, counted from the start of the film. The command
also prints the plan, which gives the frame numbers needed for review stills.

### Step 7: music and effects

`scripts/score.py` generates the whole track. Nothing is sampled or downloaded, so there are no music rights to clear.

- **Instruments:** pad, choir, bass, pluck, supersaw stab, kick, clap, hat, tom, crash, and the cinematic "braam".
- **Effects:** impact, whoosh, riser, blip, bell, key tap, zap, tick, shimmer, rumble, scan.
- **Arrangement:** 120 BPM, A minor, chords Am–F–C–G. Bars are counted backwards from the final chord, so the last chord
  (C) always lands exactly on the closing card, whatever the length of the film.
- **Effects on cues:** one branch per cue type. The same action always makes the same sound. An unknown cue type stops
  the script on purpose.
- **Mix:** pads and bass duck under the kick, then ping-pong delay, reverb, loudness levelling and soft clipping, with
  1 dB of headroom.

The most important lesson: **use one continuous track from the first frame to the last.** Stopping, restarting or
ducking the music at each scene sounds like a bad cut. Let layers enter at the chapters and never leave; effects sit on top.
With a longer film, add one `bar_of(S["chN"])` per chapter and bring in a new layer there.

The random seed is fixed, so the same cue sheet always produces the same track.

### Step 8: render

```powershell
npx tsc
npm run cues
.\.venv\Scripts\python.exe scripts\score.py
npm run render
```

Always in this order: if the story changed, the cue sheet and the score must be regenerated before rendering. On our PC a
5-minute film at 1080p and 30 fps takes about 9 minutes, and the 40-second sample under 2 minutes.

### Step 9: check the film by looking at it

This step finds most defects. A render that finishes without errors can still have overlapping or clipped text.

```powershell
npm run stills -- out/qa 80 450 700
```

```powershell
ffmpeg -y -v error -i out/story.mp4 -vf "fps=1/2,scale=480:-1,tile=4x6" -frames:v 1 out/sheet.jpg
```

The first command renders single frames before the full render; pick two or three per new scene: elements arriving,
everything on screen, just before the exit. The second makes a contact sheet of the finished film, one frame every
2 seconds (for a 5-minute film use `fps=1/6` and `tile=7x7`). Open the images and look for:

- text that overlaps, wraps, touches the edge or is cut;
- captions that appear too late or leave too early;
- two texts visible together during a transition;
- wrong numbers, dates and spelling, and anything on the "never show" list.

Fix, render the stills again, and only then render the full film.

### Step 10: share copy

```powershell
ffmpeg -y -v error -i out/story.mp4 -c:v libx264 -crf 28 -preset slow -pix_fmt yuv420p -af "volume=-1dB,alimiter=limit=0.89:level=false" -c:a aac -b:a 160k -movflags +faststart out/story_share.mp4
```

Project the original; send the share copy. For a 5-minute film this takes about 85 MB down to 29 MB. A lower `-crf` means
better quality and a larger file.

### Step 11: review and next cut

- Number the cuts (`story_cut1.mp4`, `cut2`, …) and never overwrite a cut somebody has seen.
- Collect notes with the review page (skill `video-review`): `npm run review -- out/review/V1` writes the timeline,
  `generate.py` the page; the reviewer's exported notes come back bound to the clips with `bind_notes.py`.
- Write the reviewer's decisions, with the date, at the top of `STORYBOARD.md`. They override the earlier plan.
- Commit after every cut. Sources go to git; `out/`, the WAV and `node_modules/` do not.
- Our film took six cuts. Most comments were about wording and facts, not animation, so get the text approved early.

## 6. Problems we hit, and the fix

| Problem | Fix |
|---|---|
| Music seemed to "cut" at every scene change | One continuous score; layers enter on the bar and stay |
| Added scenes put the music out of step | Tie layers to section names in the cue sheet, not to seconds |
| A title overlapped the next chapter card | Fade the text out before the cross-fade starts |
| A long title ran off the frame | Contact sheet after every change; shorten the text before shrinking the font |
| FFmpeg on Windows rejects `*.jpg` patterns | Name the stills `s001.jpg`, `s002.jpg`, … and use `s%03d.jpg` |
| `ffmpeg` not found after installing it | Reopen the terminal; winget changes the PATH only for new ones |
| A change arrived while a render was running | Stop it, change the code, then repeat steps 6 to 8 in full |
| The share copy was over the size limit | Raise `-crf` by one and encode again |
| The PC froze during a render (every processor at 100%) | `--concurrency 2` and the light runner (`run_light`), one heavy job at a time |

## 7. Instructions to give an AI agent

Paste this at the start of a session on the new machine, with the brief below it:

> Read PIPELINE.md and make the sample film in `starter/` work first. Then build my video with the same pipeline.
> Start with TIMELINE.md (facts with sources) and STORYBOARD.md (scenes and exact text), and show me both before writing scenes.
> Keep all content in `src/data/story.ts` and the look in `src/theme.ts`. Export the timing of every scene and drive the
> sound from the cue sheet. Use one continuous music track. After each render, make a contact sheet, look at it and fix what is
> wrong before you show me the cut. Never invent facts or numbers; mark sample values as illustrative.
>
> Brief: audience, purpose, length, language, brand colours, fonts and logo, key moments with dates, and what must never appear.
