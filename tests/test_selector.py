"""Choosing the best combination (section 1b)."""

from crew_planner import check_duty, choose_best_combination, plan_snapshot

from conftest import build_problem


def best(problem, crews=2):
    tt = problem.timetable
    checks = [check_duty(d, legs, tt) for d, legs in problem.proposals.items()]
    return choose_best_combination(checks, crews)


def greedy_longest_first(problem, crews=2):
    """The naive approach the brief warns about, kept here only to show it losing."""
    tt = problem.timetable
    checks = sorted(
        (check_duty(d, legs, tt) for d, legs in problem.proposals.items()),
        key=lambda c: (-len(c.leg_ids), c.duty_id),
    )
    chosen, used = [], set()
    for check in checks:
        if check.legal and len(chosen) < crews and not used.intersection(check.leg_ids):
            chosen.append(check.duty_id)
            used.update(check.leg_ids)
    return chosen, used


def test_longest_duty_first_loses_coverage():
    """Required test. LONG (3 legs) blocks both other duties, so greedy covers 3 legs; HEAD+TAIL cover 4."""
    problem = build_problem(
        legs=[
            ("L1", "A", "B", 0, 20),
            ("L2", "B", "C", 35, 55),
            ("L3", "C", "D", 70, 90),
            ("L4", "D", "E", 105, 125),
        ],
        proposals={"LONG": ["L1", "L2", "L3"], "HEAD": ["L1", "L2"], "TAIL": ["L3", "L4"]},
    )
    greedy_ids, greedy_legs = greedy_longest_first(problem)
    assert greedy_ids == ["LONG"] and len(greedy_legs) == 3

    result = best(problem)
    assert sorted(result.duty_ids) == ["HEAD", "TAIL"]
    assert result.covered == {"L1", "L2", "L3", "L4"}


def test_tie_on_coverage_prefers_fewer_crews():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20), ("L2", "B", "C", 35, 55), ("L3", "C", "D", 70, 90)],
        proposals={"ALL": ["L1", "L2", "L3"], "FIRST": ["L1"], "REST": ["L2", "L3"]},
    )
    assert best(problem).duty_ids == ("ALL",)


def test_tie_on_coverage_and_crews_prefers_less_waiting():
    problem = build_problem(
        legs=[
            ("L1", "A", "B", 0, 20),
            ("L2", "B", "C", 35, 55),  # 15 min after L1
            ("L3", "C", "D", 85, 90),  # 30 min after L2
        ],
        proposals={"EARLY": ["L1", "L2"], "LATE": ["L2", "L3"]},
    )
    assert best(problem, crews=1).duty_ids == ("EARLY",)


def test_waiting_tie_break_counts_only_gaps_within_duties():
    # A1+A2 and B1+A2 both cover 4 legs with 2 crews.
    # A1+A2 wait 15+15 = 30; B1+A2 wait 20+15 = 35, so A1+A2 wins.
    problem = build_problem(
        legs=[
            ("L1", "A", "B", 0, 20),
            ("L2", "B", "C", 35, 55),
            ("L3", "X", "Y", 0, 20),
            ("L4", "Y", "Z", 35, 55),
            ("M2", "B", "Q", 40, 50),
        ],
        proposals={"A1": ["L1", "L2"], "A2": ["L3", "L4"], "B1": ["L1", "M2"]},
    )
    result = best(problem)
    assert sorted(result.duty_ids) == ["A1", "A2"]
    assert result.total_waiting == 30


def test_never_reuses_a_leg_and_respects_crew_limit():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20), ("L2", "B", "C", 35, 55), ("L3", "Q", "R", 0, 30)],
        proposals={"X": ["L1"], "Y": ["L1", "L2"], "Z": ["L2"], "W": ["L3"]},
    )
    result = best(problem)
    assert len(result.duty_ids) <= 2
    assert sorted(result.duty_ids) == ["W", "Y"]


def test_illegal_duties_are_never_chosen():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 200)],  # 200 min leg: no legal duty can contain it
        proposals={"P": ["L1"]},
    )
    plan = plan_snapshot("base", problem.timetable, problem.proposals)
    assert plan.selected == ()
    assert plan.uncovered == ("L1",)
    assert plan.status.value == "PARTIAL"


def test_zero_crews_selects_nothing():
    problem = build_problem(legs=[("L1", "A", "B", 0, 20)], proposals={"P": ["L1"]})
    assert best(problem, crews=0).duty_ids == ()


def test_more_crews_is_supported():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20), ("L2", "C", "D", 0, 20), ("L3", "E", "F", 0, 20)],
        proposals={"P1": ["L1"], "P2": ["L2"], "P3": ["L3"]},
    )
    assert len(best(problem, crews=2).covered) == 2
    assert len(best(problem, crews=3).covered) == 3


def test_tie_break_is_deterministic():
    problem = build_problem(
        legs=[("L1", "A", "B", 0, 20)],
        proposals={"Z": ["L1"], "A": ["L1"], "M": ["L1"]},
    )
    assert {best(problem).duty_ids for _ in range(5)} == {("A",)}
