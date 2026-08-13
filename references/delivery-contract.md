# Delivery contract

## Directory layout

Use a run-specific root so old output is never cleared:

```text
output/<run-id>/
  01_review/
    01_multi_speaker/<work>/<speaker-or-_unassigned>/*.wav
    02_background_loud/<work>/<speaker-or-_unassigned>/*.wav
    03_boundary_incomplete/<work>/<speaker-or-_unassigned>/*.wav
    04_combined_risk/<work>/<speaker-or-_unassigned>/*.wav
    05_subtitle_asr_mismatch/<work>/<speaker-or-_unassigned>/*.wav
  02_accepted_candidate/<work>/<speaker-or-_unassigned>/*.wav
  review-list.json
```

If a trusted speaker/dataset name is supplied, use its explicitly configured sanitized folder. If none is supplied, use `_unassigned` or a deterministic anonymous ID such as `speaker_000`. Never derive a real identity from audio.

## Filename

Use:

```text
<work-code>-<source-id>-<start-ms>-<end-ms>.wav
```

- `work-code` comes from an explicit configuration map; do not invent or respell it.
- `source-id` is an episode identifier when available (prefer two digits), otherwise a deterministic configured source index.
- `start-ms` and `end-ms` are absolute positions on the selected source audio, rounded to the nearest millisecond using half-up behavior.
- Example: `BakeMonigatari-06-863536-865636.wav`.
- Block export if the work code or source ID is unresolved.

## WAV delivery

- Re-export from the high-quality master, not 16 kHz analysis audio.
- Default to mono PCM WAV at the project-configured training rate, commonly 32 kHz or 44.1 kHz.
- Record codec, channels, sample rate, duration, file size, and SHA-256.
- Never overwrite an existing different file. A matching existing file may be resumed only after fingerprint verification.

## `review-list.json`

Include every output clip because `accepted_candidate` still requires human approval:

```json
{
  "schema_version": 1,
  "run_id": "work-episode-full",
  "generated_at": "ISO-8601 UTC",
  "source_files_unchanged": true,
  "source_report_sha256": "hex",
  "summary": {
    "total": 2,
    "accepted_candidate": 1,
    "review": 1
  },
  "items": [
    {
      "item_id": "stable-id",
      "automatic_status": "review",
      "requires_human_review": true,
      "review_queue": "issue_review",
      "bucket": "01_review/02_background_loud",
      "reasons": ["background_too_loud"],
      "work": "作品名",
      "speaker_folder": "_unassigned",
      "speaker_label_source": "none",
      "source_path": "sources/work/source.mkv",
      "source_sha256": "hex",
      "start_ms": 863536,
      "end_ms": 865636,
      "duration_seconds": 2.1,
      "output_filename": "Work-01-863536-865636.wav",
      "output_path": "output/run/.../Work-01-863536-865636.wav",
      "output_sha256": "hex",
      "metrics": {}
    }
  ]
}
```

Allowed automatic statuses are only `accepted_candidate` and `review`. Use `review_queue: candidate_confirmation` for accepted candidates and `issue_review` otherwise.

## Required final checks

- result count = WAV count = JSON item count;
- all paths exist inside the configured output root;
- filename timestamps equal report timestamps;
- no duplicate filename within the run;
- every WAV SHA-256 matches;
- every source before/after SHA-256 matches;
- no model failure reason exists in a completed delivery;
- all automatic statuses are legal;
- no clip was copied to a final accepted dataset without human approval.
