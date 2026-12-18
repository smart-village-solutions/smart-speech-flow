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
  const { recorder, isRecording, state } = screen;
  const starting = recorder.phase === 'starting';
  const stopping = recorder.phase === 'stopping';
  const recordingPanel = (isRecording || stopping) && screen.flight === null;
  const countdown = Math.max(1, Math.ceil(RECORDING_SECONDS - recorder.elapsedSeconds));
  const showCountdown = isRecording && !state.ended && countdown <= COUNTDOWN_SECONDS;
  const number = new Intl.NumberFormat(i18n.language);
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
          <RecordingStatus
            screen={screen}
            recordingPanel={recordingPanel}
            starting={starting}
            phaseStatus={phaseStatus}
            secondsLeft={showCountdown ? undefined : number.format(countdown)}
          />
        )}
        <div className="guest-recording-actions">
          {screen.customerLanguage !== 'so' && (
            <MicrophoneAction screen={screen} pulse={pulse} onMic={onMic} />
          )}
          <KeyboardAction screen={screen} onKeyboard={onKeyboard} />
        </div>
      </div>
    </>
  );
}

function RecordingStatus({
  screen,
  recordingPanel,
  starting,
  phaseStatus,
  secondsLeft,
}: Readonly<{
  screen: ConversationScreenState;
  recordingPanel: boolean;
  starting: boolean;
  phaseStatus: string;
  secondsLeft?: string;
}>) {
  const { t } = useTranslation();
  const { isRecording, recorder } = screen;
  return (
    <div ref={recordingPanel ? screen.sourceRef : undefined} className="pb-4">
      <div className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1">
        <p className="flex items-center gap-2 font-semibold" aria-hidden="true">
          {isRecording && <span className="size-2.5 rounded-full bg-accent" aria-hidden="true" />}
          {phaseStatus}
        </p>
        {isRecording && secondsLeft !== undefined && (
          <span aria-hidden="true" className="text-note text-fg-muted">
            {secondsLeft} {t('guestGuide.secondsLeft')}
          </span>
        )}
      </div>
      {starting && <p className="mt-1 text-note text-fg-muted">{t('guestGuide.permission')}</p>}
      {recordingPanel && (
        <div className="guest-recording-meter mt-2" aria-hidden="true">
          <Waveform
            activeBars={recorder.levels.length}
            barColorClass="bg-fg-strong"
            heights={recorder.levels}
          />
        </div>
      )}
      {isRecording && recorder.speechPause && secondsLeft !== undefined && (
        <p className="mt-2 flex items-center gap-2 text-note text-fg-muted">
          {t('guestGuide.pauseHint')}
        </p>
      )}
    </div>
  );
}

function MicrophoneAction({
  screen,
  pulse,
  onMic,
}: Readonly<{ screen: ConversationScreenState; pulse: boolean; onMic: () => void }>) {
  const { t } = useTranslation();
  const { canCompose, isRecording, isTyping, recorder, state } = screen;
  const transitioning = recorder.phase === 'starting' || recorder.phase === 'stopping';
  const blocked = !canCompose || isTyping || transitioning;
  const micDenied = state.errorKey === 'conversation.micDenied';
  let label = micDenied ? t('conversation.retry') : t('guestGuide.start');
  if (transitioning) label = t('guestGuide.wait');
  if (isRecording) label = t('guestGuide.stopSend');

  return (
    <button
      type="button"
      className={cn(
        'ssf-relief-control guest-recording-action',
        (isRecording || !micDenied) && 'guest-recording-primary ssf-relief-accent',
        pulse && 'guest-recording-pulse'
      )}
      disabled={state.ended || (!isRecording && blocked)}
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
      {label}
    </button>
  );
}

function KeyboardAction({
  screen,
  onKeyboard,
}: Readonly<{ screen: ConversationScreenState; onKeyboard: () => void }>) {
  const { t } = useTranslation();
  const { canCompose, hasDraft, isRecording, isTyping, recorder, state } = screen;
  const micUnavailable = !isRecording && state.errorKey === 'conversation.micDenied';
  const disabled = state.ended || recorder.phase === 'stopping' || !canCompose;
  let label = t('guestGuide.write');
  if (isTyping) label = t('conversation.sendText');
  if (isRecording) label = t('guestGuide.discard');
  const Icon = isRecording ? Trash2 : isTyping ? SendHorizontal : Keyboard;

  return (
    <button
      type="button"
      className={cn(
        'ssf-relief-control guest-recording-action',
        (micUnavailable || isTyping) && 'guest-recording-primary ssf-relief-accent'
      )}
      disabled={disabled || (isTyping && !hasDraft)}
      onClick={isRecording ? screen.discardRecording : onKeyboard}
    >
      <Icon aria-hidden="true" size={isTyping && !isRecording ? 22 : 21} />
      {label}
    </button>
  );
}
