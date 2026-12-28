import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { body, theme, clamp, display } from "../theme";

/** Shared shell for hero moments: date + title top-left, caption bottom, fade in/out. */
export const HeroFrame: React.FC<{
  duration: number;
  date: string;
  title: string;
  caption: string;
  illustrative?: boolean;
  children: React.ReactNode;
}> = ({ duration, date, title, caption, illustrative, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inP = spring({ frame, fps, config: { damping: 200 }, durationInFrames: 20 });
  const out = interpolate(frame, [duration - 16, duration], [1, 0], clamp);
  const cap = interpolate(frame, [100, 122], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ opacity: Math.min(inP, out) }}>
      <div style={{ position: "absolute", left: 160, top: 90, transform: `translateY(${(1 - inP) * 24}px)` }}>
        <div style={{ fontFamily: display, fontWeight: 800, fontSize: 26, letterSpacing: "0.24em", color: theme.accent }}>
          {date}
        </div>
        <div
          style={{
            fontFamily: display,
            fontWeight: 900,
            fontSize: 84,
            lineHeight: 1.05,
            color: theme.white,
            marginTop: 8,
            letterSpacing: "0.03em",
            textTransform: "uppercase",
          }}
        >
          {title}
        </div>
      </div>
      {children}
      <div
        style={{
          position: "absolute",
          left: 160,
          top: 940,
          fontFamily: body,
          fontSize: 34,
          color: theme.mist,
          opacity: cap,
          transform: `translateY(${(1 - cap) * 12}px)`,
        }}
      >
        {caption}
      </div>
      {illustrative ? (
        <div
          style={{
            position: "absolute",
            right: 160,
            top: 948,
            fontFamily: body,
            fontSize: 20,
            letterSpacing: "0.16em",
            color: "rgba(255,255,255,0.5)",
          }}
        >
          ILLUSTRATIVE VALUES
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
