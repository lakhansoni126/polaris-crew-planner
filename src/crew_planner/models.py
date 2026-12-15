"""Domain types: legs, timetable updates, the planning problem and a plan.

All types are immutable so a timetable snapshot can never be changed by
accident while it is being planned or validated.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping

LegId = str
DutyId = str
Timetable = Mapping[LegId, "Leg"]
Proposals = Mapping[DutyId, tuple[LegId, ...]]

BASE_SNAPSHOT = "base"


class Status(str, Enum):
    """Plan status as reported in the output."""

    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"


@dataclass(frozen=True, slots=True)
class Leg:
    """One flight from ``origin`` to ``destination``; times are minutes from midnight."""

    id: LegId
    origin: str
    destination: str
    depart: int
    arrive: int

    def retimed(self, depart: int, arrive: int) -> "Leg":
        return Leg(self.id, self.origin, self.destination, depart, arrive)


@dataclass(frozen=True, slots=True)
class Update:
    """A named timetable change: ``leg`` gets new ``depart``/``arrive`` times."""

    name: str
    leg: LegId
    depart: int
    arrive: int


@dataclass(frozen=True, slots=True)
class Problem:
    """Everything the program reads from the input file."""

    legs: tuple[Leg, ...]
    proposals: Proposals
    updates: tuple[Update, ...]

    @property
    def timetable(self) -> Timetable:
        """The base timetable, keyed by leg ID."""
        return MappingProxyType({leg.id: leg for leg in self.legs})


@dataclass(frozen=True, slots=True)
class Plan:
    """The chosen duties for one timetable snapshot, in output form."""

    snapshot: str
    selected: tuple[DutyId, ...]
    uncovered: tuple[LegId, ...]
    status: Status

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot": self.snapshot,
            "selected": list(self.selected),
            "uncovered": list(self.uncovered),
            "status": self.status.value,
        }
