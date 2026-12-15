"""The command-line runner."""

import json

from crew_planner.cli import main

from conftest import EXAMPLES_DIR

EXAMPLE = str(EXAMPLES_DIR / "example_input.json")


def test_plan_prints_json(capsys):
    assert main(["plan", EXAMPLE]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert [p["snapshot"] for p in doc["plans"]] == ["base", "delay-L3"]
    assert sorted(doc["plans"][0]["selected"]) == ["P1", "P4"]


def test_plan_writes_file_and_validate_accepts_it(tmp_path, capsys):
    out = tmp_path / "plans.json"
    assert main(["plan", EXAMPLE, "-o", str(out)]) == 0
    assert main(["validate", EXAMPLE, str(out)]) == 0
    assert "base: OK" in capsys.readouterr().out


def test_validate_rejects_a_stale_plan(tmp_path, capsys):
    bad = {
        "plans": [
            {"snapshot": "base", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"},
            {"snapshot": "delay-L3", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"},
        ]
    }
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    assert main(["validate", EXAMPLE, str(path)]) == 1
    out = capsys.readouterr().out
    assert "delay-L3: INVALID" in out and "duty spans 95 min" in out


def test_explain_reports_rejections_on_stderr(capsys):
    assert main(["plan", EXAMPLE, "--explain"]) == 0
    err = capsys.readouterr().err
    assert "P1: legal" in err and "P1: REJECTED" in err


def test_bad_input_exits_2(tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_text('{"legs": [{"id": "L1"}]}', encoding="utf-8")
    assert main(["plan", str(path)]) == 2
    assert "missing 'origin'" in capsys.readouterr().err


def test_missing_file_exits_2(capsys):
    assert main(["plan", "does-not-exist.json"]) == 2
