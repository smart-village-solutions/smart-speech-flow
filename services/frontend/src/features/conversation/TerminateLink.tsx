import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useServices } from '@/app/providers/services';
import { isSessionGone } from '@/core/http/AppError';
import type { ClientRole } from '@/core/roles';
import type { ConversationEndCopy } from '@/domain/content/content.types';
import { ADMIN_SESSIONS_KEY } from '@/features/admin/useAdminSessions';
import { ConfirmDialog } from '@/ui/patterns/ConfirmDialog';

interface TerminateLinkProps {
  sessionId: string;
  role: ClientRole;
  copy?: ConversationEndCopy | null;
  recordingStatus?: string;
  feedbackAvailable?: boolean;
  onTerminated: () => void;
}

export function TerminateLink({
  sessionId,
  role,
  copy,
  recordingStatus,
  feedbackAvailable = true,
  onTerminated,
}: Readonly<TerminateLinkProps>) {
  const { t } = useTranslation();
  const { admin, session } = useServices();
  const queryClient = useQueryClient();
  const [confirming, setConfirming] = useState(false);

  const complete = () => {
    if (role === 'admin') void queryClient.invalidateQueries({ queryKey: ADMIN_SESSIONS_KEY });
    setConfirming(false);
    onTerminated();
  };
  const terminate = useMutation({
    mutationFn: async () => {
      if (role === 'admin') await admin.terminateSession(sessionId);
      else await session.terminateAsGuest(sessionId);
    },
    onSuccess: complete,
    onError: (error) => {
      // The other participant may have ended the session before this request arrived.
      if (isSessionGone(error)) complete();
    },
  });

  const fallback = `${t('conversation.end.body', { id: sessionId })} ${t('conversation.newConversationAfterEnd')}`;
  return (
    <>
      <button
        type="button"
        onClick={() => {
          terminate.reset();
          setConfirming(true);
        }}
        className="text-label text-fg-link underline underline-offset-2 transition-colors duration-150 hover:text-fg-strong"
      >
        {t('conversation.end.label')}
      </button>
      <ConfirmDialog
        open={confirming}
        title={t('conversation.end.title')}
        body={copy?.endConfirmation ?? fallback}
        details={
          <>
            {recordingStatus && <p className="mt-2 text-note text-fg-status-alert">{recordingStatus}</p>}
            {feedbackAvailable && (
              <p className="mt-2 text-note text-fg-muted">
                {copy?.endFeedbackInvitation ?? t('conversation.feedbackAfterEnd')}
              </p>
            )}
          </>
        }
        confirmLabel={t('conversation.end.confirm')}
        cancelLabel={t('conversation.end.cancel')}
        error={terminate.isError ? t('conversation.end.failed') : null}
        pending={terminate.isPending}
        onConfirm={() => terminate.mutate()}
        onCancel={() => setConfirming(false)}
      />
    </>
  );
}
