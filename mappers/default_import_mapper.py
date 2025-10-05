from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Sequence, Tuple, Optional

from models.default_import_dtos import WorkoutCsvRecord
from models.hevy_api_dtos import (
	WorkoutSetDTO,
	WorkoutExerciseDTO,
	WorkoutDTO,
	PostWorkoutDTO,
)

__all__ = ["DefaultImportMapper"]

def _slugify(name: str) -> str:
	"""Very small helper to create a stand-in exercise template id.

	In a real system you'd likely look this up via an API or mapping file.
	"""
	return (
		name.strip().lower().replace(" ", "_").replace("/", "_") or "unknown_exercise"
	)

class DefaultImportMapper:
	"""Maps raw `WorkoutCsvRecord` rows into API DTOs.

	Mapping rules / assumptions:
	* Workout title/description: first non-empty occurrence in the records.
	* Start/end time: earliest `start_time` and latest `end_time` across records.
	  Missing times fall back to the current UTC time.
	* Exercises grouped by (exercise_title, superset_id) pair.
	* `exercise_template_id` is a slugified version of the exercise title
	  (placeholder until a proper resolver is provided).
	* `distance_km` converted to meters for the API (distance_meters).
	* Set order: by `set_index` if present, else original encounter order.
	* Missing set_type defaults to "normal".
	"""

	@staticmethod
	def to_post_workout(records: Sequence[WorkoutCsvRecord]) -> PostWorkoutDTO:
		if not records:
			# Provide a minimal empty workout
			now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
			workout = WorkoutDTO(
				title="Imported Workout",
				description=None,
				start_time=now_iso,
				routine_id=None,
				end_time=now_iso,
				is_private=False,
				exercises=[],
			)
			return PostWorkoutDTO(workout=workout)

		# Workout meta
		title = next((r.title for r in records if r.title), "Imported Workout")
		description = next((r.description for r in records if r.description), None)

		start_candidates = [r.start_time for r in records if r.start_time]
		end_candidates = [r.end_time for r in records if r.end_time]
		start_dt = min(start_candidates) if start_candidates else datetime.now(timezone.utc)
		end_dt = max(end_candidates) if end_candidates else start_dt

		def iso(dt: datetime) -> str:
			# Ensure UTC 'Z' suffix; if naive, assume UTC.
			if dt.tzinfo is None:
				dt = dt.replace(tzinfo=timezone.utc)
			return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

		# Group exercises
		grouped: Dict[Tuple[str, Optional[int]], List[WorkoutCsvRecord]] = defaultdict(list)
		for r in records:
			if r.is_empty():
				continue
			key: Tuple[str, Optional[int]] = (r.exercise_title, r.superset_id)
			grouped[key].append(r)

		exercises: List[WorkoutExerciseDTO] = []
		for (exercise_title, superset_id), recs in grouped.items():
			# Determine notes (first non-empty)
			notes = next((r.exercise_notes for r in recs if r.exercise_notes), None)
			# Sort sets by set_index when available; stable for None values.
			sorted_recs = sorted(
				recs,
				key=lambda r: (r.set_index is None, r.set_index if r.set_index is not None else 10**9),
			)
			sets: List[WorkoutSetDTO] = []
			for r in sorted_recs:
				sets.append(
					WorkoutSetDTO(
						type=r.set_type or "normal",
						weight_kg=r.weight_kg,
						reps=r.reps,
						distance_meters=(r.distance_km * 1000 if r.distance_km is not None else None),
						duration_seconds=r.duration_seconds,
						rpe=r.rpe,
					)
				)
			exercises.append(
				WorkoutExerciseDTO(
					exercise_template_id=_slugify(exercise_title),
					superset_id=str(superset_id) if superset_id is not None else None,
					notes=notes,
					sets=sets,
				)
			)

		workout = WorkoutDTO(
			title=title or "Imported Workout",
			description=description,
			start_time=iso(start_dt),
			routine_id=None,
			end_time=iso(end_dt),
			is_private=False,
			exercises=exercises,
		)
		return PostWorkoutDTO(workout=workout)