from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, Mapping, Optional

__all__ = ["WorkoutCsvRecord"]

def _blank_to_none(value: Optional[str]) -> Optional[str]:
	if value is None:
		return None
	v = value.strip()
	return v if v else None

def _parse_int(value: Optional[str]) -> Optional[int]:
	v = _blank_to_none(value)
	if v is None:
		return None
	try:
		return int(float(v))  # handles values like "3.0" just in case
	except (ValueError, TypeError):
		return None

def _parse_float(value: Optional[str]) -> Optional[float]:
	v = _blank_to_none(value)
	if v is None:
		return None
	try:
		return float(v)
	except (ValueError, TypeError):
		return None

def _parse_datetime(value: Optional[str], time_format: str) -> Optional[datetime]:
	v = _blank_to_none(value)
	if v is None:
		return None
	try:
		return datetime.strptime(v, time_format)
	except (ValueError, TypeError):  # bad format
		return None

@dataclass(slots=True)
class WorkoutCsvRecord:
	"""Represents a single CSV record describing a workout set/exercise.

	Field summary (all optional except `exercise_title` which is required for
	semantic usefulness):
	* title:            Workout session title.
	* start_time:       Session start (datetime).
	* end_time:         Session end (datetime).
	* description:      Session description / notes.
	* exercise_title:   Name of the exercise (e.g., "Bench Press").
	* superset_id:      Integer linking exercises that belong to same superset.
	* exercise_notes:   Notes specific to the exercise instance.
	* set_index:        Index (0/1-based depending on your source) of the set.
	* set_type:         Type/category of set (warmup, work, drop, etc.).
	* weight_kg:        Weight used in kilograms.
	* reps:             Repetition count.
	* distance_km:      Distance covered (for cardio-related exercises).
	* duration_seconds: Duration for time-based sets.
	* rpe:              Rate of Perceived Exertion (e.g., 1-10 scale).
	"""

	title: Optional[str] = None
	start_time: Optional[datetime] = None
	end_time: Optional[datetime] = None
	description: Optional[str] = None
	exercise_title: str = ""
	superset_id: Optional[int] = None
	exercise_notes: Optional[str] = None
	set_index: Optional[int] = None
	set_type: Optional[str] = None
	weight_kg: Optional[float] = None
	reps: Optional[int] = None
	distance_km: Optional[float] = None
	duration_seconds: Optional[int] = None
	rpe: Optional[float] = None

	# --------------------- Factory / Parsing --------------------- #
	@classmethod
	def from_row(
		cls,
		row: Mapping[str, Any],
		*,
		time_format: str = "%Y-%m-%d %H:%M:%S",
	) -> "WorkoutCsvRecord":
		"""Create a record from a CSV row mapping.

		Parameters
		----------
		row: Mapping[str, Any]
			A dictionary-like object where keys are the expected CSV headers.
		time_format: str
			The datetime format to parse `start_time` / `end_time`.
		"""

		def g(key: str) -> Optional[str]:
			v = row.get(key)  # type: ignore[arg-type]
			if v is None:
				return None
			return str(v)

		return cls(
			title=_blank_to_none(g("title")),
			start_time=_parse_datetime(g("start_time"), time_format),
			end_time=_parse_datetime(g("end_time"), time_format),
			description=_blank_to_none(g("description")),
			exercise_title=_blank_to_none(g("exercise_title")) or "",
			superset_id=_parse_int(g("superset_id")),
			exercise_notes=_blank_to_none(g("exercise_notes")),
			set_index=_parse_int(g("set_index")),
			set_type=_blank_to_none(g("set_type")),
			weight_kg=_parse_float(g("weight_kg")),
			reps=_parse_int(g("reps")),
			distance_km=_parse_float(g("distance_km")),
			duration_seconds=_parse_int(g("duration_seconds")),
			rpe=_parse_float(g("rpe")),
		)

	# --------------------- Serialization --------------------- #
	def to_row(self, *, time_format: str = "%Y-%m-%d %H:%M:%S") -> Dict[str, str]:
		"""Convert the record back to a dict of strings (for CSV writing)."""
		def dt(v: Optional[datetime]) -> str:
			return v.strftime(time_format) if v else ""

		def s(v: Optional[Any]) -> str:
			return "" if v is None else str(v)

		return {
			"title": s(self.title),
			"start_time": dt(self.start_time),
			"end_time": dt(self.end_time),
			"description": s(self.description),
			"exercise_title": s(self.exercise_title),
			"superset_id": s(self.superset_id),
			"exercise_notes": s(self.exercise_notes),
			"set_index": s(self.set_index),
			"set_type": s(self.set_type),
			"weight_kg": s(self.weight_kg),
			"reps": s(self.reps),
			"distance_km": s(self.distance_km),
			"duration_seconds": s(self.duration_seconds),
			"rpe": s(self.rpe),
		}

	# --------------------- Utility --------------------- #
	def as_dict(self) -> Dict[str, Any]:
		"""Return a dictionary (non-stringified) representation using dataclasses.asdict."""
		return asdict(self)

	def is_empty(self) -> bool:
		"""Heuristic: returns True if the record lacks meaningful exercise data."""
		return not any(
			[
				self.exercise_title,
				self.weight_kg,
				self.reps,
				self.distance_km,
				self.duration_seconds,
			]
		)

	def __str__(self) -> str:  # pragma: no cover - convenience repr
		base = self.exercise_title or "<no exercise>"
		details: list[str] = []
		if self.reps is not None:
			details.append(f"{self.reps} reps")
		if self.weight_kg is not None:
			details.append(f"@ {self.weight_kg} kg")
		if self.rpe is not None:
			details.append(f"RPE {self.rpe}")
		return base + (" (" + ", ".join(details) + ")" if details else "")