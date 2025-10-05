"""CLI entrypoint for importing a workout CSV and emitting Hevy-style JSON.

Usage (PowerShell):
  python hevy-import.py path/to/workout.csv > workout.json

Steps performed:
 1. Load CSV rows into `WorkoutCsvRecord` objects via `WorkoutCsvImporter`.
 2. Map those records into a `PostWorkoutDTO` via `DefaultImportMapper`.
 3. Print the resulting JSON (to stdout).

Exit codes:
  0 = success
  1 = CSV load/parsing failure
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from importers.default_importer import WorkoutCsvImporter
from mappers.default_import_mapper import DefaultImportMapper
from models.default_import_dtos import WorkoutCsvRecord
from models.hevy_api_dtos import PostWorkoutDTO


def build_arg_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		prog="hevy-import",
		description="Import a workout CSV file and output a Hevy PostWorkout JSON payload.",
	)
	parser.add_argument(
		"csv_path",
		type=Path,
		help="Path to the workout CSV file to import.",
	)
	parser.add_argument(
		"--encoding",
		default="utf-8-sig",
		help="File encoding (default: %(default)s). Use utf-8-sig to auto-skip BOM.",
	)
	parser.add_argument(
		"--time-format",
		default="%d %b %Y, %H:%M",
		help="Datetime strptime format for start_time/end_time columns (default: %(default)s).",
	)
	parser.add_argument(
		"--strict-headers",
		action="store_true",
		help="Fail if expected headers are missing (otherwise only warn).",
	)
	parser.add_argument(
		"--no-skip-empty",
		action="store_true",
		help="Include rows considered empty (by default they're skipped).",
	)
	parser.add_argument(
		"--indent",
		type=int,
		default=2,
		help="Pretty-print JSON with this indent (0 or negative for most compact).",
	)
	parser.add_argument(
		"--routine-id",
		dest="routine_id",
		help="Optional routine ID to attach to each workout (string).",
	)
	parser.add_argument(
		"--post",
		action="store_true",
		help="Perform real POST requests to the Hevy API (otherwise just print JSON).",
	)
	return parser


def main(argv: list[str] | None = None) -> int:
	parser = build_arg_parser()
	args = parser.parse_args(argv)

	csv_path: Path = args.csv_path
	if not csv_path.exists():
		print(f"[ERROR] CSV file not found: {csv_path}", file=sys.stderr)
		return 1

	try:
		records: list[WorkoutCsvRecord] = WorkoutCsvImporter.load_csv(
			csv_path,
			encoding=args.encoding,
			time_format=args.time_format,
			strict_headers=args.strict_headers,
			skip_empty=not args.no_skip_empty,
		)
	except Exception as e:  # pragma: no cover - defensive
		print(f"[ERROR] Failed to load CSV: {e}", file=sys.stderr)
		return 1

	workouts: list[PostWorkoutDTO] = DefaultImportMapper.to_post_workouts(records)

	# Inject routine_id if provided by user (post-mapping to keep mapper pure)
	if args.routine_id:
		for w in workouts:
			w.workout.routine_id = args.routine_id

	indent = None if args.indent is None or args.indent < 0 else args.indent
	# Always output JSON to stdout first (single or multi)
	import json as _json
	if len(workouts) == 1:
		print(workouts[0].to_json(indent=indent if indent is not None else 2))
	else:
		collection = {"workouts": [w.workout.to_dict() for w in workouts], "count": len(workouts)}
		print(_json.dumps(collection, ensure_ascii=False, indent=indent if indent is not None else 2))

	# Optionally perform POST requests
	if args.post:
		try:
			import requests  # local import only when posting
		except ImportError:  # pragma: no cover
			print("[ERROR] 'requests' library not installed.", file=sys.stderr)
			return 1
		api_endpoint = "https://api.hevyapp.com/v1/workouts"
		headers = {"accept": "application/json", "api-key": "52615023-41cf-478b-a652-d8411f203aaa"}
		for idx, w in enumerate(workouts, start=1):
			payload = {"workout": w.workout.to_dict()}
			resp = requests.post(api_endpoint, headers=headers, json=payload, timeout=30)
			print(f"POST {idx}/{len(workouts)} -> {resp.status_code}")
			if not resp.ok:
				print(f"Body: {resp.text}", file=sys.stderr)
		
	return 0


if __name__ == "__main__":  # pragma: no cover - CLI invocation
	raise SystemExit(main())

