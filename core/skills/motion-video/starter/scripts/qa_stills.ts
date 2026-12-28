// Renders chosen frames of a composition as half-size stills, bundling once.
// Run: npx tsx scripts/qa_stills.ts <outDir> <frame> [frame ...]
import path from "node:path";
import { mkdirSync } from "node:fs";
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";

const [outDir, ...frames] = process.argv.slice(2);
const main = async () => {
  mkdirSync(outDir, { recursive: true });
  const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
  const inputProps = { music: false };
  const composition = await selectComposition({ serveUrl, id: "Story", inputProps });
  for (const f of frames.map(Number)) {
    const output = path.join(outDir, `f${String(f).padStart(5, "0")}.jpg`);
    await renderStill({ serveUrl, composition, frame: f, output, imageFormat: "jpeg", jpegQuality: 85, scale: 0.5, inputProps });
    console.log("ok", f);
  }
};
main().catch((e) => {
  console.error(e);
  process.exit(1);
});
