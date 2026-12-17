import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useFeedback } from '@/app/providers/feedback';
import { guestOrigin } from '@/domain/feedback/feedbackOrigin';
import { useServices } from '@/app/providers/services';

const MAX_TIMEOUT_MS = 2 ** 31 - 1;

/** A successful fresh content read after termination proves the feedback window is still open. */
function useGuestEndFeedback(sessionId: string, language: string | null, ended: boolean) {
  const { content } = useServices();
  const { data, isSuccess } = useQuery({
    queryKey: ['guest-end-feedback', sessionId, language],
    queryFn: () => content.getGuest(sessionId, language ?? '', { fresh: true }),
    enabled: ended && language !== null,
    retry: false,
  });
  const deadline = data?.feedbackAvailableUntil;
  const [expired, setExpired] = useState<string>();

  useEffect(() => {
    if (!deadline) return;
    let timer: ReturnType<typeof setTimeout>;
    const checkDeadline = () => {
      const remaining = Date.parse(deadline) - Date.now();
      if (remaining <= 0) setExpired(deadline);
      else timer = setTimeout(checkDeadline, Math.min(remaining, MAX_TIMEOUT_MS));
    };
    timer = setTimeout(checkDeadline, 0);
    return () => clearTimeout(timer);
  }, [deadline]);

  return (
    ended && isSuccess && data.feedbackAvailableAfterEnd !== false && (!deadline || expired !== deadline)
  );
}

export function useGuestFeedback(sessionId: string, language: string | null, ended: boolean) {
  const { openFeedback } = useFeedback();
  const feedbackAvailable = useGuestEndFeedback(sessionId, language, ended);
  const open = () => openFeedback(guestOrigin(sessionId));
  return {
    fromHeader: !ended || feedbackAvailable ? open : undefined,
    afterEnd: feedbackAvailable ? open : undefined,
  };
}
