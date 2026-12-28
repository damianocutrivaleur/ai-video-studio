import { day, firstFrameAt, makeCursor, TimeKey } from "./time";

/* THE STORY IS DATA. Edit this file to change the content; the timing follows by itself.
   Everything below is invented sample content. Replace it with confirmed facts only. */

export type HeroId = "counter";

export type Milestone = {
  date: string;
  title: string;
  body: string;
  /** Opens a full-screen scene after the card. */
  hero?: HeroId;
};

export const MILESTONES: Milestone[] = [
  { date: "2025-01-15", title: "The first version", body: "A small tool for one team" },
  { date: "2025-03-10", title: "Ten teams on board", body: "The same data for everyone", hero: "counter" },
  { date: "2025-06-02", title: "Open to partners", body: "One connection, many services" },
  { date: "2025-09-20", title: "A new engine", body: "Twice the speed, half the steps" },
];

export type Chapter = { n: string; title: string; range: string; from: string };
export const CHAPTERS: Chapter[] = [
  { n: "01", title: "First steps", range: "Jan – Mar 2025", from: "2025-01-01" },
  { n: "02", title: "Built to scale", range: "Apr – Sep 2025", from: "2025-04-01" },
];

/** The measured series that draws the ridge: [date, amount added that day]. Sample data. */
export const SERIES: [string, number][] = Array.from({ length: 40 }, (_, i) => {
  const t = new Date(Date.UTC(2025, 0, 1 + i * 7));
  return [t.toISOString().slice(0, 10), Math.round(10 + i * 2.2 + 9 * Math.sin(i * 1.7))];
});

/** How long the timeline holds on each full-screen scene (frames). */
export const HERO_DWELL: Record<HeroId, number> = { counter: 290 };

/* Pacing at 30 fps. Travel is proportional to elapsed time but clamped, so a quiet month is not dull
   and a busy week is not unreadable. */
export const PACE = {
  start: "2025-01-01",
  end: "2025-09-30",
  framesPerDay: 1.4,
  minTravel: 18,
  maxTravel: 64,
  dwell: 60, // time to read a card
  chapterHold: 74,
  tail: 40,
};

export type Act = {
  keys: TimeKey[];
  cards: { m: Milestone; at: number }[];
  chapters: { chapter: number; from: number; to: number }[];
  heroes: { hero: HeroId; from: number; to: number }[];
  end: number;
};

/** Turns the milestones into a list of (frame, date) keys plus the windows of every card, chapter and scene. */
export const buildAct = (): Act => {
  const keys: TimeKey[] = [[0, PACE.start]];
  const cards: Act["cards"] = [];
  const chapters: Act["chapters"] = [];
  const heroes: Act["heroes"] = [];
  let f = 0;
  let prev = PACE.start;
  let chapterIdx = -1;

  const travel = (to: string) => {
    const d = day(to) - day(prev);
    if (d <= 0) return;
    f += Math.min(PACE.maxTravel, Math.max(PACE.minTravel, Math.round(d * PACE.framesPerDay)));
    keys.push([f, to]);
    prev = to;
  };
  const hold = (frames: number) => {
    f += frames;
    keys.push([f, prev]);
  };

  for (const m of MILESTONES) {
    let next = chapterIdx;
    CHAPTERS.forEach((c, i) => {
      if (i > next && m.date >= c.from) next = i;
    });
    if (next > chapterIdx) {
      chapterIdx = next;
      travel(CHAPTERS[next].from);
      chapters.push({ chapter: next, from: f, to: f + PACE.chapterHold });
      hold(PACE.chapterHold);
    }
    travel(m.date);
    cards.push({ m, at: f });
    if (m.hero) {
      const dwell = HERO_DWELL[m.hero];
      heroes.push({ hero: m.hero, from: f + 50, to: f + dwell - 14 });
      hold(dwell);
    } else {
      hold(PACE.dwell);
    }
  }
  travel(PACE.end);
  hold(PACE.tail);
  return { keys, cards, chapters, heroes, end: f };
};

export const ACT = buildAct();
export const cursorAt = makeCursor(ACT.keys);
/** Frame (inside the climb) at which a date is reached: use it to place any dated effect. */
export const frameOf = (iso: string) => firstFrameAt(cursorAt, day(iso), ACT.end);

const points = SERIES.map(([d, n]) => [day(d), n] as const);
export const TOTAL = points.reduce((s, [, n]) => s + n, 0);
/** Cumulative total at a fractional day, interpolated inside the week. */
export const totalAt = (d: number) => {
  let sum = 0;
  for (let i = 0; i < points.length; i++) {
    const [p, n] = points[i];
    const next = i + 1 < points.length ? points[i + 1][0] : p + 7;
    if (d >= next) sum += n;
    else if (d > p) return sum + (n * (d - p)) / (next - p);
    else return sum;
  }
  return sum;
};
