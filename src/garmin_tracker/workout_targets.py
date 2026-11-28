from __future__ import annotations

from collections.abc import Iterator
from typing import Any


WEIGHT_UNIT_KILOGRAM = {"unitId": 8, "unitKey": "kilogram", "factor": 1000.0}
WEIGHT_UNIT_POUND = {"unitId": 9, "unitKey": "pound", "factor": 453.59237}
KG_PER_LB = 1 / 2.2046226218


def update_strength_target(
    workout: dict[str, Any],
    exercise_name: str,
    target_weight_kg: float,
    unit: str | None = None,
) -> int:
    matches = 0
    for step in matching_strength_steps(workout, exercise_name):
        effective_unit = unit or ("lb" if _step_unit_key(step) == "pound" else "kg")
        if effective_unit == "lb":
            step["weightValue"] = round(float(target_weight_kg) / KG_PER_LB, 1)
            step["weightUnit"] = dict(WEIGHT_UNIT_POUND)
        else:
            step["weightValue"] = round(float(target_weight_kg), 1)
            step["weightUnit"] = dict(WEIGHT_UNIT_KILOGRAM)
        matches += 1
    return matches


def matching_strength_steps(workout: dict[str, Any], exercise_name: str) -> list[dict[str, Any]]:
    wanted = _normalized(exercise_name)
    result = []
    for step in _steps(workout):
        candidates = {
            _normalized(name)
            for name in [step.get("exerciseName"), step.get("category"), step.get("description"), step.get("stepName")]
            if name
        }
        if wanted in candidates:
            result.append(step)
    return result


def configured_strength_weight_kg(workout: dict[str, Any], exercise_name: str) -> float | None:
    weights = [
        _weight_to_kg(float(step["weightValue"]), step.get("weightUnit"))
        for step in matching_strength_steps(workout, exercise_name)
        if step.get("weightValue") is not None
    ]
    return max(weights) if weights else None


def _step_unit_key(step: dict[str, Any]) -> str:
    weight_unit = step.get("weightUnit")
    return str(weight_unit.get("unitKey", "")).lower() if isinstance(weight_unit, dict) else ""


def _weight_to_kg(value: float, weight_unit: Any) -> float:
    if isinstance(weight_unit, dict) and str(weight_unit.get("unitKey", "")).lower() == "pound":
        return value * KG_PER_LB
    return value


def _steps(value: Any) -> Iterator[dict[str, Any]]:
    if isinstance(value, dict):
        if "stepType" in value:
            yield value
        for child in value.values():
            yield from _steps(child)
    elif isinstance(value, list):
        for child in value:
            yield from _steps(child)


def _normalized(value: Any) -> str:
    return "".join(ch for ch in str(value).lower() if ch.isalnum())
