"""The separately callable validator (section 1d and page 2)."""

import pytest

from crew_planner import plan_day, validate_plan, validate_plans
from crew_planner.timetable import snapshots


@pytest.fixture
def base(worked_example):
    name, timetable = next(snapshots(worked_example))
    return worked_example, name, timetable


def check(base, **plan):
    problem, name, timetable = base
    doc = {"snapshot": "base", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE", **plan}
    return validate_plan(doc, timetable, problem.proposals, expected_snapshot=name)


def test_accepts_the_correct_plan(base):
    assert check(base).ok


def test_accepts_a_legal_but_worse_plan(base):
    """Validation checks feasibility and reporting only, not optimality."""
    assert check(base, selected=["P2"], uncovered=["L3", "L4", "L5"], status="PARTIAL").ok


def test_accepts_an_empty_plan_when_reported_honestly(base):
    assert check(base, selected=[], uncovered=["L1", "L2", "L3", "L4", "L5"], status="PARTIAL").ok


@pytest.mark.parametrize(
    ("override", "expected_error"),
    [
        ({"snapshot": "delay-L3"}, "snapshot is 'delay-L3', expected 'base'"),
        ({"selected": ["P1", "P9"], "uncovered": ["L4", "L5"], "status": "PARTIAL"}, "unknown duty P9"),
        ({"selected": ["P1", "P1", "P4"]}, "duty P1 is selected 2 times"),
        ({"selected": ["P2", "P3", "P4"], "uncovered": [], "status": "COMPLETE"}, "3 duties selected but only 2 crews"),
        ({"selected": ["P1", "P2"], "uncovered": ["L4", "L5"], "status": "PARTIAL"}, "leg L1 is covered by 2 selected duties"),
        ({"uncovered": ["L3"]}, "leg L3 is listed as uncovered but is covered"),
        ({"uncovered": ["L9"]}, "uncovered lists unknown leg L9"),
        ({"selected": ["P1"], "uncovered": ["L4"], "status": "PARTIAL"}, "leg L5 is not covered but missing"),
        ({"selected": ["P1"], "uncovered": ["L4", "L5", "L5"], "status": "PARTIAL"}, "leg L5 is listed as uncovered 2 times"),
        ({"selected": ["P1"], "uncovered": ["L4", "L5"], "status": "COMPLETE"}, "status is 'COMPLETE', expected 'PARTIAL'"),
        ({"status": "PARTIAL"}, "status is 'PARTIAL', expected 'COMPLETE'"),
        ({"status": "DONE"}, "status is 'DONE'"),
        ({"selected": "P1"}, "'selected' must be a list"),
        ({"uncovered": None}, "'uncovered' must be a list"),
    ],
    ids=[
        "wrong-snapshot",
        "unknown-duty",
        "duplicate-duty",
        "too-many-crews",
        "overlap",
        "covered-leg-listed-uncovered",
        "unknown-uncovered-leg",
        "missing-uncovered-leg",
        "duplicate-uncovered-leg",
        "complete-but-partial",
        "partial-but-complete",
        "bad-status",
        "selected-not-a-list",
        "uncovered-not-a-list",
    ],
)
def test_rejects_bad_plans(base, override, expected_error):
    result = check(base, **override)
    assert not result.ok
    assert any(expected_error in e for e in result.errors), result.errors


def test_rejects_illegal_duty_for_current_timetable(worked_example):
    _, (name, delayed) = list(snapshots(worked_example))
    doc = {"snapshot": name, "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"}
    result = validate_plan(doc, delayed, worked_example.proposals, expected_snapshot=name)
    assert not result.ok
    assert any("duty P1 is not legal" in e for e in result.errors)


def test_crew_limit_is_configurable(base):
    problem, name, timetable = base
    doc = {"snapshot": "base", "selected": ["P1"], "uncovered": ["L4", "L5"], "status": "PARTIAL"}
    assert not validate_plan(doc, timetable, problem.proposals, expected_snapshot=name, max_crews=0).ok


def test_validate_plans_checks_count_and_order(worked_example):
    plans = [p.to_dict() for p in plan_day(worked_example)]
    assert all(r.ok for r in validate_plans(worked_example, plans))

    results = validate_plans(worked_example, plans[:1])
    assert any("expected 2 plans" in e for r in results for e in r.errors)

    swapped = validate_plans(worked_example, list(reversed(plans)))
    assert not all(r.ok for r in swapped)
