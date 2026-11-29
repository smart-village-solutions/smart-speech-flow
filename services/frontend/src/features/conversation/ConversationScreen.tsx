import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { useBrand } from '@/app/providers/brand';
import { useFeedback } from '@/app/providers/feedback';
import { guestOrigin } from '@/domain/feedback/feedbackOrigin';
import { useGuestContent } from '@/features/content/useGuestContent';
import { GuestRecording } from '@/features/recording/GuestRecording';
import { useRecordingBand } from '@/features/recording/useRecordingBand';
import { AppHeader } from '@/ui/patterns/AppHeader';
import { GuestConversationEntry, GuestEntryGuidance } from './GuestEntryGuidance';
import { GuestRecordingComposer } from './GuestRecordingComposer';
import { useGuestGuidance } from './useGuestGuidance';
import { useGuestWelcome } from './useGuestWelcome';
import { ConversationSurface } from './ConversationSurface';
import { useConversationScreen } from './useConversationScreen';

export function ConversationScreen() {
  const { sessionId } = useParams<{ sessionId: string }>();
  return <GuestConversation key={sessionId} sessionId={sessionId as string} />;
}

function GuestConversation({ sessionId }: Readonly<{ sessionId: string }>) {
  const { openFeedback } = useFeedback();
  const navigate = useNavigate();
  const location = useLocation();
  const guided = useBrand().brand === 'ssf';
  const screen = useConversationScreen(sessionId, 'customer', guided);
  const atEntry =
    guided &&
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
  const guidance = useGuestGuidance(sessionId, atEntry, welcome.playing || welcome.awaiting);
  const takeTurn = (action: () => void) => {
    welcome.stop();
    guidance.dismiss();
    action();
  };
  const { recording, connection } = screen.state;
  const { content } = useGuestContent(sessionId, screen.customerLanguage ?? undefined);
  const band = useRecordingBand('customer', recording, connection, false, content?.recordingStatus);

  return (
    <ConversationSurface
      screen={screen}
      information={content?.legalInformation}
      contentTop="var(--spacing-content-top)"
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
        guided ? (
          <>
            <GuestEntryGuidance guidance={guidance} bottom={screen.bottom} />
            <GuestRecordingComposer
              screen={screen}
              pulse={guidance.pulse}
              onMic={() => takeTurn(screen.toggleMic)}
              onKeyboard={() => takeTurn(screen.toggleKeyboard)}
            />
          </>
        ) : undefined
      }
      header={
        <AppHeader
          darkSurface={guided}
          onBack={() => void navigate(`/s/${sessionId}/language`)}
          onHome={() => void navigate('/')}
          onFeedback={() => openFeedback(guestOrigin(sessionId))}
        />
      }
    />
  );
}
