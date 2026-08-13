# Tool routing

## Current repository fast path

Prefer existing repository scripts when running inside `E:\Monogatari-TTS`:

| Need | Existing entry point |
|---|---|
| Enumerate media streams | `ffprobe` |
| Extract confirmed audio track | `scripts/extract-track2.ps1` or a scoped equivalent |
| Prepare subtitle candidates | `scripts/run-source-resegmentation.ps1 subtitles -Config <config>` |
| Run tests | `scripts/run-source-resegmentation.ps1 test -Config <config>` |
| Run full audit | `scripts/run-source-resegmentation.ps1 full -Config <config>` |
| Install local Japanese ASR | `scripts/setup-asr.ps1 -PythonExecutable <python> -Config <config>` |
| Smoke-test ASR | `scripts/run-asr-smoke.ps1` |

Do not assume Track 2 in another project. Enumerate streams and require confirmation.

## Subtitle route

Support ASS, SRT, and VTT. Preserve the original file and extract archives only under `work/`.

For ASS, parse `Format:` fields rather than assuming fixed column positions. Use dialogue start/end, style, name, and text. Remove override tags only for analysis; retain raw text in metadata.

Use a configured allow/exclude policy for dialogue styles. Exclude signs, notes, warnings, comments, karaoke, and translator annotations.

## Minimal ASR fallback

Reuse an existing verified model first. If none exists, request approval before network access or dependency installation, then keep everything isolated:

```text
work/
  vendor/faster-whisper/
  venvs/asr/
  models/faster-whisper-large-v3/
  cache/huggingface/
  logs/asr-setup/<run-id>/
```

Preferred repository: `https://github.com/SYSTRAN/faster-whisper.git`.

Minimal sequence on Windows PowerShell:

```powershell
git clone --depth 1 https://github.com/SYSTRAN/faster-whisper.git .\work\vendor\faster-whisper
python -m venv .\work\venvs\asr
& .\work\venvs\asr\Scripts\python.exe -m pip install --upgrade pip
& .\work\venvs\asr\Scripts\python.exe -m pip install --editable .\work\vendor\faster-whisper
```

Download a pinned model revision into `work/models/`; show native Hugging Face progress when running interactively. Record repository commit, package freeze, model file manifest, and SHA-256. Run three real-audio smoke tests before batch processing.

Use target-language ASR with word timestamps and a deterministic temperature. Use VAD only to propose speech spans; it does not prove utterance completeness or speaker identity.

## Speaker and background routes

- Prefer a local, pinned speaker-embedding model. Compare windows within one source file unless cross-file clustering is explicitly enabled.
- Use anonymous cluster IDs for audio-derived grouping.
- Prefer a local vocal/background separation model for background evidence. Run it in full precision when half precision produces non-finite values.
- Skip separation below the configured minimum analyzable duration and record `background_evidence_insufficient`; never treat missing evidence as clean audio.
- If the model emits NaN/Inf or fails, classify the dependent result as blocked/review and retry only with a documented stable configuration.

## Command audit record

For every external command, store a JSON record under `work/logs/<stage>/<run-id>/`:

```json
{
  "argv": ["tool", "arg1"],
  "exit_code": 0,
  "stdout": "...",
  "stderr": "...",
  "started_at": "ISO-8601",
  "completed_at": "ISO-8601"
}
```
