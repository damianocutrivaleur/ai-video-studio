import { loadFont as loadDisplay } from "@remotion/google-fonts/Figtree";
import { loadFont as loadBody } from "@remotion/google-fonts/Inter";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";

/* The whole look lives here. Change this file to rebrand the video. */
export const theme = {
  bg: "#101828",
  bgDeep: "#0a101c",
  bgLift: "#24344f",
  accent: "hsl(168, 70%, 50%)",
  accentGlow: "hsla(168, 70%, 50%, 0.35)",
  accentSoft: "hsla(168, 70%, 50%, 0.14)",
  white: "#ffffff",
  mist: "rgba(255, 255, 255, 0.72)",
  faint: "rgba(255, 255, 255, 0.08)",
};

export const { fontFamily: display } = loadDisplay("normal", { weights: ["700", "800", "900"], subsets: ["latin"] });
export const { fontFamily: body } = loadBody("normal", { weights: ["400", "500", "600"], subsets: ["latin"] });
export const { fontFamily: mono } = loadMono("normal", { weights: ["400", "500"], subsets: ["latin"] });

/** Cross-fade length between the main parts. Neighbours overlap by T frames, so every start moves back by T. */
export const T = 15;

/** Stops interpolate() from running past its range. Use it almost always. */
export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
