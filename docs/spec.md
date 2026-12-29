# What the track finder must do

`rtl/track_finder.sv` takes one event at a time and answers: is there a nearly
straight path through at least 5 of the 6 layers?

## The detector

6 layers with 16 strips each. An event is 96 bits: the hit in layer `L`, strip
`S` is bit `L*16 + S` of `s_data`. So `s_data[15:0]` is layer 0, the innermost.

## The paths to test

A path has a **start** (its strip in layer 0, 0 to 15) and a **bend** (-2 to 2).
This table gives how far the path has moved sideways at each layer:

| Bend | Layer 0 | 1 | 2 | 3 | 4 | 5 |
|---:|---:|---:|---:|---:|---:|---:|
| -2 | 0 | 0 | -1 | -1 | -2 | -2 |
| -1 | 0 | 0 | 0 | -1 | -1 | -1 |
| 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| 2 | 0 | 0 | 1 | 1 | 2 | 2 |

That makes 16 x 5 = 80 paths. For each one, count the layers with a hit on it.
Where a path leaves the detector (strip below 0 or above 15), that layer counts
as no hit.

## The answer

The best path is the one with the highest count. **Ties** go to the lower bend
(-2 first), then to the lower start.

| Bits of `m_data` | Field | Meaning |
|---|---|---|
| 10 | `keep` | 1 if `count` is 5 or 6 |
| 9:7 | `count` | hits on the best path, 0 to 6 |
| 6:3 | `start` | its strip in layer 0 |
| 2:0 | `bend` | signed, -2 to 2 |

For an event with no hits at all, `m_data` is 0. The best path is reported even
when the event isn't kept.

## Timing

- `s_*` and `m_*` are valid/ready streams, as in bedrock-ip. A transfer happens
  on a rising clock edge where both `valid` and `ready` are high.
- Once `m_valid` is high, it and `m_data` hold until the transfer.
- `rst_n` is synchronous and active-low. `s_ready` goes high within 20 cycles of
  reset ending.
- **Latency is fixed.** When the output isn't blocked, `m_valid` goes high the
  same number of cycles after every accepted event, and never more than 8.
- Answers come out in the same order as the events.

## Choices left to you

- Test all 80 paths at once, or one bend per clock? What does each cost in area
  and in time?
- Accept a new event while the last one is still being worked on?
- How do you find the largest of 16 counts, and how do ties come out right?
