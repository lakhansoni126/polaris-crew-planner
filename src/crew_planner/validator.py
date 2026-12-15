"""A validator you can call on its own (assignment section 1d).

``validate_plan`` checks one plan against the timetable it claims to be for:

* snapshot label;
* duty IDs (known, not repeated);
* crew limit;
* overlaps (no leg in two chosen duties);
* duty legality under *this* timetable;
* the uncovered list (every omitted leg exactly once, nothing else);
* status (COMPLETE iff nothing is uncovered).

It checks that the plan is feasible and correctly reported, **not** that it is
the best plan. A legal but worse plan passes.

It takes the plan as a ``Plan`` or as a raw dict (e.g. straight from JSON), so
it can check plans produced by other tools as well.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .models import BASE_SNAPSHOT, Plan, Problem, Proposals, Status, Timetable
from .rules import check_duty
from .timetable import snapshots

DEFAULT_CREWS = 2


@dataclass(frozen=True, slots=True)
class ValidationResult:
    snapshot: str
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors

    def __bool__(self) -> bool:
        return self.ok


class PlanValidationError(Exception):
    """Raised by the planner if its own output fails validation (it never should)."""

    def __init__(self, result: ValidationResult):
        self.result = result
        super().__init__(f"plan for {result.snapshot!r} failed validation: {'; '.join(result.errors)}")


def _as_dict(plan: Plan | Mapping[str, Any]) -> Mapping[str, Any]:
    return plan.to_dict() if isinstance(plan, Plan) else plan


def _string_list(value: Any) -> list[str] | None:
    if isinstance(value, (list, tuple)) and all(isinstance(v, str) for v in value):
        return list(value)
    return None


def validate_plan(
    plan: Plan | Mapping[str, Any],
    timetable: Timetable,
    proposals: Proposals,
    *,
    expected_snapshot: str,
    max_crews: int = DEFAULT_CREWS,
) -> ValidationResult:
    """Accept or reject ``plan`` for the given timetable snapshot."""
    data = _as_dict(plan)
    errors: list[str] = []

    snapshot = data.get("snapshot")
    if snapshot != expected_snapshot:
        errors.append(f"snapshot is {snapshot!r}, expected {expected_snapshot!r}")

    selected = _string_list(data.get("selected"))
    uncovered = _string_list(data.get("uncovered"))
    status = data.get("status")
    if selected is None:
        errors.append("'selected' must be a list of duty IDs")
        selected = []
    if uncovered is None:
        errors.append("'uncovered' must be a list of leg IDs")
        uncovered = []

    # Duty IDs and crew limit
    for duty_id, count in Counter(selected).items():
        if count > 1:
            errors.append(f"duty {duty_id} is selected {count} times")
    unknown_duties = [d for d in dict.fromkeys(selected) if d not in proposals]
    for duty_id in unknown_duties:
        errors.append(f"unknown duty {duty_id}")
    if len(selected) > max_crews:
        errors.append(f"{len(selected)} duties selected but only {max_crews} crews")

    # Overlaps and legality
    known = [d for d in selected if d in proposals]
    leg_use = Counter(leg for d in dict.fromkeys(known) for leg in proposals[d])
    for leg_id, count in sorted(leg_use.items()):
        if count > 1:
            errors.append(f"leg {leg_id} is covered by {count} selected duties")
    for duty_id in dict.fromkeys(known):
        check = check_duty(duty_id, proposals[duty_id], timetable)
        for violation in check.violations:
            errors.append(f"duty {duty_id} is not legal: {violation}")

    # Uncovered list
    covered = set(leg_use)
    expected_uncovered = set(timetable) - covered
    for leg_id, count in Counter(uncovered).items():
        if count > 1:
            errors.append(f"leg {leg_id} is listed as uncovered {count} times")
    for leg_id in sorted(set(uncovered) - set(timetable)):
        errors.append(f"uncovered lists unknown leg {leg_id}")
    for leg_id in sorted(set(uncovered) & covered):
        errors.append(f"leg {leg_id} is listed as uncovered but is covered")
    for leg_id in sorted(expected_uncovered - set(uncovered)):
        errors.append(f"leg {leg_id} is not covered but missing from 'uncovered'")

    # Status
    expected_status = Status.COMPLETE if not expected_uncovered else Status.PARTIAL
    status_value = status.value if isinstance(status, Status) else status
    if status_value != expected_status.value:
        errors.append(f"status is {status_value!r}, expected {expected_status.value!r}")

    return ValidationResult(snapshot=str(expected_snapshot), errors=tuple(errors))


def validate_plans(
    problem: Problem,
    plans: Sequence[Plan | Mapping[str, Any]],
    *,
    max_crews: int = DEFAULT_CREWS,
) -> list[ValidationResult]:
    """Validate a whole output (one plan for base, then one per update, in order)."""
    labels = [name for name, _ in snapshots(problem)]
    results: list[ValidationResult] = []
    if len(plans) != len(labels):
        results.append(
            ValidationResult(
                snapshot="*",
                errors=(f"expected {len(labels)} plans ({', '.join(labels)}), got {len(plans)}",),
            )
        )
    for (name, timetable), plan in zip(snapshots(problem), plans):
        results.append(
            validate_plan(plan, timetable, problem.proposals, expected_snapshot=name, max_crews=max_crews)
        )
    return results


__all__ = [
    "BASE_SNAPSHOT",
    "DEFAULT_CREWS",
    "PlanValidationError",
    "ValidationResult",
    "validate_plan",
    "validate_plans",
]
