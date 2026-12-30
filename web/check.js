// Runs the chip the page will use against the Python model's answers.
//   python3 web/vectors.py | node web/check.js build/site
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const page = await import(pathToFileURL(resolve(process.argv[2], "sagitta.js")));
const { events, shifts, efficiency } = JSON.parse(readFileSync(0));
const decide = await page.startChip();

let kept = 0;
for (const { layers, answer, tested } of events) {
  const got = decide(layers);
  assert.deepEqual(got, { ...answer, cycles: 6, tested }, `event ${layers.map((r) => r.toString(16))}`);
  kept += got.keep;
}
assert(events.length > 6000 && kept > 100 && kept < events.length - 100);

// The page's event generator has to match the model's too.
assert.equal(page.EFFICIENCY, efficiency);
for (const [bend, layer, expected] of shifts) assert.equal(page.shift(bend, layer), expected);
for (let bend = -page.MAX_BEND; bend <= page.MAX_BEND; bend++)
  for (const start of page.startRange(bend)) {
    const strips = Array.from({ length: page.LAYERS }, (_, i) => start + page.shift(bend, i));
    assert(strips.every((s) => s >= 0 && s < page.STRIPS), `bend ${bend} leaves the detector`);
    assert.deepEqual(page.makeEvent(start, bend, 0.02, () => 0.5), strips.map((s) => 1 << s));
  }

console.log(`${events.length} events match the Python model, ${kept} kept, all in 6 cycles`);
