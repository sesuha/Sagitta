"""Compares rtl/track_finder.sv with model/track_model.py."""

import os
from pathlib import Path

import cocotb
from cocotb.triggers import FallingEdge, ReadOnly
from cocotb_tools.runner import get_runner

from common.stream import ValidReadySink, ValidReadySource, reset, start_clock
from model.events import random_events
from model.geometry import LAYERS, PATHS, STRIPS, draw, pack_hits
from model.track_model import Track, find_track

ROOT = Path(__file__).resolve().parent.parent
MAX_LATENCY = 8     # clock cycles from accepting an event to m_valid


async def start(dut):
    """Reset, then check that the design is ready for its first event."""
    start_clock(dut.clk)
    dut.s_valid.value = 0
    dut.s_data.value = 0
    dut.m_ready.value = 0
    await reset(dut.clk, dut.rst_n)
    for _ in range(20):
        await ReadOnly()
        if dut.s_ready.value:
            assert not dut.m_valid.value, "m_valid is high before any event was sent"
            await FallingEdge(dut.clk)
            return
        await FallingEdge(dut.clk)
    assert False, "s_ready stayed low for 20 cycles after reset (is the design written yet?)"


def compare(event, word):
    got, want = Track.unpack(word), find_track(event)
    assert got == want and word == want.pack(), (
        f"wrong answer\n{draw(event)}\n  expected {want}\n  got      {got}")


async def check_all(dut, events, stall_in=0.0, stall_out=0.0):
    """Send every event and compare every answer, in order."""
    await start(dut)
    source = ValidReadySource(dut.clk, dut.s_valid, dut.s_ready, dut.s_data, stall_in)
    sink = ValidReadySink(dut.clk, dut.m_valid, dut.m_ready, dut.m_data, stall_out)
    source.send([pack_hits(e) for e in events])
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


def clean_track(first, bend, missing=()):
    rows = [0] * LAYERS
    for layer in range(LAYERS):
        strip = first + PATHS[bend][layer]
        if layer not in missing and 0 <= strip < STRIPS:
            rows[layer] = 1 << strip
    return rows


@cocotb.test()
async def t1_one_straight_track(dut):
    """Start here: one perfect straight track."""
    await check_all(dut, [clean_track(3, 0)])


@cocotb.test()
async def t2_every_clean_track(dut):
    """Every start and bend, including paths that leave the detector."""
    await check_all(dut, [clean_track(s, b) for b in PATHS for s in range(STRIPS)])


@cocotb.test()
async def t3_missing_layers(dut):
    """One missing layer is kept, two are discarded."""
    gaps = [(i,) for i in range(LAYERS)] + [(i, j) for i in range(LAYERS) for j in range(i)]
    await check_all(dut, [clean_track(7, b, g) for b in PATHS for g in gaps])


@cocotb.test()
async def t4_empty_and_full(dut):
    await check_all(dut, [[0] * LAYERS, [0xFFFF] * LAYERS, [0] * LAYERS])


@cocotb.test()
async def t5_fixed_latency(dut):
    """The answer takes the same time whatever the event looks like."""
    await start(dut)
    dut.m_ready.value = 1
    seen = set()
    for event in random_events(300, 0.05, seed=5) + [[0] * LAYERS, [0xFFFF] * LAYERS]:
        dut.s_valid.value = 1
        dut.s_data.value = pack_hits(event)
        for _ in range(50):
            await ReadOnly()
            ready = bool(dut.s_ready.value)
            await FallingEdge(dut.clk)
            if ready:
                break
        else:
            assert False, "s_ready stayed low for 50 cycles"
        # The event was accepted on the rising edge just before this point.
        dut.s_valid.value = 0
        dut.s_data.value = 0
        cycles = 1
        while True:
            await ReadOnly()
            if dut.m_valid.value:
                break
            await FallingEdge(dut.clk)
            cycles += 1
            assert cycles <= 50, "no answer within 50 cycles"
        compare(event, dut.m_data.value.to_unsigned())
        seen.add(cycles)
        await FallingEdge(dut.clk)
    dut._log.info(f"latency: {sorted(seen)} cycles")
    assert len(seen) == 1, f"latency changes from event to event: {sorted(seen)}"
    assert max(seen) <= MAX_LATENCY, f"latency is {max(seen)}, the limit is {MAX_LATENCY}"


@cocotb.test()
@cocotb.parametrize(noise=[0.02, 0.10], stall=[0.0, 0.5])
async def t6_random_events(dut, noise, stall):
    """Random events at two noise levels, with and without pauses on both sides."""
    await check_all(dut, random_events(2500, noise, seed=int(noise * 100)), stall, stall)


def test_track_finder():
    rtl = Path(os.getenv("RTL", ROOT / "rtl" / "track_finder.sv"))
    build_dir = ROOT / os.getenv("BUILD", "build/sim")
    runner = get_runner("verilator")
    waves = bool(int(os.getenv("WAVES", "0")))
    runner.build(sources=[rtl], hdl_toplevel="track_finder", timescale=("1ns", "1ps"),
                 build_dir=build_dir, always=True, waves=waves)
    runner.test(hdl_toplevel="track_finder", test_module="test_track_finder",
                build_dir=build_dir, waves=waves)
