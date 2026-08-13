---
name: prepare-tts-dataset
description: Acquire audio from supplied media or audio files, segment it into TTS-ready clips with subtitle-first boundaries or a locally deployed ASR fallback, screen speaker consistency, background noise, speech presence, duration, and boundary completeness, then deliver classified WAV files and a JSON human-review queue. Use for building, slicing, auditing, filtering, or packaging speech/TTS datasets from videos, audio tracks, subtitle archives, ASS/SRT/VTT files, commentary tracks, podcasts, dialogue recordings, or similar source material.
---

# Prepare TTS Dataset

Build an auditable TTS dataset without modifying source media. Prefer complete utterances, one speaker per clip, and low background interference over maximizing accepted volume.

## Load only the needed references

- Read [references/tool-routing.md](references/tool-routing.md) before selecting extraction, subtitle, ASR, speaker, or background tools.
- Read [references/quality-gates.md](references/quality-gates.md) before defining thresholds or classifying clips.
- Read [references/delivery-contract.md](references/delivery-contract.md) before exporting files or producing the JSON review queue.

## Non-negotiable boundaries

1. Treat every supplied video, audio file, archive, and subtitle as read-only.
2. Put extracted masters, models, virtual environments, caches, temporary WAVs, state, and command logs under `work/`.
3. Put only review copies, candidate clips, indexes, and final reports under `output/`.
4. Never delete rejected, silent, overlapping, multi-speaker, noisy, or failed clips automatically; classify them for review.
5. Never label an automatic result `accepted`. Use `accepted_candidate`; human approval is mandatory before final dataset acceptance.
6. Do not infer a real person, character, or voice actor from audio. Use supplied names, human-authored subtitle labels, approved mappings, or anonymous stable IDs.
7. Record argv, exit code, stdout, and stderr for every external command. Fingerprint inputs, configuration, models, and outputs with SHA-256.
8. A failed or unavailable required model blocks its dependent decision. Do not invent metrics or silently pass the clip.

## Execute the workflow

### 1. Freeze scope and inventory sources

- Identify the work/dataset name, selected files, intended audio track, language, subtitle files, optional speaker name, output root, and naming code.
- Run `ffprobe` on media containers and list every audio stream. Require user confirmation when the intended stream is ambiguous.
- Snapshot source size, duration, codec, sample rate, channels, and SHA-256 before processing.
- Check existing output and work directories. Resume only when both input and configuration fingerprints match.
- Before editing project files, summarize the intended files, reason, and verification commands.

### 2. Acquire a high-quality audio master

- If audio is supplied directly, use it as the read-only master.
- If the source is video, extract only the confirmed stream. Prefer stream copy when the codec/container permits it; otherwise create a lossless PCM/FLAC working master.
- Verify stream-copy extraction using codec properties and compressed-packet hash when possible.
- Keep the master at source quality. Generate 16 kHz mono copies only for analysis; never export training clips from analysis audio.

### 3. Select boundaries

Use this priority order:

1. Confirmed dialogue subtitle/alignment file (`.ass`, `.srt`, `.vtt`, or equivalent).
2. Existing local ASR/VAD stack.
3. Minimal isolated ASR deployment under `work/` after installation/network approval.

In subtitle mode:

- Exclude notes, warnings, signs, translator comments, karaoke, and non-dialogue styles.
- Use subtitle cue timestamps as authoritative candidate boundaries.
- Merge adjacent cues from the same subtitle speaker toward 3–15 seconds when the gap is small.
- Split only at an existing cue boundary. Do not cut active speech at an arbitrary fixed duration.
- Cross-check Japanese/target-language ASR for speech presence, timing coverage, language, and coarse length only. Never use literal edit distance across different languages.
- Treat subtitle speaker labels as human metadata, not audio-derived identity.

Without subtitles:

- Deploy or reuse ASR/VAD according to `references/tool-routing.md`.
- Propose boundaries at silence/word boundaries, then expand to avoid clipped phonemes.
- Merge compatible adjacent spans toward 3–15 seconds.
- Send uninterrupted speech longer than 15 seconds to review instead of fixed-duration cutting.

### 4. Run quality gates

- Evaluate duration, speech presence, boundary completeness, speaker consistency, overlap, background interference, ASR confidence, and model availability.
- Apply the exact precedence and categories in `references/quality-gates.md`.
- Re-export every deliverable from the high-quality master using absolute source timestamps rounded to milliseconds.
- Do not apply aggressive denoising, gating, compression, or loudness normalization automatically.

### 5. Deliver classified clips

- Follow `references/delivery-contract.md` exactly.
- If the user supplies a trusted speaker/dataset name, use its sanitized configured folder name.
- Otherwise use `_unassigned` or an anonymous deterministic cluster such as `speaker_000`; do not guess identity.
- Preserve work name, review status, issue category, optional speaker folder, and millisecond timestamps in the output organization.
- Keep every `accepted_candidate` separated from issue-review folders.

### 6. Produce and validate the JSON review queue

- Write `output/<run-id>/review-list.json` using the schema in `references/delivery-contract.md`.
- Include all clips, including `accepted_candidate`, because every automatic result still requires human confirmation.
- If the pipeline produced a report with a `results` array compatible with this repository, normalize it with:

```powershell
python .\prepare-tts-dataset\scripts\build_review_list.py `
  --report .\output\reports\<run-id>.json `
  --repo-root . `
  --output .\output\<run-id>\review-list.json
```

- The script fails on missing output files, hash mismatches, illegal automatic status, malformed timestamps, missing source-unchanged evidence, or background/model failures.

### 7. Verify completion

Report concrete evidence:

- selected source count and hashes before/after;
- candidate, `accepted_candidate`, and review counts;
- counts by issue and speaker folder;
- duration distribution (`<3s`, `3–15s`, `>15s`);
- model/tool failure count;
- output existence, SHA-256, naming, timestamp, duplicate, and JSON-list checks;
- confirmation that previous output and all source files remain unchanged.

Do not call the workflow complete if a required model failed, any output hash differs, the source changed, or the JSON review queue is absent.
