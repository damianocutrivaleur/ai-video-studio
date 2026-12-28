import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { body, clamp, display, theme } from "../theme";

export const ENDING_DURATION = 170;
export const ENDING_TIMING = { thanks: 20 };

/** The closing card. The last chord of the score lands on ENDING_TIMING.thanks. */
export const Ending: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - ENDING_TIMING.thanks, fps, config: { damping: 200 }, durationInFrames: 24 });
  const out = interpolate(frame, [ENDING_DURATION - 30, ENDING_DURATION - 1], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", opacity: Math.min(s, out) }}>
      <div style={{ fontFamily: display, fontWeight: 900, fontSize: 130, color: theme.white, transform: `translateY(${(1 - s) * 24}px)` }}>THANK YOU</div>
      <div style={{ fontFamily: body, fontSize: 34, color: theme.mist, marginTop: 10 }}>Replace this card with your logo</div>
    </AbsoluteFill>
  );
};
