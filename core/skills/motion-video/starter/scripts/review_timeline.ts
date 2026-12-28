// Writes the review timeline of the film for the review page (skill video-review): one clip per beat of the story
// (opening, every chapter title, card and full-screen scene, ending), contiguous, in frames of the whole film.
// Run: npx tsx scripts/review_timeline.ts <outDir>        Out: <outDir>/timeline.json and <outDir>/chapters.json
import { mkdirSync, writeFileSync } from "node:fs";
import { ACT, CHAPTERS } from "../src/data/story";
import { CLIMB_START, ENDING_START, STORY_DURATION } from "../src/Story";

const out = process.argv[2] ?? "out/review";
type Beat = { at: number; k: string; file: string; chapter?: string };
const beats: Beat[] = [{ at: 0, k: "opening", file: "scene: Opening", chapter: "Opening" }];
for (const c of ACT.chapters) {
  const ch = CHAPTERS[c.chapter];
  beats.push({ at: CLIMB_START + c.from, k: `chapter-${c.chapter + 1}`, file: `chapter title: ${ch.title}`, chapter: `${ch.n} ${ch.title}` });
}
for (const c of ACT.cards) beats.push({ at: CLIMB_START + c.at, k: `card-${c.m.date}`, file: `card: ${c.m.title}` });
for (const h of ACT.heroes) beats.push({ at: CLIMB_START + h.from, k: `hero-${h.hero}`, file: `scene: ${h.hero}` });
beats.push({ at: ENDING_START, k: "ending", file: "scene: Ending", chapter: "Ending" });

// one clip per distinct start frame, in order; the first beat at a frame names the clip
beats.sort((a, b) => a.at - b.at);
const starts = beats.filter((b, i) => b.at < STORY_DURATION && (i === 0 || b.at !== beats[i - 1].at));
const timeline = starts.map((b, i) => ({ at: b.at, f: (starts[i + 1]?.at ?? STORY_DURATION) - b.at, k: b.k, file: b.file }));
const chapters: Record<string, string> = {};
starts.forEach((b, i) => {
  if (b.chapter) chapters[String(i + 1)] = b.chapter;
});

let pos = 0;
for (const c of timeline) {
  if (c.at !== pos || c.f < 1) throw new Error(`timeline gap at ${c.k} (${c.at} vs ${pos})`);
  pos += c.f;
}
if (pos !== STORY_DURATION) throw new Error(`timeline ${pos} != ${STORY_DURATION}`);
mkdirSync(out, { recursive: true });
writeFileSync(`${out}/timeline.json`, JSON.stringify(timeline, null, 1));
writeFileSync(`${out}/chapters.json`, JSON.stringify(chapters, null, 1));
console.log(`${timeline.length} clips, ${Object.keys(chapters).length} chapters, ${pos} frames -> ${out}`);
