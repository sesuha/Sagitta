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

## Entries

### 30 Dec 2026
