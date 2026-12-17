import { Info, Play, Square, Volume2 } from 'lucide-react';
import { useId } from 'react';
import { useTranslation } from 'react-i18next';
import type { useGuestGuidance } from './useGuestGuidance';
import type { useGuestWelcome } from './useGuestWelcome';

export function GuestConversationEntry({
  welcome,
}: Readonly<{ welcome: ReturnType<typeof useGuestWelcome> }>) {
  const { t } = useTranslation();
  if (welcome.awaiting) return null;

  const play = (
    <button
      type="button"
      onClick={welcome.playing ? welcome.stop : welcome.play}
      className="guest-guide-button ssf-relief-secondary"
    >
      {welcome.playing ? (
        <Square aria-hidden="true" size={17} />
      ) : (
        <Play aria-hidden="true" size={17} />
      )}
      {t(welcome.playing ? 'guestGuide.stopWelcome' : 'guestGuide.listen')}
    </button>
  );

  if (!welcome.showTranscript) {
    return (
      <div className="px-4 pb-3 text-center">
        <h1 className="mb-3 text-title font-semibold">{t('guestGuide.begin')}</h1>
        {play}
      </div>
    );
  }

  return (
    <section
      className="guest-floating-card guest-welcome-card mx-auto"
      aria-label={t('guestGuide.interpreter')}
    >
      <h1 className="flex items-center gap-2 guest-floating-title font-semibold">
        <Volume2 aria-hidden="true" size={22} />
        {t('guestGuide.interpreter')}
      </h1>
      <p className="mt-2 whitespace-pre-line">{t(welcome.textKey)}</p>
      {!welcome.unavailable && (
        <div className="mt-3 space-y-2">
          <p className="text-note text-fg-muted" role="status">
            {t(welcome.playing ? 'guestGuide.welcomePlaying' : 'guestGuide.welcomeBlocked')}
          </p>
          {play}
        </div>
      )}
    </section>
  );
}

export function GuestEntryGuidance({
  guidance,
  bottom,
}: Readonly<{ guidance: ReturnType<typeof useGuestGuidance>; bottom: string }>) {
  const { t } = useTranslation();
  const helpId = useId();

  if (!guidance.showHint) return null;

  return (
    <aside
      aria-label={t('guestGuide.help')}
      className="guest-floating-card guest-entry-guidance"
      style={{
        bottom: `calc(${bottom} + var(--guest-control-height) + var(--guest-control-inset) + 44px)`,
      }}
    >
      <div
        id={helpId}
        className="guest-guide-expansion"
        data-open={guidance.helpOpen}
        inert={!guidance.helpOpen}
        aria-hidden={!guidance.helpOpen}
      >
        <div className="min-h-0 overflow-hidden">
          <h2 className="guest-floating-title font-semibold">{t('guestGuide.interpreter')}</h2>
          <ol className="my-3 list-decimal space-y-1 ps-5">
            <li>{t('guestGuide.stepStart')}</li>
            <li>{t('guestGuide.stepSpeak')}</li>
            <li>{t('guestGuide.stepSend')}</li>
          </ol>
          <p className="mb-4 border-b border-border-card pb-4 text-note text-fg-muted">
            {t('guestGuide.translation')}
          </p>
        </div>
      </div>
      <div className="flex items-start gap-2 text-note text-fg-muted">
        <Info size={17} className="mt-0.5 shrink-0 text-fg-link" aria-hidden="true" />
        <p>{t('guestGuide.startHint')}</p>
      </div>
      {guidance.showHelp && (
        <div className="guest-guide-reveal">
          <button
            className="guest-guide-button ssf-relief-secondary mt-3"
            type="button"
            aria-expanded={guidance.helpOpen}
            aria-controls={helpId}
            onClick={() => guidance.setHelpOpen(!guidance.helpOpen)}
          >
            {t(guidance.helpOpen ? 'guestGuide.closeHelp' : 'guestGuide.help')}
          </button>
        </div>
      )}
    </aside>
  );
}
