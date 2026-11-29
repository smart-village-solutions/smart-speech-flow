type Milestone = 'welcome' | 'entry' | 'firstVoice';

export function sawGuestMilestone(sessionId: string, milestone: Milestone): boolean {
  try {
    return sessionStorage.getItem(`ssf.guest-guide.${sessionId}.${milestone}`) === '1';
  } catch {
    return false;
  }
}

export function rememberGuestMilestone(sessionId: string, milestone: Milestone): void {
  try {
    sessionStorage.setItem(`ssf.guest-guide.${sessionId}.${milestone}`, '1');
  } catch {
    // Storage can be disabled. The open screen still remembers the visitor's actions.
  }
}
