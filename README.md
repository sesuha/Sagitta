# sagitta

A small chip design that finds particle tracks. It looks at the hits in six
detector layers and decides, 6 clock cycles later, whether an event is worth
keeping.

The *sagitta* (Latin for "arrow") is how far a curved track strays from a
straight line. The higher the particle's energy, the smaller it is.

**[Fire particles at it in your browser](https://sesuha.github.io/sagitta/).** The page
runs the chip's own source code, not an animation of it.

**Status:** designed, verified and laid out with Tiny Tapeout's open tools. It
hasn't been manufactured. [See the layout in 3D](https://gds-viewer.tinytapeout.com/?pdk=sky130A&model=https%3A%2F%2Fsesuha.github.io%2Fsagitta%2Ftinytapeout.oas).

![Particles kept against how much they bend](docs/turn_on.svg)

High-energy particles bend little in a magnetic field, so the trigger keeps nearly
straight tracks and drops the rest. The graph comes from the Python model, which
the design has to match exactly. All events are simulated.

## How it works

An event is kept if at least 5 of the 6 layers have a hit along one nearly
straight path. There are 80 paths to try: 16 starting strips times 5 bends.

The design tests one bend per clock. It slides the layers sideways so that every
path with that bend becomes a straight column, counts the hits in all 16 columns
at once, and remembers the best. Five bends take five clocks whatever the event
looks like, so the answer always takes the same time. It handles one event at a
time.

The [design log](docs/design-log.md) has the block diagram and the reasoning.

## The layout

<img src="docs/layout.png" alt="The finished chip layout, seen from above" width="260" align="right">

An event is 96 bits but a Tiny Tapeout chip has 8 input pins, so a small wrapper
takes each event as 12 bytes. [docs/info.md](docs/info.md) has the pins and an
example.

| | |
|---|---|
| Process | SkyWater 130 nm (sky130) |
| Size | 2 tiles, 161 x 226 µm, 55% full |
| Clock | 50 MHz, met in all nine corners by timing analysis |
| Decision | can be read on the 6th clock edge after the last byte (120 ns) |
| Speed | one event every 12 cycles, set by the input pins |

Tiny Tapeout's workflow builds the layout, runs its design-rule checks and tests
the finished circuit whenever the design changes.

## How it's checked

Every answer is compared with a separate Python model.

| Test | Checks |
|---|---|
| `t1`, `t2` | clean tracks at every start and bend |
| `t3` | one missing layer is kept, two are discarded |
| `t4` | empty and completely full detectors |
| `t5` | the answer always takes the same number of cycles, at most 8 |
| `t6` | 5,000 random events at two noise levels, each run with and without pauses |
| `c1` | the two-way pins point the right way |
| `c2`, `c3` | every strip alone, every clean track, missing layers, empty and full |
| `c4`, `c6` | fixed 6-cycle decision, and no waiting for the sender while answers are read promptly |
| `c5` | a reset in the middle of an event |
| `c7` | answers left unread for a long time |
| `c8` | the random events again, through the pins |

The `t` tests check the track finder on its own. The `c` tests check the whole chip,
once on the source and once on the finished circuit (with 1,000 random events there,
because gates simulate slowly).

The web page has its own check. The compiled chip it uses must match the model on
6,859 events, always in 6 cycles, or the page isn't published.

[docs/spec.md](docs/spec.md) says exactly what the design must do.

## Run it

You need Docker, and a Linux or WSL2 shell.

```bash
docker build -t track-trigger .
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/work" track-trigger make
```

| Target | Does |
|---|---|
| `make` | model checks, lint, then simulation |
| `make sim` | simulation only |
| `make graph` | redraws the graph above |

Add `-e WAVES=1` to the `docker run` line to record waveforms in `build/sim/` and
`build/chip/`.

The web page takes two steps, because it also needs Emscripten:

```bash
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/work" track-trigger make web-cpp
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/work" -w /work emscripten/emsdk:7.0.5 make web
python3 -m http.server -d build/site    # then open http://localhost:8000
```

## Files

| Path | What it is |
|---|---|
| `rtl/track_finder.sv` | the chip design |
| `src/` | the pin wrapper and the layout settings |
| `info.yaml` | pins, size and clock, for Tiny Tapeout |
| `model/` | detector geometry, event generator and reference answer |
| `tb/` | the test bench |
| `test/` | runs the same chip tests on the finished circuit |
| `web/` | the web page, and its check against the model |

`tb/common/stream.py` and the Docker setup come from
[bedrock-ip](https://github.com/sesuha/bedrock-ip). `src/config.json` and the layout
workflow come from Tiny Tapeout's
[sky130 template](https://github.com/TinyTapeout/ttsky-verilog-template).

## Licence

Apache-2.0. See [LICENSE](LICENSE).
