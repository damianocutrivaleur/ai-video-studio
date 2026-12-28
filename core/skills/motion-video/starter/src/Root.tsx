import React from "react";
import { Composition } from "remotion";
import { Story, STORY_DURATION } from "./Story";

export const FPS = 30;

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Story"
    component={Story}
    defaultProps={{ music: true }}
    durationInFrames={STORY_DURATION}
    fps={FPS}
    width={1920}
    height={1080}
  />
);
