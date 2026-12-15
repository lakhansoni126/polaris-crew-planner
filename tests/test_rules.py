"""Duty legality (section 1a), including the exact boundaries."""

import pytest

from crew_planner import MAX_DUTY_SPAN_MINUTES, MIN_CONNECTION_MINUTES, check_duty

from conftest import build_problem


def timetable(*legs):
    return build_problem(legs=legs).timetable


# --- exact boundaries (required test) -------------------------------------


@pytest.mark.parametrize(
    ("next_depart", "legal"),
    [(35, True), (34, False)],  # L1 arrives at 20: 15 min gap is legal, 14 is not
    ids=["connection-exactly-15-min-legal", "connection-14-min-illegal"],
)
def test_connection_boundary(next_depart, legal):
    tt = timetable(("L1", "A", "B", 0, 20), ("L2", "B", "C", next_depart, next_depart + 10))
    assert check_duty("D", ["L1", "L2"], tt).legal is legal


@pytest.mark.parametrize(
    ("last_arrive", "legal"),
    [(90, True), (91, False)],
    ids=["span-exactly-90-min-legal", "span-91-min-illegal"],
)
def test_duty_span_boundary_with_waits(last_arrive, legal):
    tt = timetable(
        ("L1", "A", "B", 0, 20),
        ("L2", "B", "C", 35, 55),
        ("L3", "C", "D", 70, last_arrive),
    )
    check = check_duty("D", ["L1", "L2", "L3"], tt)
    assert check.legal is legal
    assert check.span == last_arrive


@pytest.mark.parametrize(
    ("arrive", "legal"),
    [(100 + MAX_DUTY_SPAN_MINUTES, True), (101 + MAX_DUTY_SPAN_MINUTES, False)],
    ids=["single-leg-90-min-legal", "single-leg-91-min-illegal"],
)
def test_span_limit_applies_to_single_leg(arrive, legal):
    tt = timetable(("L1", "A", "B", 100, arrive))
    assert check_duty("D", ["L1"], tt).legal is legal


def test_constants_match_brief():
    assert MIN_CONNECTION_MINUTES == 15
    assert MAX_DUTY_SPAN_MINUTES == 90


# --- other rules -----------------------------------------------------------


def test_legs_must_meet_at_same_station():
    tt = timetable(("L1", "A", "B", 0, 20), ("L2", "C", "D", 40, 60))
    check = check_duty("D", ["L1", "L2"], tt)
    assert not check.legal
    assert any("arrives at B" in v for v in check.violations)


def test_leg_order_matters():
    tt = timetable(("L1", "A", "B", 0, 20), ("L2", "B", "C", 35, 55))
    assert check_duty("D", ["L1", "L2"], tt).legal
    assert not check_duty("D", ["L2", "L1"], tt).legal


def test_overlapping_legs_in_one_duty_are_illegal():
    tt = timetable(("L1", "A", "B", 0, 40), ("L2", "B", "C", 30, 50))
    check = check_duty("D", ["L1", "L2"], tt)
    assert not check.legal
    assert any("connection is -10 min" in v for v in check.violations)


def test_waiting_time_is_sum_of_gaps():
    tt = timetable(("L1", "A", "B", 0, 10), ("L2", "B", "C", 30, 40), ("L3", "C", "D", 60, 70))
    check = check_duty("D", ["L1", "L2", "L3"], tt)
    assert check.legal
    assert check.waiting == 20 + 20
    assert check.span == 70


def test_reports_every_violation():
    tt = timetable(("L1", "A", "B", 0, 20), ("L2", "C", "D", 25, 120))
    violations = check_duty("D", ["L1", "L2"], tt).violations
    assert len(violations) == 3  # station mismatch, short connection, span


@pytest.mark.parametrize(
    ("legs", "message"),
    [([], "no legs"), (["L1", "L1"], "repeats"), (["L9"], "unknown"), (["L1"] * 4, "max 3")],
)
def test_malformed_duties_are_rejected_not_raised(legs, message):
    tt = timetable(("L1", "A", "B", 0, 20))
    check = check_duty("D", legs, tt)
    assert not check.legal
    assert any(message in v for v in check.violations)
