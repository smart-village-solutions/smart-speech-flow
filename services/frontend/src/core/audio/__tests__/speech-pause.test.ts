import { describe, expect, it } from 'vitest';
import { createSpeechPauseDetector } from '../speech-pause';

describe('first contribution pause detection', () => {
  it('waits for sustained speech followed by 2.5 seconds of quiet input', () => {
    const observe = createSpeechPauseDetector();
    for (let ms = 0; ms <= 3_000; ms += 100) expect(observe(0.002, ms)).toBe(false);
    for (let ms = 3_100; ms <= 3_400; ms += 100) expect(observe(0.05, ms)).toBe(false);
    for (let ms = 3_500; ms < 6_000; ms += 100) expect(observe(0.002, ms)).toBe(false);
    expect(observe(0.002, 6_000)).toBe(true);
  });

  it('starts the quiet interval over after resumed speech or an unsampled gap', () => {
    const observe = createSpeechPauseDetector();
    [0, 100, 200].forEach((ms) => observe(0.07, ms));
    for (let ms = 300; ms <= 2_600; ms += 100) observe(0, ms);
    expect(observe(0.05, 2_700)).toBe(false);
    expect(observe(0, 2_800)).toBe(false);
    expect(observe(0, 5_400)).toBe(false);
    for (let ms = 5_500; ms < 7_900; ms += 100) expect(observe(0, ms)).toBe(false);
    expect(observe(0, 7_900)).toBe(true);
  });
});
