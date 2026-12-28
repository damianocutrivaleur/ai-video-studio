import { Easing, interpolate } from "remotion";

const DAY_MS = 86400000;
export const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

/** Days since epoch for an ISO date (YYYY-MM-DD). */
export const day = (iso: string) =>
  Math.round(Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / DAY_MS);

/** Days since epoch for the first day of a month (month is 0-based, may overflow). */
export const monthStart = (y: number, m: number) => Math.round(Date.UTC(y, m, 1) / DAY_MS);

/** "05 NOV 2025" */
export const fmtDay = (d: number) => {
  const t = new Date(Math.floor(d) * DAY_MS);
  return `${String(t.getUTCDate()).padStart(2, "0")} ${MONTHS[t.getUTCMonth()]} ${t.getUTCFullYear()}`;
};

export type TimeKey = [frame: number, iso: string];

/** Piecewise cursor: frame -> fractional day, eased per segment. Equal dates make a hold. */
export const makeCursor = (keys: TimeKey[]) => {
  const frames = keys.map((k) => k[0]);
  const days = keys.map((k) => day(k[1]));
  return (frame: number) =>
    interpolate(frame, frames, days, {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.quad),
    });
};

/** First frame at which the cursor reaches a given day. */
export const firstFrameAt = (cursor: (f: number) => number, d: number, maxFrame: number) => {
  for (let f = 0; f <= maxFrame; f++) {
    if (cursor(f) >= d - 1e-6) return f;
  }
  return Number.POSITIVE_INFINITY;
};
