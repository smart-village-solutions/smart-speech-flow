# ADR 003: Detect speech activity before Whisper transcription

**Status:** Accepted (implementation and validation pending)

**Date:** 2026-12-03

## Context

Users reported that SSF sometimes produces text when nobody speaks. A nonempty
transcript can be translated, synthesized, and delivered as a conversation
message. The reported recordings were unavailable for analysis.

The [ASR service](../../services/asr/app.py) converts uploads to 16 kHz mono WAV
and sends the result to Whisper. The optional `NORMALIZE_ENABLE_VAD` setting
uses FFmpeg to trim quiet leading audio based on its level. Room noise can
exceed that threshold. Whisper also has an internal silence heuristic, but a
high transcript log probability can override its no-speech score.
[Whisper transcription source](https://github.com/openai/whisper/blob/v20250625/whisper/transcribe.py)

## Decision

- Run Silero voice activity detection (VAD) in the ASR service on the existing
  16 kHz mono audio before calling Whisper. Use ONNX Runtime on the CPU with
  one inference thread and load the model once per ASR process.
- If Silero finds no qualifying speech segment, skip Whisper and return the
  existing successful ASR response with empty `text`. The gateway maps it to
  HTTP 422 with `NO_SPEECH_RECOGNIZED`. The interface asks the user to record
  again. The gateway skips translation and speech synthesis and creates,
  stores, and broadcasts no conversation message.
- If Silero detects speech, pass the full normalized recording to Whisper.
  If the detector fails to load or run, treat it as an ASR service error.
  Reserve the no-speech response for audio that was successfully evaluated.

## Alternatives considered

- **FFmpeg level threshold.** The current filter is inexpensive, but
  loud noise and quiet speech can have overlapping levels.
- **Tune Whisper's silence thresholds.** This uses the existing model, but
  still calls Whisper for every clip and bases the decision on the same
  decoding pass that can produce the unwanted text.

## Consequences

Each recording adds a CPU check. An ONNX V5 benchmark on one Ryzen Threadripper
3960X thread reported roughly 60 ms of VAD processing for 10 seconds of audio.
That figure covers the published benchmark only. CPU inference requires no
additional GPU memory, and recordings rejected by Silero skip Whisper entirely.
[Silero performance metrics](https://github.com/snakers4/silero-vad/wiki/Performance-Metrics/6280a7a0522776f85c0c36966f10c8d3fff3c398)

The detector can miss quiet or very brief speech, and foreground or background
voices can trigger it. Whisper can still invent text during a pause in a
recording that contains speech. Transcribing individual detected speech
segments with padding is a follow-up option if this remains a problem.

## Validation

Start and submit an audio recording without speaking in the normal
conversation flow. The check passes if the interface asks the user to record
again and no text appears as a conversation message.

## Related documents

- [Gateway empty-transcript contract](../../openspec/specs/api-gateway-modular-architecture/spec.md#scenario-empty-transcript)
