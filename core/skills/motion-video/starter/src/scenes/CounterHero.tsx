import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { body, clamp, display, theme } from "../theme";
import { HeroFrame } from "../components/HeroFrame";

const BARS = [12, 18, 15, 26, 31, 29, 42, 48, 57, 72];
/** Exported: the cue sheet puts one tick on each bar and a bell on the final number. */
export const COUNTER_TIMING = { bars: 14, step: 6, best: 92, count: BARS.length };

/** Template of a full-screen scene: bars grow one by one, then the number lands. */
export const CounterHero: React.FC<{ duration: number }> = ({ duration }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const T = COUNTER_TIMING;
  const n = Math.round(interpolate(frame, [T.bars, T.best], [0, 72], { ...clamp, easing: (t) => 1 - Math.pow(1 - t, 3) }));
  const land = spring({ frame: frame - T.best, fps, config: { damping: 12, stiffness: 140 } });
  return (
    <HeroFrame duration={duration} date="10 MAR 2025" title="Ten teams on board" caption="Every bar is one team joining the platform" illustrative>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {BARS.map((v, i) => {
          const s = spring({ frame: frame - T.bars - i * T.step, fps, config: { damping: 200 }, durationInFrames: 18 });
          const h = v * 6.4 * s;
          return <rect key={i} x={160 + i * 100} y={840 - h} width={72} height={h} fill={i === BARS.length - 1 ? theme.accent : "rgba(255,255,255,0.28)"} />;
        })}
        <line x1={160} y1={842} x2={1136} y2={842} stroke={theme.mist} strokeWidth={2} />
      </svg>
      <div style={{ position: "absolute", left: 1260, top: 430 }}>
        <div
          style={{
            fontFamily: display,
            fontWeight: 900,
            fontSize: 220,
            lineHeight: 1,
            color: theme.white,
            fontVariantNumeric: "tabular-nums",
            textShadow: `0 0 ${30 * land}px ${theme.accentGlow}`,
          }}
        >
          {n}
        </div>
        <div style={{ fontFamily: body, fontWeight: 600, fontSize: 26, letterSpacing: "0.2em", color: theme.accent, marginTop: 12 }}>ACTIVE USERS</div>
      </div>
    </HeroFrame>
  );
};
