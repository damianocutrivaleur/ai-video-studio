import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { theme } from "../theme";

/** One backdrop for the whole film: a dark field with a slowly drifting grid. */
export const Backdrop: React.FC = () => {
  const shift = (useCurrentFrame() * 0.6) % 160;
  return (
    <AbsoluteFill
      style={{ background: `radial-gradient(ellipse at 72% 12%, ${theme.bgLift} 0%, ${theme.bg} 42%, ${theme.bgDeep} 100%)` }}
    >
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        {Array.from({ length: 14 }).map((_, i) => (
          <line key={`v${i}`} x1={i * 160 - shift} y1={0} x2={i * 160 - shift} y2={1080} stroke={theme.faint} />
        ))}
        {Array.from({ length: 7 }).map((_, i) => (
          <line key={`h${i}`} x1={0} y1={i * 160 + 40} x2={1920} y2={i * 160 + 40} stroke={theme.faint} />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
