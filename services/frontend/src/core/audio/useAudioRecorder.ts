import { useCallback, useEffect, useRef, useState } from 'react';
import { AudioRecorderWithWAVConversion } from '@/utils/AudioRecorderWithWAVConversion';
import { BAR_COUNT, RECORDING_SECONDS } from './waveform';
import { createAnalyserLevelMeter, type LevelMeter } from './level-meter';
import { heightFromRms } from './levels';
import { createSpeechPauseDetector } from './speech-pause';

export type RecorderPhase = 'idle' | 'starting' | 'recording' | 'stopping';

export interface UseAudioRecorderOptions {
  onComplete: (wav: Blob) => void;
  onError: (error: Error) => void;
  maxSeconds?: number;
  detectPause?: boolean;
  /** Injected by tests; the default taps the stream through Web Audio. */
  createLevelMeter?: (stream: MediaStream) => LevelMeter;
}

export interface AudioRecorderState {
  phase: RecorderPhase;
  elapsedSeconds: number;
  /** One bar per committed window, at the loudness actually measured. */
  levels: number[];
  start: () => Promise<void>;
  stop: () => void;
  discard: () => void;
  speechPause: boolean;
}

/** Ticks at the export's cadence (App.tsx:838): 100ms steps. */
const TICK_MS = 100;

/**
 * Averages the meter across one window and commits a bar when the window is
 * full, so each bar is the loudness actually measured over its slice of time.
 * Returns null while the window is still filling.
 */
function createBarCollector(ticksPerBar: number): (level: number) => number | null {
  let window: number[] = [];

  return (level) => {
    window.push(level);

    if (window.length < ticksPerBar) {
      return null;
    }

    const mean = window.reduce((total, value) => total + value, 0) / window.length;
    window = [];
    return heightFromRms(mean);
  };
}

/**
 * The waveform is a nicety: a browser without Web Audio still records, so
 * neither reaching for the stream nor tapping it may take the recording down.
 */
function openMeter(
  getStream: () => MediaStream | null,
  createLevelMeter: (stream: MediaStream) => LevelMeter
): LevelMeter | null {
  try {
    const stream = getStream();
    return stream === null ? null : createLevelMeter(stream);
  } catch {
    return null;
  }
}

function watchForSpeechPause(enabled: boolean, onPause: () => void) {
  let detect = enabled ? createSpeechPauseDetector() : null;

  return (level: number, now: number) => {
    if (detect?.(level, now)) {
      detect = null;
      onPause();
    }
  };
}

function startRecordingTick({
  maxMs,
  detectPause,
  readLevel,
  onElapsed,
  onPause,
  onBar,
}: {
  maxMs: number;
  detectPause: boolean;
  readLevel: () => number | undefined;
  onElapsed: (elapsedMs: number) => void;
  onPause: () => void;
  onBar: (height: number) => void;
}) {
  const startedAt = performance.now();
  const collect = createBarCollector(Math.max(1, Math.round(maxMs / BAR_COUNT / TICK_MS)));
  const observePause = watchForSpeechPause(detectPause, onPause);

  return setInterval(() => {
    const now = performance.now();
    onElapsed(Math.min(maxMs, Math.round(now - startedAt)));
    const level = readLevel();
    if (level === undefined) return;
    observePause(level, now);
    const bar = collect(level);
    if (bar !== null) onBar(bar);
  }, TICK_MS);
}

function useRecordingMonitor() {
  const tickRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const meterRef = useRef<LevelMeter | null>(null);

  const clearTick = useCallback(() => {
    if (tickRef.current !== null) {
      clearInterval(tickRef.current);
      tickRef.current = null;
    }
  }, []);

  const closeMeter = useCallback(() => {
    meterRef.current?.close();
    meterRef.current = null;
  }, []);

  return { tickRef, meterRef, clearTick, closeMeter };
}

export function useAudioRecorder(options: UseAudioRecorderOptions): AudioRecorderState {
  const {
    onComplete,
    onError,
    maxSeconds = RECORDING_SECONDS,
    detectPause = false,
    createLevelMeter = createAnalyserLevelMeter,
  } = options;

  const [phase, setPhase] = useState<RecorderPhase>('idle');
  const [levels, setLevels] = useState<number[]>([]);
  const [speechPause, setSpeechPause] = useState(false);
  const [elapsedMs, setElapsedMs] = useState(0);

  const recorderRef = useRef<AudioRecorderWithWAVConversion | null>(null);
  const { tickRef, meterRef, clearTick, closeMeter } = useRecordingMonitor();
  // Held together in one ref so a new callback identity never restarts a
  // recording in progress; they are always replaced as a pair.
  const handlersRef = useRef({ onComplete, onError });

  useEffect(() => {
    handlersRef.current = { onComplete, onError };
  });

  const reset = useCallback(() => {
    clearTick();
    closeMeter();
    setPhase('idle');
    setElapsedMs(0);
    setLevels([]);
    setSpeechPause(false);
  }, [clearTick, closeMeter]);

  const start = useCallback(async () => {
    if (recorderRef.current !== null) return;
    setPhase('starting');

    const current = () => recorderRef.current === recorder;
    const finish = () => {
      recorderRef.current = null;
      reset();
    };
    const recorder = new AudioRecorderWithWAVConversion({
      maxDurationMs: maxSeconds * 1000,
      onStop: () => {
        if (!current()) return;
        clearTick();
        closeMeter();
        setPhase('stopping');
      },
      onDataAvailable: (wav) => {
        if (!current()) return;
        finish();
        handlersRef.current.onComplete(wav);
      },
      onError: (error) => {
        if (!current()) return;
        finish();
        handlersRef.current.onError(error);
      },
    });

    recorderRef.current = recorder;
    await recorder.startRecording();
    if (!current()) return;

    setElapsedMs(0);
    setPhase('recording');
    setLevels([]);

    meterRef.current = openMeter(() => recorder.getStream(), createLevelMeter);
    tickRef.current = startRecordingTick({
      maxMs: maxSeconds * 1000,
      detectPause,
      readLevel: () => meterRef.current?.read(),
      onElapsed: setElapsedMs,
      onPause: () => setSpeechPause(true),
      onBar: (bar) => {
        setLevels((previous) => (previous.length >= BAR_COUNT ? previous : [...previous, bar]));
      },
    });
  }, [clearTick, closeMeter, createLevelMeter, detectPause, maxSeconds, meterRef, reset, tickRef]);

  const stop = useCallback(() => {
    clearTick();
    recorderRef.current?.stopRecording();
  }, [clearTick]);

  const discard = useCallback(() => {
    const recorder = recorderRef.current;
    recorderRef.current = null;
    recorder?.discardRecording();
    reset();
  }, [reset]);

  useEffect(() => {
    return () => {
      clearTick();
      closeMeter();
      const recorder = recorderRef.current;
      recorderRef.current = null;
      recorder?.discardRecording();
    };
  }, [clearTick, closeMeter]);

  return {
    phase,
    elapsedSeconds: elapsedMs / 1000,
    levels,
    start,
    stop,
    discard,
    speechPause,
  };
}
