import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, Sequence, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { ACT, CHAPTERS, cursorAt, HeroId, PACE, totalAt } from "../data/story";
import { day, fmtDay } from "../data/time";
import { body, clamp, display, mono, theme } from "../theme";
import { CounterHero } from "./CounterHero";

const HEROES: Record<HeroId, React.FC<{ duration: number }>> = { counter: CounterHero };

/* World units: x = time, y = cumulative total. The camera keeps the climber at a fixed point on screen. */
const PX_PER_DAY = 14;
const PX_PER_UNIT = 0.42;
const D0 = day(PACE.start);
const D1 = day(PACE.end);
const X = (d: number) => (d - D0) * PX_PER_DAY;
const Y = (n: number) => -n * PX_PER_UNIT;
const CLIMBER = { x: 1000, y: 760 };

const ChapterTitle: React.FC<{ chapter: number; duration: number }> = ({ chapter, duration }) => {
  const frame = useCurrentFrame();
  const c = CHAPTERS[chapter];
  const o = interpolate(frame, [0, 10, duration - 12, duration], [0, 1, 1, 0], clamp);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", opacity: o }}>
      <div style={{ fontFamily: display, fontWeight: 900, fontSize: 220, color: theme.accent, lineHeight: 1 }}>{c.n}</div>
      <div style={{ fontFamily: display, fontWeight: 900, fontSize: 92, color: theme.white, textTransform: "uppercase" }}>{c.title}</div>
      <div style={{ fontFamily: body, fontWeight: 500, fontSize: 30, color: theme.mist, marginTop: 16 }}>{c.range}</div>
    </AbsoluteFill>
  );
};

/** The spine of the film: a ridge that grows with the data, with cards and full-screen scenes on top. */
export const Climb: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ridge = useMemo(() => {
    const pts: string[] = [];
    for (let d = D0; d <= D1; d++) pts.push(`${X(d)},${Y(totalAt(d))}`);
    return pts;
  }, []);

  const cursor = cursorAt(frame);
  const total = totalAt(cursor);
  const cam = { x: X(cursor), y: Y(total) };

  // the ridge leaves before a full-screen scene arrives and returns after it has gone: texts never cross-fade
  const dim = Math.max(
    0,
    ...[...ACT.chapters, ...ACT.heroes].map((w) => interpolate(frame, [w.from - 10, w.from, w.to, w.to + 10], [0, 1, 1, 0], clamp)),
  );
  const card = [...ACT.cards].reverse().find((c) => frame >= c.at);
  const cardIn = card ? spring({ frame: frame - card.at, fps, config: { damping: 200 }, durationInFrames: 14 }) : 0;

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ opacity: 1 - dim }}>
        <svg width={1920} height={1080} style={{ position: "absolute" }}>
          <defs>
            <clipPath id="past">
              <rect x={0} y={0} width={CLIMBER.x} height={1080} />
            </clipPath>
          </defs>
          <g clipPath="url(#past)">
            <g transform={`translate(${CLIMBER.x - cam.x}, ${CLIMBER.y - cam.y})`}>
              <polygon points={`${X(D0)},3000 ${ridge.join(" ")} ${X(D1)},3000`} fill={theme.accentSoft} />
              <polyline points={ridge.join(" ")} fill="none" stroke={theme.accent} strokeWidth={5} style={{ filter: `drop-shadow(0 0 10px ${theme.accentGlow})` }} />
            </g>
          </g>
          <circle cx={CLIMBER.x} cy={CLIMBER.y} r={11} fill={theme.white} style={{ filter: `drop-shadow(0 0 14px ${theme.accent})` }} />
        </svg>

        <div style={{ position: "absolute", left: 160, top: 90 }}>
          <div style={{ fontFamily: mono, fontWeight: 500, fontSize: 30, color: theme.accent }}>{fmtDay(cursor)}</div>
          <div style={{ fontFamily: display, fontWeight: 900, fontSize: 96, color: theme.white, fontVariantNumeric: "tabular-nums" }}>
            {Math.round(total).toLocaleString("en-US")}
          </div>
        </div>

        {card ? (
          <div
            style={{
              position: "absolute",
              left: CLIMBER.x - 600,
              top: CLIMBER.y - 330,
              width: 560,
              padding: "26px 30px",
              boxSizing: "border-box",
              background: theme.bgDeep,
              borderLeft: `5px solid ${theme.accent}`,
              opacity: cardIn,
              transform: `translateY(${(1 - cardIn) * 20}px)`,
            }}
          >
            <div style={{ fontFamily: mono, fontSize: 20, color: theme.accent }}>{fmtDay(day(card.m.date))}</div>
            <div style={{ fontFamily: display, fontWeight: 800, fontSize: 40, color: theme.white, marginTop: 6 }}>{card.m.title}</div>
            <div style={{ fontFamily: body, fontSize: 25, color: theme.mist, marginTop: 8 }}>{card.m.body}</div>
          </div>
        ) : null}
      </AbsoluteFill>

      {ACT.chapters.map((c) => (
        <Sequence key={`c${c.chapter}`} from={c.from} durationInFrames={c.to - c.from}>
          <ChapterTitle chapter={c.chapter} duration={c.to - c.from} />
        </Sequence>
      ))}
      {ACT.heroes.map((h) => {
        const Hero = HEROES[h.hero];
        return (
          <Sequence key={`h${h.from}`} from={h.from} durationInFrames={h.to - h.from}>
            <Hero duration={h.to - h.from} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
