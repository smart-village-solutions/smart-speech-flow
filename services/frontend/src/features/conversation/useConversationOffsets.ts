import { useRef } from 'react';
import { useElementHeight } from '@/ui/hooks/useElementHeight';
import { conversationOffsets } from './conversationOffsets';
import { useKeyboardOffset } from './useKeyboardOffset';

/** The keyboard offset, the measured legal row and the bottom-row positions they give. */
export function useConversationOffsets() {
  const keyboardOffset = useKeyboardOffset();
  const legalRef = useRef<HTMLDivElement | null>(null);
  const legalHeight = useElementHeight(legalRef);

  // Reserve the bottom row for the conversation and feedback actions.
  const composerLift = 'var(--spacing-composer-lift)';

  return {
    keyboardOffset,
    composerLift,
    legalRef,
    ...conversationOffsets({ keyboardOffset, composerLift, legalHeight }),
  };
}
