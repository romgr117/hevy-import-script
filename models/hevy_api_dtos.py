from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Any, Dict
import json

__all__ = [
	"WorkoutSetDTO",
	"WorkoutExerciseDTO",
	"WorkoutDTO",
	"PostWorkoutDTO",
]

@dataclass(slots=True)
class WorkoutSetDTO:
	"""Represents an individual set within an exercise.

	All optional numeric/aux fields default to None to serialize as JSON null.
	"""

	type: str  # e.g. "normal", "warmup", etc.
	weight_kg: Optional[float] = None
	reps: Optional[int] = None
	distance_meters: Optional[float] = None
	duration_seconds: Optional[int] = None
	custom_metric: Optional[Any] = None  # Could be a dict or scalar depending on API
	rpe: Optional[float] = None

	def to_dict(self) -> Dict[str, Any]:
		# Maintain specific key order to match example
		return {
			"type": self.type,
			"weight_kg": self.weight_kg,
			"reps": self.reps,
			"distance_meters": self.distance_meters,
			"duration_seconds": self.duration_seconds,
			"custom_metric": self.custom_metric,
			"rpe": self.rpe,
		}

@dataclass(slots=True)
class WorkoutExerciseDTO:
	"""Represents an exercise entry with its performed sets."""

	exercise_template_id: str
	superset_id: Optional[str] = None
	notes: Optional[str] = None
	sets: List[WorkoutSetDTO] = field(default_factory=list)

	def to_dict(self) -> Dict[str, Any]:
		return {
			"exercise_template_id": self.exercise_template_id,
			"superset_id": self.superset_id,
			"notes": self.notes,
			"sets": [s.to_dict() for s in self.sets],
		}

@dataclass(slots=True)
class WorkoutDTO:
	"""Encapsulates the full workout metadata and its exercises."""

	title: str
	description: Optional[str]
	start_time: str  # ISO 8601 UTC timestamp (e.g. 2024-08-14T12:00:00Z)
	routine_id: Optional[str]
	end_time: Optional[str]
	is_private: bool = False
	exercises: List[WorkoutExerciseDTO] = field(default_factory=list)

	def to_dict(self) -> Dict[str, Any]:
		return {
			"title": self.title,
			"description": self.description,
			"start_time": self.start_time,
			"routine_id": self.routine_id,
			"end_time": self.end_time,
			"is_private": self.is_private,
			"exercises": [e.to_dict() for e in self.exercises],
		}

@dataclass(slots=True)
class PostWorkoutDTO:
	"""Root DTO matching API expectation: { "workout": { ... } }"""

	workout: WorkoutDTO

	def to_dict(self) -> Dict[str, Any]:
		return {"workout": self.workout.to_dict()}

	def to_json(self, *, indent: int = 2) -> str:
		return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

	# Convenience for direct print() / repr()
	def __str__(self) -> str:  # pragma: no cover - simple convenience
		return self.to_json(indent=2)

	def __repr__(self) -> str:  # pragma: no cover
		return f"PostWorkoutDTO(workout={self.workout!r})"