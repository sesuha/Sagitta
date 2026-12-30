"""Writes the events and reference answers that web/check.js runs through the page's chip."""

import json

from model.events import EFFICIENCY, MAX_BEND, random_events, shift
from model.geometry import LAYERS, PATHS, STRIPS
from model.track_model import find_track, hits_on_path


def track(start, bend, missing=()):
    rows = [0] * LAYERS
    for layer in range(LAYERS):
        strip = start + PATHS[bend][layer]
        if layer not in missing and 0 <= strip < STRIPS:
            rows[layer] = 1 << strip
    return rows


def best_start(event, bend):
    """Best path with this one bend: most hits, then the lowest start."""
    counts = [hits_on_path(event, start, bend) for start in range(STRIPS)]
    return {"bend": bend, "start": counts.index(max(counts)), "count": max(counts)}


events = [[1 << s if i == layer else 0 for i in range(LAYERS)]
          for layer in range(LAYERS) for s in range(STRIPS)]
gaps = [()] + [(i,) for i in range(LAYERS)] + [(i, j) for i in range(LAYERS) for j in range(i)]
events += [track(s, b, g) for b in PATHS for s in range(STRIPS) for g in gaps]
events += [[0] * LAYERS, [0xFFFF] * LAYERS, [0] * LAYERS]
for noise in (0.02, 0.10):
    events += random_events(2500, noise, seed=int(noise * 100))

print(json.dumps({
    "events": [{"layers": e, "answer": find_track(e)._asdict(),
                "tested": [best_start(e, b) for b in sorted(PATHS)]} for e in events],
    "efficiency": EFFICIENCY,
    "shifts": [[b, layer, shift(b, layer)] for b in range(-MAX_BEND, MAX_BEND + 1)
               for layer in range(LAYERS)],
}))
