"""Compares the whole chip, pins included, with model/track_model.py.

Runs on the source with Verilator (make sim), and on the finished circuit with
Icarus (test/Makefile), which Tiny Tapeout's gl_test job does.
"""

import os
from pathlib import Path

import cocotb
from cocotb.triggers import FallingEdge, ReadOnly
from cocotb_tools.runner import get_runner

from common.stream import ValidReadySink, ValidReadySource, reset
from model.events import random_events
from model.geometry import LAYERS, PATHS, STRIPS, pack_hits
from test_track_finder import clean_track, compare, start

ROOT = Path(__file__).resolve().parent.parent
BYTES = 12          # per event
LATENCY = 6         # clock cycles from accepting the last byte to m_valid
OUTPUTS = 0x1F      # uio pins the chip drives; the rest are inputs
GATES = os.getenv("GATES") == "yes"
RANDOM_EVENTS = 500 if GATES else 2500      # gates simulate far more slowly


def to_bytes(event):
    return pack_hits(event).to_bytes(BYTES, "little")


async def check_all(dut, events, stall_in=0.0, stall_out=0.0):
    """Send every event and compare every answer, in order."""
    await start(dut)
    source = ValidReadySource(dut.clk, dut.s_valid, dut.s_ready, dut.s_data, stall_in)
    sink = ValidReadySink(dut.clk, dut.m_valid, dut.m_ready, dut.m_data, stall_out)
    source.send([b for e in events for b in to_bytes(e)])
    cocotb.start_soon(source.run())
    cocotb.start_soon(sink.run())
    done = idle = 0
    while done < len(events):
        await FallingEdge(dut.clk)
        idle += 1
        while sink.received:
            assert done < len(events), "more answers than events"
            compare(events[done], sink.received.popleft())
            done, idle = done + 1, 0
        assert idle < 500, f"no answer for 500 cycles after {done} of {len(events)} events"
    for _ in range(50):
        await FallingEdge(dut.clk)
    assert not sink.received, "extra answer after the last event"


async def send(dut, data):
    """Send bytes by hand. Returns just after the last one is accepted."""
    for byte in data:
        dut.s_valid.value = 1
        dut.s_data.value = byte
        for _ in range(50):
            await ReadOnly()
            ready = bool(dut.s_ready.value)
            await FallingEdge(dut.clk)
            if ready:
                break
        else:
            assert False, "s_ready stayed low for 50 cycles"
    dut.s_valid.value = 0
    dut.s_data.value = 0


async def answer(dut):
    """Wait for m_valid. Returns the answer and how many cycles it took."""
    for cycles in range(1, 51):
        await ReadOnly()
        if dut.m_valid.value:
            word = dut.m_data.value.to_unsigned()
            await FallingEdge(dut.clk)
            return word, cycles
        await FallingEdge(dut.clk)
    assert False, "no answer within 50 cycles"


@cocotb.test()
async def c1_pin_directions(dut):
    """A pin driven the wrong way passes every other test but not on a real chip."""
    await start(dut)
    assert dut.uio_oe.value.to_unsigned() == OUTPUTS
    dut.m_ready.value = 1
    event = clean_track(3, 1)
    await send(dut, to_bytes(event))
    compare(event, (await answer(dut))[0])
    assert dut.uio_oe.value.to_unsigned() == OUTPUTS


@cocotb.test()
async def c2_every_strip(dut):
    """Each of the 96 hits alone: catches bytes or bits in the wrong order."""
    events = [[1 << s if i == layer else 0 for i in range(LAYERS)]
              for layer in range(LAYERS) for s in range(STRIPS)]
    await check_all(dut, events)


@cocotb.test()
async def c3_clean_tracks(dut):
    """Every path, then one and two missing layers, then empty and full."""
    gaps = [(i,) for i in range(LAYERS)] + [(i, j) for i in range(LAYERS) for j in range(i)]
    events = [clean_track(s, b) for b in PATHS for s in range(STRIPS)]
    events += [clean_track(7, b, g) for b in PATHS for g in gaps]
    await check_all(dut, events + [[0] * LAYERS, [0xFFFF] * LAYERS, [0] * LAYERS])


@cocotb.test()
async def c4_fixed_latency(dut):
    """The answer always comes the same time after the last byte."""
    await start(dut)
    dut.m_ready.value = 1
    seen = set()
    for event in random_events(100, 0.05, seed=5) + [[0] * LAYERS, [0xFFFF] * LAYERS]:
        await send(dut, to_bytes(event))
        word, cycles = await answer(dut)
        compare(event, word)
        seen.add(cycles)
    dut._log.info(f"latency: {sorted(seen)} cycles after the last byte")
    assert seen == {LATENCY}


@cocotb.test()
async def c5_reset_mid_event(dut):
    """Reset drops a half-sent event, and one that is being worked on."""
    first, second = clean_track(12, -2), clean_track(4, 1, missing=(3,))
    await start(dut)
    dut.m_ready.value = 1
    for sent in (1, 5, 11, 12):
        await send(dut, to_bytes(first)[:sent])
        await reset(dut.clk, dut.rst_n)
        for _ in range(20):
            await ReadOnly()
            assert not dut.m_valid.value, f"answer to an event dropped after {sent} bytes"
            await FallingEdge(dut.clk)
        await send(dut, to_bytes(second))
        compare(second, (await answer(dut))[0])


@cocotb.test()
async def c6_full_speed(dut):
    """With no pauses outside, the chip never makes the sender wait."""
    await start(dut)
    dut.m_ready.value = 1
    dut.s_valid.value = 1
    for event in random_events(50, 0.10, seed=6):
        for byte in to_bytes(event):
            dut.s_data.value = byte
            await ReadOnly()
            assert dut.s_ready.value, "the chip made the sender wait"
            await FallingEdge(dut.clk)


@cocotb.test()
async def c7_slow_reader(dut):
    """Answers left unread for about 20 cycles block the next event, not lose it."""
    await check_all(dut, random_events(200, 0.10, seed=7), stall_out=0.95)


@cocotb.test()
@cocotb.parametrize(noise=[0.02, 0.10], stall=[0.0, 0.5])
async def c8_random_events(dut, noise, stall):
    """Random events at two noise levels, with and without pauses on both sides."""
    await check_all(dut, random_events(RANDOM_EVENTS, noise, seed=int(noise * 100)), stall, stall)


def test_chip():
    chip = Path(os.getenv("CHIP", ROOT / "src" / "tt_um_sesuha_sagitta.sv"))
    build_dir = ROOT / os.getenv("BUILD", "build/chip")
    runner = get_runner("verilator")
    waves = bool(int(os.getenv("WAVES", "0")))
    runner.build(sources=[chip, ROOT / "rtl" / "track_finder.sv", ROOT / "test" / "tb.v"],
                 hdl_toplevel="tb", timescale=("1ns", "1ps"),
                 build_dir=build_dir, always=True, waves=waves)
    runner.test(hdl_toplevel="tb", test_module="test_chip", build_dir=build_dir, waves=waves)
