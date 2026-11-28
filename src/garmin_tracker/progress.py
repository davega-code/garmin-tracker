from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


OVERLOAD_REPS = 8
OVERLOAD_SESSIONS = 1
OVERLOAD_INCREASE_FACTOR = 1.10
WEIGHT_INCREMENT = 5
SYNC_WEIGHT_REPS = 6
KG_PER_LB = 1 / 2.2046226218


@dataclass(frozen=True)
class ProgressRecommendation:
    exercise: str
    current_weight_kg: float
    target_weight_kg: float
    reps: int
    sessions: int
    reason: str = "reps"


def recommendations(
    activities: list[dict[str, Any]],
    unit: str = "kg",
    configured_weights_kg: dict[str, float] | None = None,
) -> list[ProgressRecommendation]:
    history = _exercise_history(activities)
    configured_weights_kg = configured_weights_kg or {}
    ready = [
        rec
        for exercise, points in history.items()
        if (rec := _recommendation(points, unit, configured_weights_kg.get(exercise)))
    ]
    return sorted(ready, key=lambda rec: rec.exercise)


def recommendation_for_points(
    points: list[dict[str, Any]],
    unit: str,
    configured_weight_kg: float | None = None,
) -> ProgressRecommendation | None:
    return _recommendation(points, unit, configured_weight_kg)


def exercise_history(activities: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    return _exercise_history(activities)


def _exercise_history(activities: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    history: dict[str, list[dict[str, Any]]] = {}
    workouts = sorted(
        (a for a in activities if a.get("kind", "strength") == "strength"),
        key=lambda a: a.get("startTimeLocal", ""),
    )
    for workout in workouts:
        best: dict[str, dict[str, Any]] = {}
        for set_item in workout.get("sets", []):
            exercise = set_item.get("exercise")
            weight = float(set_item.get("weight") or 0)
            reps = int(set_item.get("reps") or 0)
            if not exercise or weight <= 0 or reps <= 0:
                continue
            current = best.get(exercise)
            if not current or weight > current["weight"]:
                best[exercise] = {"exercise": exercise, "weight": weight, "reps": reps, "min_reps": reps}
            elif weight == current["weight"]:
                current["reps"] = max(current["reps"], reps)
                current["min_reps"] = min(current["min_reps"], reps)
        for exercise, point in best.items():
            history.setdefault(exercise, []).append(point)
    return history


def _recommendation(
    points: list[dict[str, Any]],
    unit: str,
    configured_weight_kg: float | None = None,
) -> ProgressRecommendation | None:
    if len(points) < OVERLOAD_SESSIONS:
        return None
    current = points[-1]["weight"]
    recent = []
    for point in reversed(points):
        if point["weight"] != current:
            break
        recent.append(point)
    ready = []
    for point in recent:
        if point.get("min_reps", point["reps"]) < OVERLOAD_REPS:
            break
        ready.append(point)
    reps_ready = len(ready) >= OVERLOAD_SESSIONS
    stale_template_ready = (
        configured_weight_kg is not None
        and current > configured_weight_kg + 0.1
        and points[-1]["reps"] >= SYNC_WEIGHT_REPS
    )
    if not reps_ready and not stale_template_ready:
        return None
    target = _display_target_kg(current, unit) if reps_ready else _round_to_increment_kg(current, unit)
    if configured_weight_kg is not None and target <= configured_weight_kg + 0.1:
        return None
    return ProgressRecommendation(
        exercise=str(points[-1]["exercise"]),
        current_weight_kg=current,
        target_weight_kg=target,
        reps=points[-1].get("min_reps", points[-1]["reps"]) if reps_ready else points[-1]["reps"],
        sessions=len(ready) if reps_ready else len(recent),
        reason="reps" if reps_ready else "configured_weight",
    )


def _display_target_kg(current_weight_kg: float, unit: str) -> float:
    display_current = current_weight_kg / KG_PER_LB if unit == "lb" else current_weight_kg
    raw_target = display_current * OVERLOAD_INCREASE_FACTOR
    rounded = math.floor(raw_target / WEIGHT_INCREMENT + 0.5) * WEIGHT_INCREMENT
    if rounded <= display_current:
        rounded = (math.floor(display_current / WEIGHT_INCREMENT) + 1) * WEIGHT_INCREMENT
    return rounded * KG_PER_LB if unit == "lb" else float(rounded)


def _round_to_increment_kg(weight_kg: float, unit: str) -> float:
    display = weight_kg / KG_PER_LB if unit == "lb" else weight_kg
    rounded = math.floor(display / WEIGHT_INCREMENT + 0.5) * WEIGHT_INCREMENT
    return rounded * KG_PER_LB if unit == "lb" else float(rounded)
