from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Any, Dict, ClassVar
import json

__all__ = [
	"WorkoutSetDTO",
	"WorkoutExerciseDTO",
	"WorkoutDTO",
	"PostWorkoutDTO",
]

@dataclass(slots=True)
class WorkoutSetDTO:
	"""Represents an individual set within an exercise (API schema: PostWorkoutsRequestSet).

	Schema alignment adjustments:
	* distance_meters: integer (was float internally) -> store as Optional[int]
	* custom_metric: numeric -> Optional[float]
	* rpe: constrained set of values -> validated if provided
	* type: constrained enum -> validated
	"""

	ALLOWED_TYPES: ClassVar[List[str]] = ["warmup", "normal", "failure", "dropset"]
	ALLOWED_RPE: ClassVar[List[float]] = [6, 7, 7.5, 8, 8.5, 9, 9.5, 10]

	type: str  # warmup | normal | failure | dropset
	weight_kg: Optional[float] = None
	reps: Optional[int] = None
	distance_meters: Optional[int] = None
	duration_seconds: Optional[int] = None
	custom_metric: Optional[float] = None
	rpe: Optional[float] = None

	def __post_init__(self) -> None:
		# Normalize/validate type
		self.type = self.type.lower()
		if self.type not in self.ALLOWED_TYPES:
			raise ValueError(f"Invalid set type '{self.type}'. Allowed: {self.ALLOWED_TYPES}")
		# Validate rpe enumeration (allow None)
		if self.rpe is not None:
			if self.rpe not in self.ALLOWED_RPE:
				raise ValueError(f"Invalid RPE '{self.rpe}'. Allowed: {self.ALLOWED_RPE}")
		# Coerce distance_meters if passed as float accidentally
		if isinstance(self.distance_meters, float) and self.distance_meters.is_integer():
			self.distance_meters = int(self.distance_meters)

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
	"""Represents an exercise entry with its performed sets (API: PostWorkoutsRequestExercise)."""

	exercise_template_id: str
	superset_id: Optional[int] = None  # schema: integer nullable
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