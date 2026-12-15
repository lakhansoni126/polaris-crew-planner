"""End-to-end planning and replanning (sections 1c and the page-2 output format)."""

import random

import pytest

from crew_planner import (
    PlanValidationError,
    check_duty,
    plan_day,
    plan_snapshot,
    validate_plan,
    validate_plans,
)
from crew_planner import planner as planner_module
from crew_planner.selector import Selection
from crew_planner.timetable import snapshots

from conftest import build_problem


def as_sets(plans):
    return [
        (p["snapshot"], frozenset(p["selected"]), frozenset(p["uncovered"]), p["status"])
        for p in (plan.to_dict() for plan in plans)
    ]


def test_worked_example_from_brief(worked_example):
    plans = plan_day(worked_example)
    assert as_sets(plans) == [
        ("base", frozenset({"P1", "P4"}), frozenset(), "COMPLETE"),
        ("delay-L3", frozenset({"P2", "P4"}), frozenset({"L3"}), "PARTIAL"),
    ]


def test_plan_becomes_invalid_after_update(worked_example):
    """Required test: the base plan is legal, then the delay makes P1 too long, so it must be replanned."""
    (base_name, base_tt), (delay_name, delay_tt) = list(snapshots(worked_example))
    base_plan = plan_day(worked_example)[0]

    assert validate_plan(base_plan, base_tt, worked_example.proposals, expected_snapshot=base_name).ok

    stale = {**base_plan.to_dict(), "snapshot": delay_name}
    result = validate_plan(stale, delay_tt, worked_example.proposals, expected_snapshot=delay_name)
    assert not result.ok
    assert any("duty P1 is not legal: duty spans 95 min" in e for e in result.errors)

    assert check_duty("P1", ["L1", "L2", "L3"], delay_tt).span == 95
    assert "P1" not in plan_day(worked_example)[1].selected


def test_updates_accumulate():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20), ("L2", "B", "C", 35, 55)],
        proposals={"P": ["L1", "L2"]},
        updates=[("u1", "L1", 0, 25), ("u2", "L2", 40, 60), ("u3", "L1", 10, 30)],
    )
    tts = dict(snapshots(problem))
    assert (tts["u2"]["L1"].arrive, tts["u2"]["L2"].depart) == (25, 40)
    assert (tts["u3"]["L1"].depart, tts["u3"]["L2"].depart) == (10, 40)
    # u1 makes the connection 10 min; u2 restores 15; u3 shrinks it to 10 again.
    assert [p.status.value for p in plan_day(problem)] == ["COMPLETE", "PARTIAL", "COMPLETE", "PARTIAL"]


def test_updates_do_not_mutate_the_base_timetable(worked_example):
    list(snapshots(worked_example))
    assert worked_example.timetable["L3"].arrive == 90


def test_an_update_can_make_a_duty_legal_again():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20), ("L2", "B", "C", 30, 50)],
        proposals={"P": ["L1", "L2"]},
        updates=[("fix", "L2", 35, 55)],
    )
    assert [p.selected for p in plan_day(problem)] == [(), ("P",)]


def test_one_plan_per_snapshot_in_input_order():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20)],
        proposals={"P": ["L1"]},
        updates=[("zeta", "L1", 0, 30), ("alpha", "L1", 0, 40)],
    )
    assert [p.snapshot for p in plan_day(problem)] == ["base", "zeta", "alpha"]


@pytest.mark.parametrize(
    ("legs", "proposals", "expected_status", "expected_uncovered"),
    [
        ([], {}, "COMPLETE", ()),  # empty timetable counts as complete
        ([], {"P": []}, "COMPLETE", ()),
        ([("L1", "A", "B", 0, 20)], {}, "PARTIAL", ("L1",)),  # no proposals
    ],
    ids=["empty-timetable", "empty-timetable-empty-duty", "no-proposals"],
)
def test_empty_inputs(legs, proposals, expected_status, expected_uncovered):
    (plan,) = plan_day(build_problem(legs=legs, proposals=proposals))
    assert plan.status.value == expected_status
    assert plan.uncovered == expected_uncovered
    assert plan.selected == ()


def test_planner_validates_its_own_output(monkeypatch, worked_example):
    """If the selector ever returned something illegal, the planner must refuse to return it."""
    bad = Selection(duty_ids=("P1", "P2"), covered=frozenset({"L1", "L2", "L3"}), total_waiting=0)
    monkeypatch.setattr(planner_module, "choose_best_combination", lambda checks, crews: bad)
    with pytest.raises(PlanValidationError, match="covered by 2 selected duties"):
        plan_snapshot("base", worked_example.timetable, worked_example.proposals)


def _random_problem(rng: random.Random):
    stations = "ABCD"
    legs = []
    for i in range(rng.randint(0, 10)):
        dep = rng.randrange(0, 200, 5)
        legs.append((f"L{i}", rng.choice(stations), rng.choice(stations), dep, dep + rng.randrange(5, 60, 5)))
    ids = [leg[0] for leg in legs]
    proposals = {}
    for d in range(rng.randint(0, 12) if ids else 0):
        proposals[f"P{d}"] = rng.sample(ids, rng.randint(1, min(3, len(ids))))
    updates = []
    for u in range(rng.randint(0, 5) if ids else 0):
        dep = rng.randrange(0, 200, 5)
        updates.append((f"u{u}", rng.choice(ids), dep, dep + rng.randrange(5, 60, 5)))
    return build_problem(legs, proposals, updates)


def _brute_force_best_coverage(problem, timetable, crews=2):
    """Independent check: try every subset of proposals, not only legal pairs."""
    from itertools import combinations

    duties = list(problem.proposals.items())
    best = 0
    for size in range(0, crews + 1):
        for combo in combinations(duties, size):
            legs = [leg for _, ls in combo for leg in ls]
            if len(legs) != len(set(legs)):
                continue
            if all(check_duty(d, ls, timetable).legal for d, ls in combo):
                best = max(best, len(legs))
    return best


@pytest.mark.parametrize("seed", range(200))
def test_random_inputs_produce_valid_optimal_plans(seed):
    """Every plan passes the validator, and no subset of duties covers more legs."""
    problem = _random_problem(random.Random(seed))
    plans = plan_day(problem)
    assert all(r.ok for r in validate_plans(problem, plans))
    for plan, (_, timetable) in zip(plans, snapshots(problem)):
        covered = len(timetable) - len(plan.uncovered)
        assert covered == _brute_force_best_coverage(problem, timetable)
