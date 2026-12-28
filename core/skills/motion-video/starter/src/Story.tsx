import React from "react";
import { AbsoluteFill, Html5Audio, staticFile } from "remotion";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { Backdrop } from "./components/Backdrop";
import { ACT } from "./data/story";
import { Climb } from "./scenes/Climb";
import { Ending, ENDING_DURATION } from "./scenes/Ending";
import { Opening, OPENING_DURATION } from "./scenes/Opening";
import { T, theme } from "./theme";

export const CLIMB_START = OPENING_DURATION - T;
export const ENDING_START = CLIMB_START + ACT.end - T;
export const STORY_DURATION = ENDING_START + ENDING_DURATION;

export const Story: React.FC<{ music?: boolean }> = ({ music = true }) => (
  <AbsoluteFill style={{ backgroundColor: theme.bgDeep }}>
    <Backdrop />
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={OPENING_DURATION}>
        <Opening />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: T })} />
      <TransitionSeries.Sequence durationInFrames={ACT.end}>
        <Climb />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: T })} />
      <TransitionSeries.Sequence durationInFrames={ENDING_DURATION}>
        <Ending />
      </TransitionSeries.Sequence>
    </TransitionSeries>
    {music ? <Html5Audio src={staticFile("audio/score.wav")} /> : null}
  </AbsoluteFill>
);
