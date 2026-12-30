// Drives the compiled chip through its pins, and makes events to send it.
// Nothing here decides anything: every answer is read from the chip.
import loadChip from "./chip.js";

export const LAYERS = 6, STRIPS = 16;
const S_READY = 1 << 4, M_VALID = 1 << 3;       // uio pins the chip drives
const S_VALID = 1 << 5, M_READY = 1 << 6;       // uio pins we drive

const signed = (three) => three & 4 ? three - 8 : three;

export async function startChip() {
  const chip = await loadChip();
  for (let i = 0; i < 5; i++) chip._cycle(0, 0, 0);

  // Send one event as 12 bytes and wait for the answer. `layers` is six 16-bit
  // numbers. `cycles` counts clock edges from the one that takes the last byte to
  // the one where the answer can be read, as tb/test_chip.py does.
  return function decide(layers) {
    for (const row of layers)
      for (const byte of [row & 255, row >> 8])
        if (!(chip._cycle(1, byte, S_VALID | M_READY) >> 8 & S_READY))
          throw new Error("the chip wasn't ready for a byte");

    const tested = [];
    for (let cycles = 1; cycles <= 50; cycles++) {
      const pins = chip._cycle(1, 0, M_READY), uo = pins & 255, uio = pins >> 8;
      const inside = chip._inside();
      if (inside >> 10 & 1)
        tested.push({ bend: signed(inside & 7), start: inside >> 3 & 15, count: inside >> 7 & 7 });
      if (uio & M_VALID)
        return { keep: uo >> 7 & 1, count: uo >> 4 & 7, start: uo & 15, bend: signed(uio & 7),
                 cycles, tested };
    }
    throw new Error("the chip didn't answer");
  };
}

// The event generator from model/events.py. check.js compares the two.
export const MAX_BEND = 10, EFFICIENCY = 0.97;

// Sideways movement at a layer: bend * layer / 5, rounded, halves away from 0.
export function shift(bend, layer) {
  const size = Math.floor((2 * Math.abs(bend) * layer + 5) / 10);
  return bend < 0 ? 0 - size : size;
}

// Starting strips that keep the particle inside the detector at every layer.
export const startRange = (bend) => [Math.max(0, -bend), Math.min(STRIPS, STRIPS - bend) - 1];

export function makeEvent(start, bend, noise, random = Math.random) {
  const layers = [];
  for (let layer = 0; layer < LAYERS; layer++) {
    let row = 0;
    for (let strip = 0; strip < STRIPS; strip++) if (random() < noise) row |= 1 << strip;
    if (random() < EFFICIENCY) row |= 1 << start + shift(bend, layer);
    layers.push(row);
  }
  return layers;
}
