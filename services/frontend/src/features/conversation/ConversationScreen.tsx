import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { useGuestContent } from '@/features/content/useGuestContent';
import { GuestRecording } from '@/features/recording/GuestRecording';
import { useRecordingBand } from '@/features/recording/useRecordingBand';
import { AppHeader } from '@/ui/patterns/AppHeader';
import { GuestConversationEntry, GuestEntryGuidance } from './GuestEntryGuidance';
import { GuestRecordingComposer } from './GuestRecordingComposer';
import { useGuestGuidance } from './useGuestGuidance';
import { useGuestWelcome } from './useGuestWelcome';
import { ConversationSurface } from './ConversationSurface';
import { ConversationEndActions } from './ConversationEndActions';
import { useGuestFeedback } from './useGuestEndFeedback';
import { useConversationScreen } from './useConversationScreen';

export function ConversationScreen() {
  const { sessionId } = useParams<{ sessionId: string }>();
  return <GuestConversation key={sessionId} sessionId={sessionId as string} />;
}

function GuestConversation({ sessionId }: Readonly<{ sessionId: string }>) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const screen = useConversationScreen(sessionId, 'customer', true);
  const atEntry =
    !screen.state.ended &&
    !screen.isTyping &&
    screen.recorder.phase === 'idle' &&
    screen.state.messages.length === 0 &&
    screen.customerLanguage !== null;
  const welcome = useGuestWelcome(
    sessionId,
    screen.customerLanguage,
    atEntry,
    location.state?.guestWelcome === true
  );
  const guidance = useGuestGuidance(
    sessionId,
    atEntry && screen.customerLanguage !== 'so',
    welcome.playing || welcome.awaiting
  );
  const takeTurn = (action: () => void) => {
    welcome.stop();
    guidance.dismiss();
    action();
  };
  const { recording, connection } = screen.state;
  const { content } = useGuestContent(sessionId, screen.customerLanguage ?? undefined);
  const band = useRecordingBand('customer', recording, connection, false, content?.recordingStatus);
  const feedback = useGuestFeedback(sessionId, screen.customerLanguage, screen.state.ended);

  return (
    <ConversationSurface
      screen={screen}
      information={content?.legalInformation}
      contentTop="var(--spacing-content-top)"
      notice={t('conversation.aiTranslationNotice')}
      recording={
        <GuestRecording
          sessionId={sessionId as string}
          slice={recording}
          dispatch={screen.dispatch}
          band={band}
          language={screen.customerLanguage}
        />
      }
      recordingBand={band.view !== null}
      guestEntry={atEntry && <GuestConversationEntry welcome={welcome} />}
      guestControls={
        <>
          <GuestEntryGuidance guidance={guidance} bottom={screen.bottom} />
          <GuestRecordingComposer
            screen={screen}
            pulse={guidance.pulse}
            onMic={() => takeTurn(screen.toggleMic)}
            onKeyboard={() => takeTurn(screen.toggleKeyboard)}
          />
        </>
      }
      header={
        <AppHeader
          onBack={() => void navigate(`/s/${sessionId}/language`)}
          onHome={() => void navigate('/')}
          onFeedback={feedback.fromHeader}
        />
      }
      footer={
        <ConversationEndActions
          sessionId={sessionId}
          role="customer"
          ended={screen.state.ended}
          canEnd={screen.customerLanguage !== null}
          copy={content}
          recording={band.view}
          inviteFeedback={content?.feedbackAvailableAfterEnd}
          onEnd={screen.end}
          onFeedback={feedback.afterEnd}
        />
      }
    />
  );
}
