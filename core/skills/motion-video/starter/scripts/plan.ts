// Prints the plan of the film and writes the cue sheet that the score reads.
// Run: npx tsx scripts/plan.ts        Out: audio/cues.json
import { mkdirSync, writeFileSync } from "node:fs";
import { ACT, CHAPTERS } from "../src/data/story";
import { CLIMB_START, ENDING_START, STORY_DURATION } from "../src/Story";
import { COUNTER_TIMING } from "../src/scenes/CounterHero";
import { ENDING_TIMING } from "../src/scenes/Ending";
import { OPENING_TIMING, typedAt } from "../src/scenes/Opening";

const FPS = 30;
type Cue = { f: number; type: string; v?: number | string };
const cues: Cue[] = [];
/** f is always a frame of the whole film, never of a single scene. */
const cue = (f: number, type: string, v?: number | string) => cues.push({ f: Math.round(f), type, v });

/* opening */
[...OPENING_TIMING.text].forEach((ch, i) => cue(typedAt(i + 1), ch === " " ? "space" : "key"));
cue(OPENING_TIMING.title, "title");

/* the climb */
const A = CLIMB_START;
for (const c of ACT.chapters) cue(A + c.from, "chapter", c.chapter);
for (const c of ACT.cards) if (!c.m.hero) cue(A + c.at, "card");
for (const h of ACT.heroes) {
  const H = A + h.from;
  cue(H, "hero", h.hero);
  if (h.hero === "counter") {
    for (let i = 0; i < COUNTER_TIMING.count; i++) cue(H + COUNTER_TIMING.bars + i * COUNTER_TIMING.step, "bar", i);
    cue(H + COUNTER_TIMING.best, "best");
  }
}

/* ending */
const END = ENDING_START + ENDING_TIMING.thanks;
cue(END, "thanks");

cues.sort((a, b) => a.f - b.f);
const sections = [
  { name: "opening", f: 0 },
  ...ACT.chapters.map((c) => ({ name: `ch${c.chapter + 1}`, f: A + c.from })),
  { name: "thanks", f: END },
];
mkdirSync("audio", { recursive: true });
writeFileSync("audio/cues.json", JSON.stringify({ fps: FPS, total: STORY_DURATION, sections, cues }, null, 1));

for (const c of ACT.chapters) console.log(`chapter ${CHAPTERS[c.chapter].n}  ${A + c.from}-${A + c.to}`);
for (const c of ACT.cards) console.log(`card ${A + c.at}  ${c.m.date}  ${c.m.title}`);
for (const h of ACT.heroes) console.log(`scene ${h.hero}  ${A + h.from}-${A + h.to}`);
console.log(`total ${STORY_DURATION} frames = ${(STORY_DURATION / FPS).toFixed(1)} s; ${cues.length} cues`);
