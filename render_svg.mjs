import { readFile, writeFile } from "node:fs/promises";
import { Resvg } from "@resvg/resvg-js";

const [input, output, widthArg] = process.argv.slice(2);

if (!input || !output || !widthArg) {
  console.error("Usage: node render_svg.mjs <input.svg> <output.png> <width>");
  process.exit(1);
}

const width = Number.parseInt(widthArg, 10);
if (!Number.isFinite(width) || width < 1) {
  console.error("Width must be a positive integer.");
  process.exit(1);
}

const svg = await readFile(input);
const renderer = new Resvg(svg, {
  fitTo: {
    mode: "width",
    value: width
  }
});

await writeFile(output, renderer.render().asPng());
