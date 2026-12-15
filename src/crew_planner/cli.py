"""Command-line entry point.

    crew-planner plan INPUT.json [-o OUT.json] [--crews N] [--explain]
    crew-planner validate INPUT.json PLANS.json [--crews N]

Exit codes: 0 success, 1 a plan failed validation, 2 bad input or usage.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence, TextIO

from .io import InputError, load_plans_document, load_problem, plans_to_document
from .planner import check_all_duties, plan_day
from .timetable import snapshots
from .validator import DEFAULT_CREWS, PlanValidationError, validate_plans


def _explain(problem, out: TextIO) -> None:
    for name, timetable in snapshots(problem):
        print(f"[{name}]", file=out)
        for check in check_all_duties(timetable, problem.proposals):
            if check.legal:
                print(
                    f"  {check.duty_id}: legal  legs={'->'.join(check.leg_ids)}"
                    f"  span={check.span}  waiting={check.waiting}",
                    file=out,
                )
            else:
                print(f"  {check.duty_id}: REJECTED  {'; '.join(check.violations)}", file=out)


def _cmd_plan(args: argparse.Namespace) -> int:
    problem = load_problem(args.input)
    if args.explain:
        _explain(problem, sys.stderr)
    plans = plan_day(problem, max_crews=args.crews)
    text = json.dumps(plans_to_document(plans), indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    problem = load_problem(args.input)
    plans = load_plans_document(args.plans)
    results = validate_plans(problem, plans, max_crews=args.crews)
    for result in results:
        if result.ok:
            print(f"{result.snapshot}: OK")
        else:
            print(f"{result.snapshot}: INVALID")
            for error in result.errors:
                print(f"  - {error}")
    return 0 if all(r.ok for r in results) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="crew-planner", description="Plan crew duties for a day of flights.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("plan", help="choose duties for the base timetable and each update")
    p.add_argument("input", help="input JSON (legs, proposals, updates)")
    p.add_argument("-o", "--output", help="write the plans JSON here instead of stdout")
    p.add_argument("--crews", type=int, default=DEFAULT_CREWS, help="number of crews (default 2)")
    p.add_argument("--explain", action="store_true", help="print each duty's legality to stderr")
    p.set_defaults(func=_cmd_plan)

    v = sub.add_parser("validate", help="check a plans JSON against the input timetable")
    v.add_argument("input", help="input JSON (legs, proposals, updates)")
    v.add_argument("plans", help='plans JSON ({"plans": [...]})')
    v.add_argument("--crews", type=int, default=DEFAULT_CREWS, help="number of crews (default 2)")
    v.set_defaults(func=_cmd_validate)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.crews < 0:
        print("error: --crews must be >= 0", file=sys.stderr)
        return 2
    try:
        return args.func(args)
    except (ValueError, OSError) as exc:  # InputError, bad JSON, missing file
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except PlanValidationError as exc:
        print(f"internal error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
