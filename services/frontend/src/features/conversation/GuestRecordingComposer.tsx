import { Keyboard, Mic, SendHorizontal, Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { RECORDING_SECONDS } from '@/core/audio/waveform';
import { cn } from '@/lib/cn';
import { Waveform } from '@/ui/patterns/Waveform';
import type { ConversationScreenState } from './useConversationScreen';
import './guest-recording.css';

const COUNTDOWN_SECONDS = 3;

export function GuestRecordingComposer({
  screen,
  pulse,
  onMic,
  onKeyboard,
}: Readonly<{
  screen: ConversationScreenState;
  pulse: boolean;
  onMic: () => void;
  onKeyboard: () => void;
}>) {
  const { t, i18n } = useTranslation();
  const { recorder, isRecording, isTyping, canCompose, hasDraft, state } = screen;
  const starting = recorder.phase === 'starting';
  const stopping = recorder.phase === 'stopping';
  const recordingPanel = (isRecording || stopping) && screen.flight === null;
  const countdown = Math.max(1, Math.ceil(RECORDING_SECONDS - recorder.elapsedSeconds));
  const showCountdown = isRecording && !state.ended && countdown <= COUNTDOWN_SECONDS;
  const number = new Intl.NumberFormat(i18n.language);
  const startLabel =
    state.errorKey === 'conversation.micDenied' ? t('conversation.retry') : t('guestGuide.start');
  const micLabel = isRecording
    ? t('guestGuide.stopSend')
    : starting || stopping
      ? t('guestGuide.wait')
      : startLabel;
  const micUnavailable = !isRecording && state.errorKey === 'conversation.micDenied';

  const phaseStatus =
    recorder.phase === 'idle'
      ? ''
      : t(
          {
            starting: 'guestGuide.activating',
            recording: 'guestGuide.active',
            stopping: 'guestGuide.sending',
          }[recorder.phase]
        );

  return (
    <>
      <p aria-live="polite" aria-atomic="true" className="sr-only">
        {showCountdown ? t('guestGuide.countdownAnnouncement') : phaseStatus}
      </p>
      {showCountdown && (
        <div className="guest-recording-countdown">
          <div aria-hidden="true">
            <div className="guest-countdown-number">{number.format(countdown)}</div>
            <p className="guest-countdown-label">
              {t(countdown === 1 ? 'guestGuide.countdownLabelSingle' : 'guestGuide.countdownLabel')}
            </p>
            <p className="mt-2">{t('guestGuide.finishSentence')}</p>
          </div>
        </div>
      )}
      <div
        data-dismiss-keep=""
        data-guest-controls=""
        className="guest-recording-composer"
        style={{ bottom: `calc(${screen.bottom} - var(--guest-control-inset))` }}
      >
        {(starting || recordingPanel) && (
          <div ref={recordingPanel ? screen.sourceRef : undefined} className="pb-4">
            <div className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1">
              <p className="flex items-center gap-2 font-semibold" aria-hidden="true">
                {isRecording && (
                  <span className="size-2.5 rounded-full bg-accent" aria-hidden="true" />
                )}
                {phaseStatus}
              </p>
              {isRecording && !showCountdown && (
                <span aria-hidden="true" className="text-note text-fg-muted">
                  {number.format(countdown)} {t('guestGuide.secondsLeft')}
                </span>
              )}
            </div>
            {starting && (
              <p className="mt-1 text-note text-fg-muted">{t('guestGuide.permission')}</p>
            )}
            {recordingPanel && (
              <div className="guest-recording-meter mt-2" aria-hidden="true">
                <Waveform
                  activeBars={recorder.levels.length}
                  barColorClass="bg-fg-strong"
                  heights={recorder.levels}
                />
              </div>
            )}
            {isRecording && recorder.speechPause && !showCountdown && (
              <p className="mt-2 flex items-center gap-2 text-note text-fg-muted">
                {t('guestGuide.pauseHint')}
              </p>
            )}
          </div>
        )}
        <div className="guest-recording-actions">
          <button
            type="button"
            className={cn(
              'ssf-relief-control guest-recording-action',
              !micUnavailable && 'guest-recording-primary ssf-relief-accent',
              pulse && 'guest-recording-pulse'
            )}
            disabled={
              state.ended || (!isRecording && (!canCompose || isTyping || starting || stopping))
            }
            onKeyDown={(event) => {
              if (event.repeat && (event.key === 'Enter' || event.key === ' ')) {
                event.preventDefault();
              }
            }}
            onClick={onMic}
          >
            {isRecording ? (
              <SendHorizontal aria-hidden="true" size={22} />
            ) : (
              <Mic aria-hidden="true" size={22} />
            )}
            {micLabel}
          </button>
          <button
            type="button"
            className={cn(
              'ssf-relief-control guest-recording-action',
              (micUnavailable || isTyping) && 'guest-recording-primary ssf-relief-accent'
            )}
            disabled={
              state.ended || stopping || (isTyping ? !hasDraft || !canCompose : !canCompose)
            }
            onClick={isRecording ? screen.discardRecording : onKeyboard}
          >
            {isRecording ? (
              <Trash2 aria-hidden="true" size={21} />
            ) : isTyping ? (
              <SendHorizontal aria-hidden="true" size={22} />
            ) : (
              <Keyboard aria-hidden="true" size={22} />
            )}
            {t(
              isRecording
                ? 'guestGuide.discard'
                : isTyping
                  ? 'conversation.sendText'
                  : 'guestGuide.write'
            )}
          </button>
        </div>
      </div>
    </>
  );
}
