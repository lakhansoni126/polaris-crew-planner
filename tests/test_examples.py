"""Golden-file tests: every ``examples/*.json`` with an ``"expected"`` block must plan to exactly that.

To add a case (e.g. the changed-time example from DECISIONS.md), drop a JSON
file into ``examples/`` with the usual ``legs`` / ``proposals`` / ``updates``
plus ``"expected": {"plans": [...]}``. ``selected`` and ``uncovered`` are
compared as sets, as the brief allows any order.

Where the brief says "any remaining tie is acceptable", list every acceptable
choice under ``"selected_any_of"`` instead of ``"selected"``.
"""

import json

import pytest

from crew_planner import parse_problem, plan_day

from conftest import EXAMPLES_DIR

CASES = sorted(p for p in EXAMPLES_DIR.glob("*.json") if "expected" in json.loads(p.read_text(encoding="utf-8")))


def test_there_is_at_least_one_golden_example():
    assert CASES, f"no examples with an 'expected' block in {EXAMPLES_DIR}"


@pytest.mark.parametrize("path", CASES, ids=[p.stem for p in CASES])
def test_example_matches_expected(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    actual = [p.to_dict() for p in plan_day(parse_problem(data))]
    expected = data["expected"]["plans"]

    assert [p["snapshot"] for p in actual] == [p["snapshot"] for p in expected]
    for got, want in zip(actual, expected):
        allowed = [set(s) for s in want.get("selected_any_of", [want.get("selected", [])])]
        assert set(got["selected"]) in allowed, (got["snapshot"], got["selected"], allowed)
        assert set(got["uncovered"]) == set(want["uncovered"]), got["snapshot"]
        assert got["status"] == want["status"], got["snapshot"]
