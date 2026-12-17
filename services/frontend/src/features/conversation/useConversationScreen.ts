import { useCallback, useEffect, useRef, useState, type RefObject } from 'react';
import { usePlayback } from '@/app/providers/playback';
import type { ClientRole } from '@/core/roles';
import { useAudioRecorder } from '@/core/audio/useAudioRecorder';
import type { ChatMessage } from '@/domain/message/message.types';
import { rememberGuestMilestone, sawGuestMilestone } from './guest-entry-memory';
import { hasConversationStatus } from './conversation.status';
import { useComposer } from './useComposer';
import { useConversation } from './useConversation';
import { useConversationOffsets } from './useConversationOffsets';
import { useConversationPlayback } from './useConversationPlayback';
import { useLatestRef } from './useLatestRef';
import { useSendFlight } from './useSendFlight';
import { useSessionLanguages } from './useSessionLanguages';

/** Keeps the newest message in view as the stack grows. */
function useScrollToLatest(ref: RefObject<HTMLDivElement | null>, messages: ChatMessage[]): void {
  useEffect(() => {
    if (messages.length === 0) return;
    ref.current?.scrollTo({ top: ref.current.scrollHeight });
  }, [ref, messages]);
}

/**
 * Everything the conversation screen needs to be wired up, so the screen itself
 * is only markup. This is the one place where the session, the socket, the
 * recorder, the player and the send flight meet; holding that in the component
 * made it the largest file in the feature.
 */
export function useConversationScreen(sessionId: string, role: ClientRole, guided = false) {
  const [firstVoice, setFirstVoice] = useState(
    () => guided && !sawGuestMilestone(sessionId, 'firstVoice')
  );
  const playback = usePlayback();
  const languages = useSessionLanguages(sessionId, role);
  const chatRef = useRef<HTMLDivElement | null>(null);
  const composerRef = useRef<HTMLTextAreaElement | null>(null);

  const { state, dispatch, end, sendText, sendAudio, retryLast } = useConversation(
    sessionId,
    languages,
    { role, onPeerAudio: playback.enqueue }
  );

  const { flight, sourceRef, launch } = useSendFlight(chatRef);

  const offsets = useConversationOffsets();
  const { bottom } = offsets;
  // The recorder callback runs outside render, so the offset it launches from
  // is mirrored into a ref after each commit.
  const bottomRef = useLatestRef(bottom);

  const finishFirstVoice = () => {
    if (!guided) return;
    rememberGuestMilestone(sessionId, 'firstVoice');
    setFirstVoice(false);
  };

  const recorder = useAudioRecorder({
    detectPause: firstVoice,
    onComplete: (wav) => {
      finishFirstVoice();
      launch('recording', bottomRef.current);
      void sendAudio(wav);
    },
    // Not a failed send: nothing left the device, so there is nothing to repeat.
    onError: () => {
      playback.release();
      dispatch({ type: 'error/raised', errorKey: 'conversation.micDenied' });
    },
  });

  // Playback is held before the microphone is asked for, not once it is open:
  // a clip still sounding keeps the iOS audio session in playback, which can
  // stop WebKit switching to play-and-record for the recording.
  const startRecording = recorder.start;
  const { hold, release } = playback;
  const holdThenRecord = useCallback(() => {
    hold();
    return startRecording();
  }, [hold, startRecording]);

  const discard = recorder.discard;
  const discardRecording = () => {
    if (recorder.speechPause) finishFirstVoice();
    discard();
    release();
  };
  useEffect(() => {
    if (state.ended && recorder.phase !== 'idle') {
      discard();
      release();
    }
  }, [discard, recorder.phase, release, state.ended]);

  const isTyping = state.composer === 'typing';
  const isRecording = recorder.phase === 'recording';

  useScrollToLatest(chatRef, state.messages);
  useConversationPlayback(isRecording, playback);

  const composer = useComposer({
    sending: state.sending,
    ended: state.ended,
    isTyping,
    isRecording,
    recorder: { ...recorder, start: holdThenRecord, discard: discardRecording },
    composerRef,
    bottom,
    dispatch,
    launch,
    sendText,
  });

  return {
    ...composer,
    state,
    dispatch,
    end,
    recorder,
    discardRecording,
    retryLast,
    flight,
    chatRef,
    composerRef,
    sourceRef,
    ...offsets,
    isTyping,
    isRecording,
    // The pill floats over the top of the stack, so the stack keeps clear of it.
    showsStatus: hasConversationStatus(state),
    // The admin's status overlay names the customer's language.
    customerLanguage: languages.customerLanguage,
  };
}

export type ConversationScreenState = ReturnType<typeof useConversationScreen>;
