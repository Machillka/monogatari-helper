#!/usr/bin/env python3
"""Normalize and validate an audited TTS pipeline report for human review."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


ALLOWED_STATUS = {"accepted_candidate", "review"}
MODEL_FAILURE_REASONS = {
    "asr_analysis_failed",
    "background_analysis_failed",
    "speaker_analysis_failed",
    "model_unavailable",
    "tool_failed",
}
TIMESTAMP_PATTERN = re.compile(r"-(?P<start>\d+)-(?P<end>\d+)\.wav$", re.I)


class DeliveryError(RuntimeError):
    """Raised when a pipeline report is unsafe to deliver."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def milliseconds(seconds: Any) -> int:
    value = Decimal(str(seconds)) * Decimal("1000")
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def resolve_record_path(repo_root: Path, value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = repo_root / path
    return path.resolve()


def subtitle_label_source(metrics: dict[str, Any]) -> str:
    subtitle = metrics.get("subtitle") or {}
    speakers = subtitle.get("subtitle_speakers") or []
    return "subtitle" if speakers else "none"


def build_payload(report: dict[str, Any], report_path: Path, repo_root: Path) -> dict[str, Any]:
    if report.get("status") != "success":
        raise DeliveryError("Pipeline report status is not success")
    if report.get("source_files_unchanged") is not True:
        raise DeliveryError("Source unchanged evidence is missing or false")

    results = report.get("results")
    if not isinstance(results, list):
        raise DeliveryError("Pipeline report results must be an array")

    source_failures = [
        row for row in report.get("sources", []) if row.get("source_unchanged") is not True
    ]
    if source_failures:
        raise DeliveryError(f"Source hash mismatch count: {len(source_failures)}")

    seen_names: set[str] = set()
    items: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()
    bucket_counts: Counter[str] = Counter()
    reason_counts: Counter[str] = Counter()

    for index, row in enumerate(results, start=1):
        status = str(row.get("automatic_status", ""))
        if status not in ALLOWED_STATUS:
            raise DeliveryError(f"Item {index} has illegal automatic status: {status!r}")

        reasons = [str(value) for value in row.get("reasons", [])]
        failures = MODEL_FAILURE_REASONS.intersection(reasons)
        background_error = ((row.get("metrics") or {}).get("background") or {}).get(
            "background_analysis_failed"
        )
        if failures or background_error:
            evidence = sorted(failures) or [str(background_error)]
            raise DeliveryError(f"Item {index} has model/tool failure: {evidence}")

        output_filename = str(row.get("output_filename", ""))
        match = TIMESTAMP_PATTERN.search(output_filename)
        if not match:
            raise DeliveryError(f"Item {index} filename lacks millisecond timestamps")
        start_ms = milliseconds(row.get("start_seconds"))
        end_ms = milliseconds(row.get("end_seconds"))
        if int(match.group("start")) != start_ms or int(match.group("end")) != end_ms:
            raise DeliveryError(f"Item {index} filename timestamps differ from report")
        if end_ms <= start_ms:
            raise DeliveryError(f"Item {index} has a non-positive time span")
        if output_filename in seen_names:
            raise DeliveryError(f"Duplicate output filename: {output_filename}")
        seen_names.add(output_filename)

        output_path = resolve_record_path(repo_root, str(row.get("output_path", "")))
        if not output_path.is_file():
            raise DeliveryError(f"Item {index} output does not exist: {output_path}")
        expected_sha = str(row.get("output_sha256", "")).lower()
        actual_sha = sha256_file(output_path)
        if not expected_sha or actual_sha != expected_sha:
            raise DeliveryError(f"Item {index} output SHA-256 mismatch: {output_path}")

        bucket = str(row.get("bucket", ""))
        if status == "accepted_candidate" and bucket != "02_accepted_candidate":
            raise DeliveryError(f"Item {index} accepted candidate has wrong bucket: {bucket}")
        if status == "review" and not bucket.startswith("01_review/"):
            raise DeliveryError(f"Item {index} review item has wrong bucket: {bucket}")

        metrics = row.get("metrics") or {}
        item = {
            "item_id": str(row.get("item_id", "")),
            "automatic_status": status,
            "requires_human_review": True,
            "review_queue": (
                "candidate_confirmation" if status == "accepted_candidate" else "issue_review"
            ),
            "bucket": bucket,
            "reasons": reasons,
            "work": str(row.get("series", "")),
            "speaker_folder": row.get("speaker_output_folder") or "_unassigned",
            "speaker_label_source": subtitle_label_source(metrics),
            "source_path": str(row.get("source_path", "")),
            "source_sha256": str(row.get("source_sha256", "")),
            "start_ms": start_ms,
            "end_ms": end_ms,
            "duration_seconds": row.get("duration_seconds"),
            "output_filename": output_filename,
            "output_path": str(row.get("output_path", "")),
            "output_sha256": expected_sha,
            "metrics": metrics,
        }
        items.append(item)
        status_counts[status] += 1
        bucket_counts[bucket] += 1
        reason_counts.update(reasons)

    reported_count = report.get("candidate_count")
    if reported_count is not None and int(reported_count) != len(items):
        raise DeliveryError(
            f"Candidate/result mismatch: report={reported_count}, results={len(items)}"
        )

    return {
        "schema_version": 1,
        "run_id": report_path.stem,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_files_unchanged": True,
        "source_report_sha256": sha256_file(report_path),
        "summary": {
            "total": len(items),
            "accepted_candidate": status_counts["accepted_candidate"],
            "review": status_counts["review"],
            "buckets": dict(sorted(bucket_counts.items())),
            "reasons": dict(sorted(reason_counts.items())),
        },
        "items": items,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate without writing review-list.json",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report_path = args.report.resolve()
    repo_root = args.repo_root.resolve()
    with report_path.open("r", encoding="utf-8-sig") as stream:
        report = json.load(stream)
    payload = build_payload(report, report_path, repo_root)

    if not args.check_only:
        if args.output is None:
            raise DeliveryError("--output is required unless --check-only is used")
        output_path = args.output.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"review_list={output_path}")

    print(
        json.dumps(
            {
                "status": "valid",
                "total": payload["summary"]["total"],
                "accepted_candidate": payload["summary"]["accepted_candidate"],
                "review": payload["summary"]["review"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
