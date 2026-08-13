# Quality gates

## Candidate target

- Preferred duration: 3.0–15.0 seconds.
- Prefer one complete utterance or a coherent same-speaker utterance group.
- Preserve natural leading/trailing silence without clipping speech.
- Keep the exported waveform unprocessed except for lossless decoding, channel selection/downmix, and configured sample-rate conversion.

## Evidence required for `accepted_candidate`

Require all of the following:

1. Duration is within the configured training range.
2. Target-language speech is present with usable ASR timing/coverage evidence.
3. Start and end do not appear clipped or semantically incomplete.
4. Speaker windows are sufficiently consistent and show no credible change/overlap.
5. Background evidence satisfies every configured threshold.
6. Subtitle/ASR timing evidence is not materially contradictory when subtitles exist.
7. Every required model ran successfully and produced finite metrics.

Failure of any item routes the clip to `review`. Automatic processing never produces `accepted`.

## Default issue categories and precedence

Assign one primary folder while retaining every reason in JSON:

1. `01_multi_speaker`: suspected speaker change, overlap, or strong speaker inconsistency.
2. `02_background_loud`: background/music/noise exceeds thresholds and there is no higher-priority speaker issue.
3. `03_boundary_incomplete`: clipped start/end, semantic continuation, or incomplete utterance only.
4. `04_combined_risk`: multiple issue families, insufficient evidence, duration outside range, no speech, or model/tool failure.
5. `05_subtitle_asr_mismatch`: large subtitle/ASR timing, language, coverage, or coarse-length discrepancy without a higher-priority issue.
6. `02_accepted_candidate`: no reasons remain.

Do not delete issue clips. They are excluded from automatic training eligibility but retained for human review.

## Speaker consistency

- Analyze overlapping windows across the active speech region.
- Record pairwise, adjacent, and centroid similarity evidence plus window count.
- Treat too few windows as `speaker_evidence_insufficient`.
- Treat credible abrupt similarity drops as `speaker_change_suspected`.
- Treat generally unstable embeddings as `speaker_consistency_uncertain`.
- A subtitle speaker name determines metadata/folder routing only; it cannot override audio inconsistency.

## Background interference

Evaluate global and active-frame evidence, not only whole-clip RMS. Record at least:

- vocal-to-background dB globally;
- background-to-mix dB;
- active-frame vocal/background p10 and median;
- fraction of frames where background is close to vocal.

Conservative reference thresholds for commentary/dialogue material:

```text
global vocal/background >= 20 dB
active-frame p10 >= 12 dB
active-frame median >= 20 dB
background/mix <= -18 dB
close-background fraction <= 0.15
```

Tune only through explicit configuration and preserve the values in the report. Missing or failed background evidence never passes automatically.

## Boundary completeness

- Inspect leading/trailing activity and ASR first/last-word probability.
- Flag strong continuation endings, ambiguous grammatical endings, and context-dependent openings.
- Merge same-speaker subtitle cues before judging semantic completeness.
- Never repair a long clip using fixed-duration cuts through active speech. Use silence, word, or subtitle cue boundaries; otherwise review it whole.

## Subtitle/ASR comparison

Compare speech presence, detected language, first/last speech timing, span coverage, and coarse relative text length. Do not compare translated subtitle text and source-language ASR by literal edit distance.
