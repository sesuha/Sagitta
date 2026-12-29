"""Draws docs/turn_on.svg: share of particles kept against how much they bend.

Uses the Python model, which the chip design must match exactly.
"""

import random
from pathlib import Path

from model.events import MAX_BEND, make_event
from model.track_model import find_track

EVENTS = 1000       # per point
NOISE = (("2% noise", 0.02, "#1f6feb"), ("10% noise", 0.10, "#d1570c"))
W, H, L, R, T, B = 720, 420, 70, 24, 56, 60


def kept(bend, noise):
    rng = random.Random(f"{bend}/{noise}")
    signs = (1, -1)
    hits = sum(find_track(make_event(rng, noise, bend * signs[i % 2])).keep for i in range(EVENTS))
    return 100 * hits / EVENTS


def x(bend):
    return L + (W - L - R) * bend / MAX_BEND


def y(percent):
    return T + (H - T - B) * (1 - percent / 100)


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="14" fill="#24292f">',
       f'<rect width="{W}" height="{H}" fill="#fff"/>',
       f'<text x="{L}" y="26" font-size="17" font-weight="bold">Particles kept by the trigger ({EVENTS} simulated per point)</text>']
for p in range(0, 101, 20):
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(p):.1f}" y2="{y(p):.1f}" stroke="#d8dee4"/>'
               f'<text x="{L - 10}" y="{y(p) + 5:.1f}" text-anchor="end">{p}%</text>')
for b in range(MAX_BEND + 1):
    out.append(f'<text x="{x(b):.1f}" y="{H - B + 22}" text-anchor="middle">{b}</text>')
out.append(f'<text x="{(L + W - R) / 2}" y="{H - 14}" text-anchor="middle">Bend across the detector, in strips</text>')
for i, (label, noise, colour) in enumerate(NOISE):
    points = [(b, kept(b, noise)) for b in range(MAX_BEND + 1)]
    print(label, " ".join(f"{b}:{p:.1f}%" for b, p in points))
    out.append(f'<polyline fill="none" stroke="{colour}" stroke-width="2.5" points="'
               + " ".join(f"{x(b):.1f},{y(p):.1f}" for b, p in points) + '"/>')
    out += [f'<circle cx="{x(b):.1f}" cy="{y(p):.1f}" r="4" fill="{colour}"/>' for b, p in points]
    ly = T + 24 + 24 * i
    out.append(f'<circle cx="{W - 150}" cy="{ly - 5}" r="5" fill="{colour}"/><text x="{W - 138}" y="{ly}">{label}</text>')
Path("docs/turn_on.svg").write_text("\n".join(out + ["</svg>", ""]), encoding="utf-8")
