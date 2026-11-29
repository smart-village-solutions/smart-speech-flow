import { useId } from 'react';
import { ArrowRight } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useBrand } from '@/app/providers/brand';
import { guestWelcomeClip } from '@/features/conversation/useGuestWelcome';
import { useFeedback } from '@/app/providers/feedback';
import { guestOrigin } from '@/domain/feedback/feedbackOrigin';
import { AppError } from '@/core/http/AppError';
import { AppHeader } from '@/ui/patterns/AppHeader';
import { FlagAvatar } from '@/ui/patterns/FlagAvatar';
import { ScreenShell } from '@/ui/patterns/ScreenShell';
import { Button } from '@/ui/primitives/Button';
import { SiteLegalLinks } from '@/features/content/SiteLegalLinks';
import { ConsentProse } from './ConsentProse';
import { ConsentSkeleton } from './ConsentSkeleton';
import { useConsentScreen } from './useConsentScreen';

export function ConsentScreen() {
  const { t } = useTranslation();
  const { openFeedback } = useFeedback();
  const { sessionId, language, ready, legalInformation, start, goBack, goHome } =
    useConsentScreen();

  const { brand } = useBrand();
  const audioNoticeId = useId();
  const hasWelcome = brand === 'ssf' && guestWelcomeClip(language?.code) !== null;

  return (
    <ScreenShell guestRelief>
      <AppHeader
        onBack={goBack}
        onHome={goHome}
        onFeedback={() => openFeedback(guestOrigin(sessionId))}
      />

      <div className="flex-1 overflow-y-auto px-5 pb-12 pt-content-top">
        <div className="mx-auto max-w-app">
          {language && (
            <div className="mb-8 mt-6 flex justify-center">
              <FlagAvatar language={language} iconUrl={language.iconUrl} size="lg" />
            </div>
          )}

          {ready ? (
            <>
              <ConsentProse />

              <Button
                className="ssf-relief-action mt-10 bg-accent text-accent-on"
                aria-describedby={hasWelcome ? audioNoticeId : undefined}
                disabled={start.isPending}
                onClick={() => start.mutate()}
              >
                {t('consent.getStarted')}
                <ArrowRight size={16} strokeWidth={2.5} />
              </Button>

              {hasWelcome && (
                <p id={audioNoticeId} className="mt-3 text-note text-fg-muted">
                  {t('guestGuide.audioNotice')}
                </p>
              )}

              {start.isError && (
                <p role="alert" className="mt-4 text-center text-note text-fg-muted">
                  {t(
                    start.error instanceof AppError ? start.error.userMessageKey : 'errors.unknown'
                  )}
                </p>
              )}
            </>
          ) : (
            <ConsentSkeleton label={t('consent.loading')} />
          )}
        </div>
      </div>
      <SiteLegalLinks information={legalInformation} className="px-5 pt-4 pb-legal-end" />
    </ScreenShell>
  );
}
