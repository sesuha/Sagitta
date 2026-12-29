"""Random detector events."""

import random

from model.geometry import LAYERS, STRIPS

MAX_BEND = 10       # simulated particles bend up to 10 strips; the chip looks for 0 to 2
EFFICIENCY = 0.97   # chance that a layer sees a particle that crosses it


def shift(bend, layer):
    """Sideways movement at a layer: bend * layer / 5, rounded, halves away from 0."""
    size = (2 * abs(bend) * layer + 5) // 10
    return -size if bend < 0 else size


def make_event(rng, noise, bend=None):
    """One event as six 16-bit rows. bend=None means noise only."""
    layers = [sum((rng.random() < noise) << x for x in range(STRIPS)) for _ in range(LAYERS)]
    if bend is not None:
        # Keep the particle inside the detector at every layer.
        start = rng.randrange(max(0, -bend), min(STRIPS, STRIPS - bend))
        for layer in range(LAYERS):
            if rng.random() < EFFICIENCY:
                layers[layer] |= 1 << (start + shift(bend, layer))
    return layers


def random_events(count, noise, seed):
    """Half noise only, half with one particle of random bend."""
    rng = random.Random(seed)
    return [make_event(rng, noise, rng.randint(-MAX_BEND, MAX_BEND) if i % 2 else None)
            for i in range(count)]
