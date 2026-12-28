import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { clamp, display, mono, T as FADE, theme } from "../theme";

export const OPENING_DURATION = 150;
/** Exported so the cue sheet can put a sound on every key and on the title. */
export const OPENING_TIMING = { text: "> hello, world", type: 12, cps: 1.4, title: 66 };
export const typedAt = (n: number) => OPENING_TIMING.type + Math.ceil(n / OPENING_TIMING.cps);

/** Cold open: one typed line, then the title. */
export const Opening: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const T = OPENING_TIMING;
  const n = Math.max(0, Math.min(T.text.length, Math.floor((frame - T.type) * T.cps)));
  const title = spring({ frame: frame - T.title, fps, config: { damping: 200 }, durationInFrames: 24 });
  const line = interpolate(frame, [T.title - 8, T.title], [1, 0], clamp);
  // the title is gone before the next part fades in, so the two texts never overlap
  const out = interpolate(frame, [OPENING_DURATION - FADE - 12, OPENING_DURATION - FADE], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", opacity: out }}>
      <div style={{ position: "absolute", fontFamily: mono, fontSize: 54, color: theme.accent, opacity: line }}>
        {T.text.slice(0, n)}
        <span style={{ opacity: Math.floor(frame / 8) % 2 ? 0 : 1 }}>▌</span>
      </div>
      <div style={{ textAlign: "center", opacity: title, transform: `scale(${0.94 + 0.06 * title})` }}>
        <div style={{ fontFamily: display, fontWeight: 900, fontSize: 120, color: theme.white, textTransform: "uppercase" }}>
          From zero to scale
        </div>
        <div style={{ fontFamily: display, fontWeight: 800, fontSize: 30, letterSpacing: "0.24em", color: theme.accent, marginTop: 14 }}>
          A SAMPLE STORY
        </div>
      </div>
    </AbsoluteFill>
  );
};
