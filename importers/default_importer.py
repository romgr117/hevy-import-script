from __future__ import annotations

import json
from pathlib import Path
from typing import List
import csv

from models.default_import_dtos import WorkoutCsvRecord

EXPECTED_WORKOUT_CSV_HEADERS: List[str] = [
	"title",
	"start_time",
	"end_time",
	"description",
	"exercise_title",
	"superset_id",
	"exercise_notes",
	"set_index",
	"set_type",
	"weight_kg",
	"reps",
	"distance_km",
	"duration_seconds",
	"rpe",
]

class WorkoutCsvImporter:
	"""Importer responsible for turning a workout CSV into `WorkoutCsvRecord` objects.

	Usage:
		from importers.default-importer import WorkoutCsvImporter
		records = WorkoutCsvImporter.load_csv("workouts.csv")

	You can adjust behavior via keyword arguments (see `load_csv`).
	"""

	@staticmethod
	def load_csv(
		path: str | Path,
		*,
		encoding: str = "utf-8",
		time_format: str = "%d %b %Y, %H:%M",  # Example: 9 Jul 2025, 05:00
		strict_headers: bool = False,
		skip_empty: bool = True,
	) -> list[WorkoutCsvRecord]:
		"""Load a CSV file into a list of `WorkoutCsvRecord` objects.

		Parameters
		----------
		path: str | Path
			Path to the CSV file.
		encoding: str
			Text encoding for opening the file (default utf-8).
		time_format: str
			Datetime format for parsing `start_time` / `end_time` columns. Default "%d %b %Y, %H:%M" (e.g. "9 Jul 2025, 05:00").
		strict_headers: bool
			If True, raises a ValueError when the CSV headers differ from
			`EXPECTED_WORKOUT_CSV_HEADERS` (order-insensitive). If False, proceeds
			and only logs (prints) a warning message.
		skip_empty: bool
			If True, rows that evaluate `record.is_empty()` are discarded.
		"""
		p = Path(path)
		if not p.exists():
			raise FileNotFoundError(f"CSV file not found: {p}")

		records: list[WorkoutCsvRecord] = []
		with p.open("r", encoding=encoding, newline="") as f:
			reader = csv.DictReader(f)
			if reader.fieldnames:
				# Strip whitespace & BOM (\ufeff) from header names.
				incoming = [h.strip().lstrip("\ufeff") for h in reader.fieldnames]
				missing = [h for h in EXPECTED_WORKOUT_CSV_HEADERS if h not in incoming]
				if missing:
					msg = (
						"Missing expected CSV headers: " + ", ".join(missing) +
						". Found: [" + ", ".join(incoming) + "]"
					)
					if strict_headers:
						raise ValueError(msg)
					else:  # pragma: no cover
						# Guard against console encoding errors from exotic chars.
						try:
							print("[WorkoutCsvImporter.load_csv] WARNING:", msg)
						except UnicodeEncodeError:  # pragma: no cover - defensive
							print("[WorkoutCsvImporter.load_csv] WARNING: header issue (Unicode in headers suppressed)")
			for row in reader:
				# Sanitize potential BOM on first column key if file opened without utf-8-sig.
				sanitized = { (k.lstrip("\ufeff") if isinstance(k, str) else k): v for k, v in row.items() }
				record = WorkoutCsvRecord.from_row(sanitized, time_format=time_format)
				if skip_empty and record.is_empty():
					continue
				records.append(record)
		return records

__all__ = ["WorkoutCsvImporter", "EXPECTED_WORKOUT_CSV_HEADERS"]