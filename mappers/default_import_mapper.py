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
	def to_post_workouts(records: Sequence[WorkoutCsvRecord]) -> List[PostWorkoutDTO]:
		"""Convert a mixed list of `WorkoutCsvRecord` rows into multiple workouts.

		Grouping strategy (updated):
		* Group by the combination of workout title and the DATE component of the
		  `start_time` (YYYY-MM-DD). This means each (Title, Day) pair becomes a
		  distinct workout, even if multiple days share the same title.
		* If the title is missing, a synthetic "Imported Workout" title is used.
		* If `start_time` is missing, grouping falls back to just the title (so all
		  such undated rows for the same title collect together).

		Examples:
		  Title = "Leg Day", start_time = 2025-07-09T05:00 -> key: "Leg Day 2025-07-09"
		  Title = None, start_time = 2025-07-09T06:00       -> key: "Imported Workout 2025-07-09"
		  Title = "Pull", no start_time                    -> key: "Pull"

		Adjust as needed if later a session-level identifier is introduced.
		"""
		if not records:
			raise ValueError("No records to map")

		# Stage 1: bucket records into workout groups.
		workout_buckets: Dict[str, List[WorkoutCsvRecord]] = defaultdict(list)
		for r in records:
			title_part = (r.title.strip() if r.title and r.title.strip() else "Imported Workout")
			if not r.start_time:
				raise ValueError("All records must have a start_time for grouping") 
			else:
				date_part = r.start_time.date().isoformat()
				key = f"{title_part} {date_part}"
				workout_buckets[key].append(r)

		def build_single(rec_group: List[WorkoutCsvRecord]) -> PostWorkoutDTO:
			"""Internal helper that mirrors previous single-workout mapping logic."""
			# Workout meta
			title = next((r.title for r in rec_group if r.title), "Imported Workout")
			description = next((r.description for r in rec_group if r.description), None)
			start_candidates = [r.start_time for r in rec_group if r.start_time]
			end_candidates = [r.end_time for r in rec_group if r.end_time]
			
			if not start_candidates and not end_candidates:
				raise ValueError("At least one record must have a start_time or end_time")
	
			start_dt = min(start_candidates)
			end_dt = max(end_candidates) if end_candidates else start_dt

			def iso(dt: datetime) -> str:
				if dt.tzinfo is None:
					dt = dt.replace(tzinfo=timezone.utc)
				return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

			# Group exercises within this workout
			grouped: Dict[Tuple[str, Optional[int]], List[WorkoutCsvRecord]] = defaultdict(list)
			for r in rec_group:
				if r.is_empty():
					continue
				grouped[(r.exercise_title, r.superset_id)].append(r)

			exercises: List[WorkoutExerciseDTO] = []
			for (exercise_title, superset_id), recs in grouped.items():
				notes = next((r.exercise_notes for r in recs if r.exercise_notes), None)
				sorted_recs = sorted(
					recs,
					key=lambda r: (r.set_index is None, r.set_index if r.set_index is not None else 10**9),
				)
				sets: List[WorkoutSetDTO] = []
				for r in sorted_recs:
					distance_m = None
					if r.distance_km is not None:
						# Convert km->m and round to nearest int (API expects integer meters)
						try:
							distance_m = int(round(r.distance_km * 1000))
						except Exception:
							distance_m = None
					sets.append(WorkoutSetDTO(
						type=r.set_type or "normal",
						weight_kg=r.weight_kg,
						reps=r.reps,
						distance_meters=distance_m,
						duration_seconds=r.duration_seconds,
						custom_metric=None,
						rpe=r.rpe,
					))
				exercises.append(WorkoutExerciseDTO(
					exercise_template_id=_slugify(exercise_title),
					superset_id=superset_id,
					notes=notes,
					sets=sets,
				))

			return PostWorkoutDTO(workout=WorkoutDTO(
				title=title or "Imported Workout",
				description=description,
				start_time=iso(start_dt),
				routine_id=None,
				end_time=iso(end_dt),
				is_private=False,
				exercises=exercises,
			))

		# Preserve insertion order by iterating over buckets in encounter order.
		ordered_keys = list(workout_buckets.keys())
		return [build_single(workout_buckets[k]) for k in ordered_keys]

	@staticmethod
	def to_post_workout(records: Sequence[WorkoutCsvRecord]) -> PostWorkoutDTO:  # backward compatibility
		"""Return the first workout (legacy single-workout API).

		Prefer `to_post_workouts` for multi-workout CSVs.
		"""
		return DefaultImportMapper.to_post_workouts(records)[0]