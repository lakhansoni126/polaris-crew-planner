"""Crew duty planner: pick which proposed duties two crews should fly, and replan on delays."""

from .io import InputError, load_problem, parse_problem
from .models import Leg, Plan, Problem, Status, Update
from .planner import plan_day, plan_snapshot
from .rules import MAX_DUTY_SPAN_MINUTES, MIN_CONNECTION_MINUTES, DutyCheck, check_duty
from .selector import Selection, choose_best_combination
from .validator import PlanValidationError, ValidationResult, validate_plan, validate_plans

__all__ = [
    "MAX_DUTY_SPAN_MINUTES",
    "MIN_CONNECTION_MINUTES",
    "DutyCheck",
    "InputError",
    "Leg",
    "Plan",
    "PlanValidationError",
    "Problem",
    "Selection",
    "Status",
    "Update",
    "ValidationResult",
    "check_duty",
    "choose_best_combination",
    "load_problem",
    "parse_problem",
    "plan_day",
    "plan_snapshot",
    "validate_plan",
    "validate_plans",
]
