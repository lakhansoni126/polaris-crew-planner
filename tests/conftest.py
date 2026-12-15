"""Shared helpers for building small problems in tests."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pytest

from crew_planner import Problem, parse_problem

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"

LegRow = tuple[str, str, str, int, int]  # id, origin, destination, depart, arrive
UpdateRow = tuple[str, str, int, int]  # name, leg, depart, arrive


def build_problem(
    legs: Iterable[LegRow] = (),
    proposals: dict[str, list[str]] | None = None,
    updates: Iterable[UpdateRow] = (),
) -> Problem:
    return parse_problem(
        {
            "legs": [
                {"id": i, "origin": o, "destination": d, "depart": dep, "arrive": arr}
                for i, o, d, dep, arr in legs
            ],
            "proposals": proposals or {},
            "updates": [{"name": n, "leg": l, "depart": dep, "arrive": arr} for n, l, dep, arr in updates],
        }
    )


@pytest.fixture
def worked_example() -> Problem:
    """The example from page 2 of the brief."""
    return build_problem(
        legs=[
            ("L1", "A", "B", 0, 20),
            ("L2", "B", "C", 35, 55),
            ("L3", "C", "D", 70, 90),
            ("L4", "X", "Y", 8, 30),
            ("L5", "Y", "Z", 45, 65),
        ],
        proposals={"P1": ["L1", "L2", "L3"], "P2": ["L1", "L2"], "P3": ["L2", "L3"], "P4": ["L4", "L5"]},
        updates=[("delay-L3", "L3", 70, 95)],
    )
