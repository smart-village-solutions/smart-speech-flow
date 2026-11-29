import { useCallback, useEffect, useRef, useState } from 'react';
import { usePlayback } from '@/app/providers/playback';
import { rememberGuestMilestone, sawGuestMilestone } from './guest-entry-memory';

const CLIP_LANGUAGES = new Set(['de', 'en', 'es']);

export function guestWelcomeClip(language: string | null | undefined): string | null {
  const code = language?.split('-')[0]?.toLowerCase();
  if (!code || !CLIP_LANGUAGES.has(code)) return null;
  return new URL(`${import.meta.env.BASE_URL}welcome/${code}.wav`, window.location.origin).href;
}

export function useGuestWelcome(
  sessionId: string,
  language: string | null,
  enabled: boolean,
  requestedAutomatically: boolean
) {
  const { playNow, playingId, completedIds, paused, dismiss } = usePlayback();
  const url = guestWelcomeClip(language);
  const id = `guest-welcome:${sessionId}`;
  const [mode, setMode] = useState<'initial' | 'requested' | 'dismissed'>('initial');
  const autoAttempted = useRef(false);
  const [automatic] = useState(
    () => requestedAutomatically && !sawGuestMilestone(sessionId, 'welcome')
  );
  const awaiting = enabled && automatic && url !== null && mode === 'initial';

  const play = useCallback(() => {
    if (!enabled || url === null) return;
    setMode('requested');
    playNow(id, url, { manualRetry: true });
  }, [enabled, id, playNow, url]);

  useEffect(() => {
    if (!awaiting) return;
    const timer = window.setTimeout(() => {
      if (autoAttempted.current) return;
      autoAttempted.current = true;
      rememberGuestMilestone(sessionId, 'welcome');
      play();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [awaiting, play, sessionId]);

  const stop = useCallback(() => {
    setMode('dismissed');
    dismiss(id);
  }, [dismiss, id]);

  useEffect(() => {
    if (!enabled) dismiss(id);
  }, [dismiss, enabled, id]);

  const playing = playingId === id && !paused;
  const unavailable = url === null;
  const blocked = mode === 'requested' && !playing && !completedIds.has(id);
  return {
    playing,
    awaiting,
    showTranscript: playing || blocked || unavailable,
    unavailable,
    play,
    stop,
  };
}
