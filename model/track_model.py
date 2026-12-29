"""The reference answer: written to be obviously right, not fast."""

from typing import NamedTuple

from model.geometry import LAYERS, PATHS, STRIPS, THRESHOLD


class Track(NamedTuple):
    keep: int
    count: int   # layers with a hit on the best path, 0 to 6
    start: int   # strip in layer 0, 0 to 15
    bend: int    # -2 to 2

    def pack(self):
        """The 11-bit m_data word: {keep, count[2:0], start[3:0], bend[2:0]}."""
        return self.keep << 10 | self.count << 7 | self.start << 3 | self.bend & 7

    @classmethod
    def unpack(cls, word):
        bend = word & 7
        return cls(word >> 10 & 1, word >> 7 & 7, word >> 3 & 15, bend - 8 if bend & 4 else bend)


def hits_on_path(layers, start, bend):
    count = 0
    for layer in range(LAYERS):
        strip = start + PATHS[bend][layer]
        if 0 <= strip < STRIPS and layers[layer] >> strip & 1:
            count += 1
    return count


def find_track(layers):
    """Best path in the event. Ties go to the lower bend, then the lower start."""
    best = Track(0, 0, 0, 0)
    for bend in sorted(PATHS):
        for start in range(STRIPS):
            count = hits_on_path(layers, start, bend)
            if count > best.count:
                best = Track(int(count >= THRESHOLD), count, start, bend)
    return best
