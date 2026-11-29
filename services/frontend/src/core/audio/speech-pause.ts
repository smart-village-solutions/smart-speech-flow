const PAUSE_MS = 2_500;
const MAX_SAMPLE_GAP_MS = 400;
const MIN_SPEECH_LEVEL = 0.012;

/** A quiet-input hint only. This estimate never stops or submits a recording. */
export function createSpeechPauseDetector(): (rms: number, now: number) => boolean {
  let noiseFloor = 0.003;
  let voicedSamples = 0;
  let hasSpoken = false;
  let quietSince: number | null = null;
  let previousAt: number | null = null;

  return (rms, now) => {
    if (previousAt !== null && now - previousAt > MAX_SAMPLE_GAP_MS) {
      quietSince = null;
      voicedSamples = 0;
    }
    previousAt = now;

    const threshold = Math.max(MIN_SPEECH_LEVEL, noiseFloor * 3);
    if (rms >= threshold) {
      voicedSamples += 1;
      hasSpoken ||= voicedSamples >= 3;
      quietSince = null;
      return false;
    }

    noiseFloor += (rms - noiseFloor) * 0.05;
    voicedSamples = 0;
    if (!hasSpoken) return false;
    quietSince ??= now;
    return now - quietSince >= PAUSE_MS;
  };
}
