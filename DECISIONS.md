# Decisions

### Question A: How does the code pick?

- **Function:** `choose_best_combination` in `selector.py`.
- First, it removes all duties that break any rules.
- Then, it tries every possible combination of the remaining duties.
- It prioritizes covering the most flights, using fewer crews, and reducing waiting time.
- Since it checks every valid combination, it can find the best possible result.

### Question B: Your own example

I ran an example through the planner to show how a small change in flight timing can affect the final result.

**The change:**

Move flight L2 5 minutes earlier.
- Before: L2 departs at 35 and arrives at 55.
- After: L2 departs at 30 and arrives at 50.

**What happens?**

- L1 lands at 20.
- L2 now takes off at 30.
- This leaves only a 10-minute gap between the two flights.

**Which rule is broken?**

There must be at least 15 minutes between landing and the next takeoff. Since the gap is only 10 minutes, duties containing the L1 → L2 connection are rejected.

**Planner's result:**
- P1: REJECTED — L1 → L2 has only a 10-minute gap (minimum 15).
- P2: REJECTED — Same connection issue.
- P3: Legal — L2 → L3 has a 20-minute gap.
- P4: Legal — L4 → L5.

**Before and after the change:**

| | Duties picked | Flights left out | Status |
|---|---|---|---|
| Before | P1 + P4 | None | COMPLETE |
| After | P3 + P4 | L1 | PARTIAL |

**Why did the result change?**

Before the change, the planner could select P1 and P4 and cover all flights.

After moving L2 earlier, both P1 and P2 became invalid because they violated the 15-minute connection rule. The planner then selected P3 and P4, which cover L2, L3, L4 and L5, but leave L1 uncovered.

So, even a 5-minute change in flight timing can affect the entire result.

This example demonstrates the 15-minute connection rule, while the original brief's example demonstrates the 90-minute rule.

### Question C: One choice and one alternative

- **My choice:** Check every valid combination.
- **Alternative:** Always pick the longest duty first.
- **Why I chose this:** Picking the longest duty first might seem like a good shortcut, but it can leave some flights uncovered and produce a worse result.
- **Test:** `test_longest_duty_first_loses_coverage` demonstrates exactly this problem. If we used the longest-duty-first approach, this test would fail.
