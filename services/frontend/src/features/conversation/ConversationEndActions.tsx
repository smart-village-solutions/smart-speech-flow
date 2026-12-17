import { useTranslation } from 'react-i18next';
import type { ClientRole } from '@/core/roles';
import type { ConversationEndCopy } from '@/domain/content/content.types';
import type { BandView } from '@/features/recording/recording-band-state';
import { TerminateLink } from './TerminateLink';

interface ConversationEndActionsProps {
  sessionId: string;
  role: ClientRole;
  ended: boolean;
  canEnd?: boolean;
  copy?: ConversationEndCopy | null;
  recording?: BandView | null;
  inviteFeedback?: boolean;
  onEnd: () => void;
  onFeedback?: () => void;
  onLeave?: () => void;
}

export function ConversationEndActions({
  sessionId,
  role,
  ended,
  canEnd = true,
  copy,
  recording,
  inviteFeedback = role === 'admin',
  onEnd,
  onFeedback,
  onLeave,
}: Readonly<ConversationEndActionsProps>) {
  const { t } = useTranslation();
  if (ended) {
    return (
      <div className="flex flex-wrap justify-center gap-x-4 gap-y-1 px-4 text-label text-fg-link underline-offset-2 [&_button]:underline [&_button:hover]:text-fg-strong">
        {onFeedback && <button type="button" onClick={onFeedback}>{t('feedback.title')}</button>}
        {onLeave && <button type="button" onClick={onLeave}>{t('admin.session.backToDashboard')}</button>}
      </div>
    );
  }
  if (!canEnd) return null;
  const recordingStatus = recording?.variant === 'live'
    ? recording.labelText ?? t(recording.labelKey)
    : undefined;
  return (
    <TerminateLink
      sessionId={sessionId}
      role={role}
      copy={copy}
      recordingStatus={recordingStatus}
      feedbackAvailable={inviteFeedback}
      onTerminated={onEnd}
    />
  );
}
