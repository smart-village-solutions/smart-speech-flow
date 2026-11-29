import { useCallback, useEffect, useState } from 'react';
import { rememberGuestMilestone, sawGuestMilestone } from './guest-entry-memory';

export function useGuestGuidance(sessionId: string, available: boolean, paused: boolean) {
  const [dismissed, setDismissed] = useState(() => sawGuestMilestone(sessionId, 'entry'));
  const [level, setLevel] = useState(0);
  const [helpOpen, setHelpOpen] = useState(false);
  const active = available && !dismissed && !paused;

  useEffect(() => {
    if (!active) return;
    const hint = window.setTimeout(() => setLevel((level) => Math.max(level, 1)), 3_000);
    const help = window.setTimeout(() => setLevel(2), 6_000);
    return () => {
      window.clearTimeout(hint);
      window.clearTimeout(help);
    };
  }, [active]);

  const dismiss = useCallback(() => {
    rememberGuestMilestone(sessionId, 'entry');
    setDismissed(true);
    setHelpOpen(false);
  }, [sessionId]);

  return {
    pulse: active && level === 0,
    showHint: active && level >= 1,
    showHelp: active && level === 2,
    helpOpen: active && helpOpen,
    setHelpOpen,
    dismiss,
  };
}
