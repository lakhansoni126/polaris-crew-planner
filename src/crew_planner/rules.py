"""Duty legality rules (assignment section 1a).

A duty is legal when:

* it has 1-3 distinct, known legs;
* each leg starts at the station where the previous leg ended;
* there are at least ``MIN_CONNECTION_MINUTES`` between an arrival and the
  next departure;
* from the first departure to the last arrival, including waits, the duty
  takes at most ``MAX_DUTY_SPAN_MINUTES`` (this applies to a single leg too).

``check_duty`` never raises for an illegal duty. It returns every violation it
finds, so callers (the planner, the validator, ``--explain``) can say *why* a
duty was rejected.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .models import DutyId, Leg, LegId, Timetable

MIN_CONNECTION_MINUTES = 15
MAX_DUTY_SPAN_MINUTES = 90
MAX_LEGS_PER_DUTY = 3


@dataclass(frozen=True, slots=True)
class DutyCheck:
    """The result of checking one proposed duty against one timetable."""

    duty_id: DutyId
    leg_ids: tuple[LegId, ...]
    violations: tuple[str, ...]
    span: int | None = None
    waiting: int | None = None

    @property
    def legal(self) -> bool:
        return not self.violations


def check_duty(duty_id: DutyId, leg_ids: Sequence[LegId], timetable: Timetable) -> DutyCheck:
    """Check a duty's legs, in order, against ``timetable``."""
    leg_ids = tuple(leg_ids)
    violations: list[str] = []

    if not leg_ids:
        violations.append("duty has no legs")
    if len(leg_ids) > MAX_LEGS_PER_DUTY:
        violations.append(f"duty has {len(leg_ids)} legs (max {MAX_LEGS_PER_DUTY})")
    if len(set(leg_ids)) != len(leg_ids):
        violations.append("duty repeats a leg")
    unknown = [leg_id for leg_id in leg_ids if leg_id not in timetable]
    if unknown:
        violations.append(f"unknown leg(s): {', '.join(unknown)}")
    if violations:
        return DutyCheck(duty_id, leg_ids, tuple(violations))

    legs: list[Leg] = [timetable[leg_id] for leg_id in leg_ids]
    waiting = 0
    for prev, nxt in zip(legs, legs[1:]):
        if prev.destination != nxt.origin:
            violations.append(
                f"{prev.id} arrives at {prev.destination} but {nxt.id} departs from {nxt.origin}"
            )
        gap = nxt.depart - prev.arrive
        if gap < MIN_CONNECTION_MINUTES:
            violations.append(
                f"{prev.id}->{nxt.id} connection is {gap} min (min {MIN_CONNECTION_MINUTES})"
            )
        waiting += gap

    span = legs[-1].arrive - legs[0].depart
    if span > MAX_DUTY_SPAN_MINUTES:
        violations.append(f"duty spans {span} min (max {MAX_DUTY_SPAN_MINUTES})")

    return DutyCheck(duty_id, leg_ids, tuple(violations), span=span, waiting=waiting)
