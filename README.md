# Crew duty planner

Chooses which proposed duties two crews should fly. A duty is a sequence of 1–3 flight legs. The planner checks each duty against the timetable, picks the best combination, and replans after each timetable update. Each returned plan is checked by a validator you can also run on its own.

Python 3.10+. No runtime dependencies. `pytest` is only needed for the tests.

## Quick start

```bash
# 1. Create a virtual environment and install (editable, with test tools)
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# 2. Run the planner on a JSON file
crew-planner plan examples/example_input.json

# 3. Run the tests
pytest
```

You can also run it without installing, from the repo root:

```bash
PYTHONPATH=src python -m crew_planner plan examples/example_input.json   # Windows PowerShell: $env:PYTHONPATH="src"
```

### Commands

| Command | What it does |
|---|---|
| `crew-planner plan INPUT.json` | Prints `{"plans": [...]}`: one plan for `base`, then one per update, in order |
| `crew-planner plan INPUT.json -o plans.json` | Writes the plans to a file instead |
| `crew-planner plan INPUT.json --explain` | Also prints each duty's span, waiting time or rejection reason to stderr |
| `crew-planner validate INPUT.json PLANS.json` | Checks a plans file against the input. It prints `OK` or the problems for each snapshot. Exit code 0 means valid, 1 means invalid |
| `--crews N` | Number of crews, for both commands (default 2) |

Exit code 2 means bad input: a missing file, invalid JSON or a missing field.

## Example

`examples/example_input.json` is the example from the brief:

```text
$ crew-planner plan examples/example_input.json --explain
[base]
  P1: legal  legs=L1->L2->L3  span=90  waiting=30
  ...
[delay-L3]
  P1: REJECTED  duty spans 95 min (max 90)
  ...
{"plans": [
  {"snapshot": "base",     "selected": ["P1","P4"], "uncovered": [],     "status": "COMPLETE"},
  {"snapshot": "delay-L3", "selected": ["P2","P4"], "uncovered": ["L3"], "status": "PARTIAL"}
]}
```

## How it works

```
input JSON ─▶ io.parse_problem ─▶ timetable.snapshots ─┐  base, then each update (cumulative)
                                                       ▼
                         rules.check_duty (every proposal) ─▶ selector.choose_best_combination
                                                       │
                                    planner.plan_snapshot ─▶ validator.validate_plan ─▶ Plan
```

1. **Duty rules:** `rules.check_duty`.
   - Consecutive legs must meet at the same station, with at least 15 minutes between arrival and the next departure.
   - From the first departure to the last arrival must be at most 90 minutes, including waits. A single leg counts too.
   - It returns *all* violations rather than raising, so rejections can be explained.
2. **Selection:** `selector.choose_best_combination`.
   - It scores every combination of up to `crews` legal duties whose legs don't overlap.
   - Ranking: most legs covered → fewest crews → least total waiting within duties.
   - Remaining ties go to the sorted duty IDs, so the output is deterministic.
   - Checking every option guarantees the best plan. With the brief's limits (≤ 12 duties, 2 crews) that is at most 79 combinations.
3. **Replanning:** `timetable.snapshots`.
   - It applies updates in order, and each update builds on the earlier ones.
   - Each snapshot is a new read-only timetable; the base timetable is never modified.
   - Every snapshot is planned from scratch, so a duty that became illegal (or legal again) is handled automatically.
4. **Validation:** `validator.validate_plan`. It checks:
   - the snapshot label;
   - the duty IDs (known, no repeats) and the crew limit;
   - overlaps, and whether each duty is legal under *that snapshot's* timetable;
   - that the uncovered list names every omitted leg exactly once and nothing else;
   - that the status is COMPLETE exactly when nothing is uncovered.

   It accepts a `Plan` or a plain dict, so it also works on other tools' output. It checks that a plan is feasible and correctly reported, not that it is the best: a legal but worse plan passes. `planner.plan_snapshot` runs it on every result and raises `PlanValidationError` instead of returning a bad plan.

## Project structure

```
polaris-crew-planner/
├── README.md
├── DECISIONS.md               # written answers
├── pyproject.toml             # package metadata, CLI entry point, pytest config
├── examples/
│   ├── example_input.json     # the brief's input, unchanged
│   └── worked_example.json    # same input + "expected" output (golden test)
├── src/crew_planner/
│   ├── models.py              # Leg, Update, Problem, Plan, Status (immutable)
│   ├── rules.py               # check_duty: the legality rules and limits
│   ├── selector.py            # choose_best_combination: ranking + search
│   ├── timetable.py           # apply_update, snapshots (cumulative updates)
│   ├── planner.py             # plan_snapshot / plan_day: select, then validate
│   ├── validator.py           # validate_plan / validate_plans: standalone checks
│   ├── io.py                  # JSON in/out, clear InputError on bad files
│   ├── cli.py                 # `crew-planner plan|validate`
│   └── __main__.py            # `python -m crew_planner`
└── tests/
    ├── conftest.py            # build_problem helper, worked_example fixture
    ├── test_rules.py          # duty legality incl. exact boundaries
    ├── test_selector.py       # ranking, tie-breaks, greedy counter-example
    ├── test_planner.py        # end-to-end, replanning, randomized checks
    ├── test_validator.py      # every rejection reason, one by one
    ├── test_examples.py       # golden files in examples/
    └── test_cli.py            # command line, exit codes
```

## Tests required by the brief

| Requirement | Test |
|---|---|
| Exact boundary | `test_rules.py::test_connection_boundary` (15 legal / 14 not), `test_duty_span_boundary_with_waits` (90 / 91), `test_span_limit_applies_to_single_leg` |
| Longest duty first loses coverage | `test_selector.py::test_longest_duty_first_loses_coverage`. A greedy pick of the 3-leg duty covers 3 legs; the planner finds two 2-leg duties covering 4 |
| Plan becomes invalid after an update | `test_planner.py::test_plan_becomes_invalid_after_update`. The base plan passes validation, then the same plan fails after `delay-L3` (P1 spans 95 min) and the planner drops P1 |
| Changed-time example from DECISIONS.md | `examples/my_example.json`, run by `test_examples.py::test_example_matches_expected[my_example.json]`. Every `examples/*.json` with an `"expected"` block runs as a golden test |

Other tests:
- **Every tie-break rule** in `test_selector.py`.
- **Cumulative updates** and **empty inputs** in `test_planner.py`.
- **Each validator rejection reason** in `test_validator.py`.
- **A randomized check** in `test_planner.py::test_random_inputs_produce_valid_optimal_plans`, over 200 seeds. Every plan must pass the validator, and an independent brute force over all duty subsets must find no plan that covers more legs.

### Adding an example

Copy `examples/worked_example.json`, change the legs, proposals and updates, and set `"expected"`. `pytest` then picks it up automatically. If several duty sets are equally good, list them all under `"selected_any_of"`.

## Assumptions

- **Times:** minutes from midnight on one day, as the brief states. There's no rollover past midnight.
- **Waiting time:** the sum of the gaps between consecutive legs *within* a duty. A crew's idle time before its first leg doesn't count.
- **Crews:** each crew may start at any station and flies at most one duty. Crews don't need to meet each other.
- **Unused crew:** choosing no duty for a crew is allowed. If no duty is legal, the plan selects nothing and lists every leg as uncovered (PARTIAL). An empty timetable is COMPLETE.
- **Bad input:** the brief guarantees well-formed input, but `io.parse_problem` still rejects missing or mistyped fields and updates to unknown legs with a clear `InputError`.

## Scaling

The exhaustive search is the right tool at this size: it is short, easy to check, and always finds the best plan. It grows as O(n^k) in duties *n* and crews *k*.

For much larger days:
- **Bitmask DP over legs:** with ≤ 10 legs there are only 1024 leg sets, so a DP over (leg set, crews used) is fast.
- **Set-packing ILP:** e.g. OR-Tools CP-SAT, with one boolean per duty. Constraints: each leg is used at most once, and at most *k* duties are chosen. The objective weights coverage ≫ crews ≫ waiting.

The rules, validator and I/O would not change; only `selector.py` would be swapped.
