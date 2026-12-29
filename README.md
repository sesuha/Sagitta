# sagitta

A small chip design that finds particle tracks. It looks at the hits in six
detector layers and decides, 6 clock cycles later, whether an event is worth
keeping.

The *sagitta* (Latin for "arrow") is how far a curved track strays from a
straight line. The faster the particle, the smaller it is.

**Status:** the chip design is written and passes every test below. It hasn't
been through chip layout yet.

![Particles kept against how much they bend](docs/turn_on.svg)

Fast particles bend little in a magnetic field, so the trigger keeps nearly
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

## How it's checked

Every answer is compared with a separate Python model.

| Test | Checks |
|---|---|
| `t1`, `t2` | clean tracks at every start and bend |
| `t3` | one missing layer is kept, two are discarded |
| `t4` | empty and completely full detectors |
| `t5` | the answer always takes the same number of cycles, at most 8 |
| `t6` | 5,000 random events at two noise levels, each run with and without pauses |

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

Add `-e WAVES=1` to the `docker run` line to record waveforms in `build/sim/`.

## Files

| Path | What it is |
|---|---|
| `rtl/track_finder.sv` | the chip design |
| `model/` | detector geometry, event generator and reference answer |
| `tb/` | the test bench |

`tb/common/stream.py` and the Docker setup come from
[bedrock-ip](https://github.com/sesuha/bedrock-ip).

## Licence

Apache-2.0. See [LICENSE](LICENSE).
