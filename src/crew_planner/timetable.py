"""Timetable snapshots: the base timetable plus each update, cumulatively (section 1c)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Iterator

from .models import BASE_SNAPSHOT, Problem, Timetable, Update


class UnknownLegError(KeyError):
    """An update refers to a leg that is not in the timetable."""


def apply_update(timetable: Timetable, update: Update) -> Timetable:
    """Return a new timetable with ``update`` applied; ``timetable`` is unchanged."""
    if update.leg not in timetable:
        raise UnknownLegError(f"update {update.name!r} refers to unknown leg {update.leg!r}")
    changed = dict(timetable)
    changed[update.leg] = timetable[update.leg].retimed(update.depart, update.arrive)
    return MappingProxyType(changed)


def snapshots(problem: Problem) -> Iterator[tuple[str, Timetable]]:
    """Yield ``("base", timetable)``, then ``(update.name, timetable)`` per update.

    Updates build on each other: each snapshot includes every earlier update.
    """
    current = problem.timetable
    yield BASE_SNAPSHOT, current
    for update in problem.updates:
        current = apply_update(current, update)
        yield update.name, current
