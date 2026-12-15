"""Choosing the best combination of duties (assignment section 1b).

Ranking, in priority order:

1. cover the most legs;
2. then use the fewest crews (duties);
3. then the least total waiting time between consecutive legs within duties;
4. any remaining tie is broken by sorted duty IDs, so output is deterministic.

``choose_best_combination`` scores every combination of up to ``max_crews``
legal duties whose legs don't overlap, and keeps the best. Because it
checks every feasible plan, it can't miss the optimum. A greedy
"longest duty first" approach can (see ``tests/test_selector.py``).

Cost: with ``n`` legal duties and ``k`` crews it checks
``sum(C(n, r) for r <= k)`` combinations. With the limits in the brief
(n <= 12, k = 2) that is at most 79. For many more crews or duties this
would become a set-packing ILP or a bitmask DP over the (<= 10) legs; see
README "Scaling".
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Iterable

from .models import DutyId, LegId
from .rules import DutyCheck


@dataclass(frozen=True, slots=True)
class Selection:
    """A chosen set of duties and the numbers it was ranked by."""

    duty_ids: tuple[DutyId, ...]
    covered: frozenset[LegId]
    total_waiting: int

    @property
    def crews(self) -> int:
        return len(self.duty_ids)

    def rank_key(self) -> tuple[int, int, int, tuple[DutyId, ...]]:
        """Smaller is better."""
        return (-len(self.covered), self.crews, self.total_waiting, self.duty_ids)


EMPTY_SELECTION = Selection(duty_ids=(), covered=frozenset(), total_waiting=0)


def _combine(duties: tuple[DutyCheck, ...]) -> Selection | None:
    """Merge duties into one Selection, or return None if any leg is used twice."""
    covered: set[LegId] = set()
    waiting = 0
    for duty in duties:
        if covered.intersection(duty.leg_ids):
            return None
        covered.update(duty.leg_ids)
        waiting += duty.waiting or 0
    return Selection(
        duty_ids=tuple(duty.duty_id for duty in duties),
        covered=frozenset(covered),
        total_waiting=waiting,
    )


def choose_best_combination(checks: Iterable[DutyCheck], max_crews: int) -> Selection:
    """Return the best non-overlapping set of at most ``max_crews`` legal duties."""
    if max_crews < 0:
        raise ValueError("max_crews must be >= 0")
    legal = tuple(sorted((c for c in checks if c.legal), key=lambda c: c.duty_id))

    best = EMPTY_SELECTION
    for size in range(1, min(max_crews, len(legal)) + 1):
        for combo in combinations(legal, size):
            candidate = _combine(combo)
            if candidate is not None and candidate.rank_key() < best.rank_key():
                best = candidate
    return best
