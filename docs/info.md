## How it works

The chip looks at one event at a time: the hits in six detector layers with 16
strips each. It counts the hits along 80 nearly straight paths (16 starting
strips times 5 bends) and reports the best one. `keep` is 1 if at least 5 of the 6
layers have a hit on it.

It tests one bend per clock, so the answer always comes 6 clock cycles after the
last byte of the event, whatever the event looks like.

## How to test

All signals are synchronous to `clk`. Hold `rst_n` low for at least one clock edge
to reset.

| Pins | Direction | Signal |
|---|---|---|
| `ui[7:0]` | in | `s_data`, one byte of the event |
| `uio[5]` | in | `s_valid` |
| `uio[4]` | out | `s_ready` |
| `uo[7]` | out | `keep` |
| `uo[6:4]` | out | `count` |
| `uo[3:0]` | out | `start` |
| `uio[2:0]` | out | `bend` |
| `uio[3]` | out | `m_valid` |
| `uio[6]` | in | `m_ready` |

1. Send the event as 12 bytes on `ui`, lowest strips of layer 0 first. Bit `n` of
   byte `i` is strip `(8*i + n) mod 16` of layer `i / 2`, rounded down. A byte is
   taken on each rising clock edge where `s_valid` and `s_ready` are both high.
2. Wait for `m_valid`. Read `keep`, `count`, `start` and `bend` (signed, -2 to 2).
   They hold until a rising edge where `m_ready` is high.

The next event can be sent while the last one is being worked on. If a byte is
lost, reset the chip: nothing else restarts the byte count.

**Example:** a straight track at strip 3 is the byte pair `0x08 0x00` sent six
times. The answer is `keep` = 1, `count` = 6, `start` = 3, `bend` = 0, so `uo` reads
`0xE3`.

## External hardware

None. A microcontroller can send the events and read the answers.
