/* One recording shot inside a framed panel, with its caption under it. Copy into a Remotion project (src/components).
   The clip comes from cut_clips.py, already cropped and scaled to the panel size, so it is shown 1:1 and held still:
   no zoom, no pan. A short flash and a 5-frame jitter mark the cut; the caption arrives 4 frames later.
   Use it inside a <Sequence durationInFrames={clip frames}> so useCurrentFrame() starts at 0 on the cut.

     <Sequence from={120} durationInFrames={150}>
       <RecordingShot src="clips/c01.mp4" caption="Screen an index by country and sector" />
     </Sequence>
*/
import React from "react";
import { AbsoluteFill, interpolate, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export type Panel = { x: number; y: number; w: number; h: number };
/** 1600x900 on a 1920x1080 frame: room above for a section tag and below for the caption */
export const PANEL: Panel = { x: 160, y: 92, w: 1600, h: 900 };

export const RecordingShot: React.FC<{
  /** path under public/, for example "clips/c01.mp4" */
  src: string;
  caption?: string;
  panel?: Panel;
  /** shown while the video loads and around the picture */
  background?: string;
  border?: string;
  captionColor?: string;
  fontFamily?: string;
}> = ({ src, caption, panel = PANEL, background = "#0b1220", border = "rgba(120, 190, 255, 0.7)", captionColor = "#ffffff", fontFamily = "sans-serif" }) => {
  const frame = useCurrentFrame();
  const flash = interpolate(frame, [0, 7], [0.45, 0], clamp);
  const jitter = frame < 5 ? [10, -7, 5, -3, 1][frame] : 0;
  const cap = interpolate(frame, [4, 16], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: panel.x - 2,
          top: panel.y - 2,
          width: panel.w + 4,
          height: panel.h + 4,
          border: `2px solid ${border}`,
          boxShadow: "0 30px 80px rgba(0, 0, 0, 0.55)",
          background,
        }}
      />
      <div style={{ position: "absolute", left: panel.x, top: panel.y, width: panel.w, height: panel.h, overflow: "hidden", background }}>
        <OffthreadVideo
          src={staticFile(src)}
          muted
          style={{ position: "absolute", left: 0, top: 0, width: panel.w, height: panel.h, transform: `translateX(${jitter}px)` }}
        />
        <AbsoluteFill style={{ background: "#ffffff", opacity: flash }} />
      </div>
      {caption ? (
        <div
          style={{
            position: "absolute",
            left: panel.x,
            top: panel.y + panel.h + 22,
            fontFamily,
            fontWeight: 500,
            fontSize: 31,
            color: captionColor,
            opacity: cap,
            transform: `translateY(${(1 - cap) * 10}px)`,
          }}
        >
          {caption}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
