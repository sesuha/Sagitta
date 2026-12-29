"""Checks on the model itself: python3 -m pytest model"""

import random

from model.events import make_event, shift
from model.geometry import LAYERS, PATHS, STRIPS, pack_hits
from model.track_model import Track, find_track


def track(start, bend, missing=()):
    rows = [0] * LAYERS
    for layer in range(LAYERS):
        strip = start + PATHS[bend][layer]
        if layer not in missing and 0 <= strip < STRIPS:
            rows[layer] = 1 << strip
    return rows


def test_path_table_is_the_rounded_line():
    for bend, path in PATHS.items():
        assert path == tuple(shift(bend, layer) for layer in range(LAYERS))


def test_every_clean_track_is_found():
    for bend in PATHS:
        for start in range(max(0, -bend), min(STRIPS, STRIPS - bend)):
            assert find_track(track(start, bend)) == Track(1, 6, start, bend)


def test_one_missing_layer_is_kept_and_two_are_not():
    assert find_track(track(7, 0, missing=(2,))).keep == 1
    assert find_track(track(7, 0, missing=(2, 4))).keep == 0


def test_empty_and_full():
    assert find_track([0] * LAYERS) == Track(0, 0, 0, 0)
    # Every path scores 6. Bend -2 wins the tie, and strip 2 is the first
    # start from which it stays inside the detector.
    assert find_track([0xFFFF] * LAYERS) == Track(1, 6, 2, -2)


def test_packing():
    for bend in PATHS:
        t = Track(1, 5, 13, bend)
        assert Track.unpack(t.pack()) == t
    assert pack_hits([1, 0, 0, 0, 0, 0x8000]) == 1 | 1 << 95


def test_generator_stays_inside_the_detector():
    rng = random.Random(0)
    for _ in range(2000):
        assert all(0 <= row < 1 << STRIPS for row in make_event(rng, 0.02, rng.randint(-10, 10)))
