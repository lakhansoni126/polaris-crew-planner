"""Planning: build the best plan for each timetable snapshot (sections 1b-1d)."""

from __future__ import annotations

from .models import Plan, Problem, Proposals, Status, Timetable
from .rules import DutyCheck, check_duty
from .selector import choose_best_combination
from .timetable import snapshots
from .validator import DEFAULT_CREWS, PlanValidationError, validate_plan


def check_all_duties(timetable: Timetable, proposals: Proposals) -> list[DutyCheck]:
    """Check every proposed duty against ``timetable`` (sorted by duty ID)."""
    return [check_duty(duty_id, legs, timetable) for duty_id, legs in sorted(proposals.items())]


def plan_snapshot(
    name: str,
    timetable: Timetable,
    proposals: Proposals,
    *,
    max_crews: int = DEFAULT_CREWS,
) -> Plan:
    """Choose the best duties for one timetable, then validate the plan before returning it."""
    best = choose_best_combination(check_all_duties(timetable, proposals), max_crews)
    uncovered = tuple(sorted(set(timetable) - best.covered))
    plan = Plan(
        snapshot=name,
        selected=tuple(sorted(best.duty_ids)),
        uncovered=uncovered,
        status=Status.PARTIAL if uncovered else Status.COMPLETE,
    )
    result = validate_plan(plan, timetable, proposals, expected_snapshot=name, max_crews=max_crews)
    if not result.ok:
        raise PlanValidationError(result)
    return plan


def plan_day(problem: Problem, *, max_crews: int = DEFAULT_CREWS) -> list[Plan]:
    """Plan for the base timetable, then again after each update in order."""
    return [
        plan_snapshot(name, timetable, problem.proposals, max_crews=max_crews)
        for name, timetable in snapshots(problem)
    ]
