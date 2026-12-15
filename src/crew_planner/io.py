"""Reading the input JSON and writing the output JSON.

The brief says the input is well formed, but bad files still happen in real
use, so parsing fails with one clear ``InputError`` rather than a stray
``KeyError`` deep inside the planner.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from .models import Leg, Plan, Problem, Update


class InputError(ValueError):
    """The input document is missing fields or has the wrong types."""


def _require(obj: Mapping[str, Any], key: str, kind: type, where: str) -> Any:
    if key not in obj:
        raise InputError(f"{where}: missing '{key}'")
    value = obj[key]
    if kind is int and isinstance(value, bool) or not isinstance(value, kind):
        raise InputError(f"{where}: '{key}' must be {kind.__name__}")
    return value


def parse_problem(data: Mapping[str, Any]) -> Problem:
    """Build a Problem from the decoded JSON document."""
    if not isinstance(data, Mapping):
        raise InputError("input must be a JSON object")

    legs: list[Leg] = []
    for i, raw in enumerate(data.get("legs") or []):
        where = f"legs[{i}]"
        if not isinstance(raw, Mapping):
            raise InputError(f"{where}: must be an object")
        leg = Leg(
            id=_require(raw, "id", str, where),
            origin=_require(raw, "origin", str, where),
            destination=_require(raw, "destination", str, where),
            depart=_require(raw, "depart", int, where),
            arrive=_require(raw, "arrive", int, where),
        )
        legs.append(leg)
    ids = [leg.id for leg in legs]
    if len(set(ids)) != len(ids):
        raise InputError("legs: leg IDs must be unique")

    raw_proposals = data.get("proposals") or {}
    if not isinstance(raw_proposals, Mapping):
        raise InputError("proposals: must be an object mapping duty ID to a list of leg IDs")
    proposals: dict[str, tuple[str, ...]] = {}
    for duty_id, leg_ids in raw_proposals.items():
        if not isinstance(leg_ids, list) or not all(isinstance(x, str) for x in leg_ids):
            raise InputError(f"proposals[{duty_id!r}]: must be a list of leg IDs")
        proposals[str(duty_id)] = tuple(leg_ids)

    updates: list[Update] = []
    for i, raw in enumerate(data.get("updates") or []):
        where = f"updates[{i}]"
        if not isinstance(raw, Mapping):
            raise InputError(f"{where}: must be an object")
        updates.append(
            Update(
                name=_require(raw, "name", str, where),
                leg=_require(raw, "leg", str, where),
                depart=_require(raw, "depart", int, where),
                arrive=_require(raw, "arrive", int, where),
            )
        )
    known = set(ids)
    for update in updates:
        if update.leg not in known:
            raise InputError(f"update {update.name!r}: unknown leg {update.leg!r}")

    return Problem(legs=tuple(legs), proposals=MappingProxyType(proposals), updates=tuple(updates))


def load_problem(path: str | Path) -> Problem:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path}: not valid JSON ({exc})") from exc
    return parse_problem(data)


def plans_to_document(plans: Iterable[Plan]) -> dict[str, Any]:
    return {"plans": [plan.to_dict() for plan in plans]}


def load_plans_document(path: str | Path) -> list[Mapping[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, Mapping) or not isinstance(data.get("plans"), list):
        raise InputError(f"{path}: expected an object with a 'plans' list")
    return data["plans"]
