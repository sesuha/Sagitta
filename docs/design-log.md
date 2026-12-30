# Design log

One short entry per working day: what I decided, why, and what went wrong.

## Block diagram

*29 Dec 2026*

```
 s_data (96 hits)
      |
      v
 +----------+    +-----------+    +-----------+    +-----------+    +-----------+
 |   hits   |--->|   slide   |--->|   count   |--->| knockout  |--->|   best    |--> m_data
 | register |    | 6 layers  |    | 16 columns|    |   tree    |    |  so far   |
 +----------+    +-----------+    +-----------+    +-----------+    +-----------+
                       ^            0 to 6 hits     highest count,   replaced only by
                       |            in each         lower start      a higher count
                 +-----------+                      wins a tie             ^
                 |   bend    |---------------------------------------------+
                 | -2 ... 2  |
                 +-----------+--> after bend 2: m_valid
```

## Design notes

*29 Dec 2026*

- **One bend per clock, not all 80 paths at once.** This needs one set of 16
  counters instead of five, at the cost of four more clocks. The answer still
  arrives in 6 cycles, counted the way `t5` does, inside the limit of 8.
- **One event at a time.** `s_ready` stays low until the last answer has been
  taken. That makes a stalled answer impossible to disturb, but a new event can
  only start every 7 cycles. Real triggers can't pause the detector, so accepting
  events back to back is the obvious next improvement.
- **Ties need no extra logic.** Bends are tried from -2 upwards, the tree always
  puts the lower start on the side being challenged, and both comparisons need
  strictly more hits to replace anything.
- **Edges of the detector.** Sliding a layer shifts in zeros, so a path that
  leaves the detector finds no hit there. Wrapping around instead (tried on
  one of the shifts) gets past `t1` to `t4`; only `t5` and `t6` notice.
- **Do the tests notice mistakes?** Seven bugs were planted by hand: both tie
  rules, the keep threshold, a best path that isn't cleared, a wrong shift,
  wraparound, and accepting an event too early. Each made at least five of the
  nine tests fail.

## Layout notes

*30 Dec 2026*

- **Pins.** 96 bits don't fit on 8 inputs, so events arrive as 12 bytes. The answer
  is 11 bits, which fits on the outputs and three of the two-way pins at once.
- **Loading while working.** The wrapper holds 11 bytes and passes the 12th
  straight through. The next event loads while the last is being worked on. This
  costs 88 more flip-flops, but the track finder (7 cycles) then never slows the
  pins (12 cycles).
- **Two tiles, not one.** A quick estimate gave 9,840 µm², just over half of one
  17,955 µm² tile. That was far too low: Tiny Tapeout's synthesis came to 15,370 µm²,
  nearly all of the difference in ordinary logic, not flip-flops. Clock buffers,
  timing repair and well taps then took it to 18,940 µm². As built, the circuit is
  larger than one tile.
- **Timing.** By timing analysis, all nine corners meet 50 MHz. The finished-circuit
  test checks the answers, not the speed. The tightest has 0.91 ns to spare out of 20
  (100 °C, 1.60 V). Hold is tightest in the fast corner, with 0.11 ns to spare.
- **Known warnings.** In the slow corner, up to 110 pins see signals that change more
  slowly than the cell library recommends. The normal and fast corners have none.
- **A gap in the tests.** Six bugs were planted in the wrapper. One got through:
  never making the sender wait, which loses an event when an answer is left unread.
  `c7` was added to catch it.
- **What went wrong.** The first finished-circuit test never started. The test bench
  tied the power pins to constants, and Icarus only accepts wires there.

## Web page notes

*30 Dec 2026*

- **What runs.** Verilator turns the whole chip, wrapper and pins included, into C++,
  and Emscripten compiles that for the browser. The page sends 12 bytes through the
  pins and reads the answer from the pins. The SystemVerilog is unchanged.
- **Watching it work.** `web/probe.vlt` makes four of the track finder's signals
  readable: whether it's busy, the bend being tested, and the best count and start for
  that bend. The bars for each bend come from there. The page replays them slowly
  after the chip has answered.
- **One thread.** Verilator's runtime can pin threads to processor cores, which a
  browser can't do. Three stand-ins in `web/chip.cpp` say it isn't supported.
- **The check.** Node runs the same files the page uses on 6,859 events and compares
  every field, the 6 cycles and the best path at each bend with the Python model. It
  also compares the page's event generator with the model's. Seven bugs planted in
  the design and five in the page's JavaScript were all caught.
- **One workflow.** Each deployment replaces the whole site, so the page and the
  layout file for the 3D view go out together. They always come from the same source,
  but even a wording change waits about 8 minutes for the layout to be rebuilt.

## Entries

### 30 Dec 2026
