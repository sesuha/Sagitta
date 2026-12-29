"""The detector and the search rule. Everything else imports these numbers."""

LAYERS = 6          # sensor layers, 0 is the innermost
STRIPS = 16         # strips per layer
THRESHOLD = 5       # layers that must have a hit on the path to keep the event

# How far a path has moved sideways, in strips, at each layer.
PATHS = {
    -2: (0, 0, -1, -1, -2, -2),
    -1: (0, 0, 0, -1, -1, -1),
    0: (0, 0, 0, 0, 0, 0),
    1: (0, 0, 0, 1, 1, 1),
    2: (0, 0, 1, 1, 2, 2),
}


def pack_hits(layers):
    """Six 16-bit numbers -> the 96-bit s_data word. Bit layer*16 + strip."""
    return sum(row << (STRIPS * i) for i, row in enumerate(layers))


def draw(layers):
    """The event as text, layer 0 at the top and strip 0 on the left."""
    return "\n".join(
        f"  layer {i}  " + " ".join("#" if row >> x & 1 else "." for x in range(STRIPS))
        for i, row in enumerate(layers))
