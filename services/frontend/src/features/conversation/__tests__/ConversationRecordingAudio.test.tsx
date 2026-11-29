import { act, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { Route, Routes } from 'react-router-dom';
import { renderWithProviders } from '@/test/renderWithProviders';
import { createRealtimeWire } from '@/test/realtimeWire';
import { createFakeAudioPlayer } from '@/test/fakeAudioPlayer';
import { ConversationScreen } from '@/features/conversation/ConversationScreen';

interface RecorderConfig {
  maxDurationMs?: number;
  onDataAvailable: (blob: Blob) => void;
  onError: (error: Error) => void;
}

const mocks = vi.hoisted(() => ({
  startRecording: vi.fn(),
  stopRecording: vi.fn(),
  capturedConfig: null as RecorderConfig | null,
}));

vi.mock('@/utils/AudioRecorderWithWAVConversion', () => ({
  AudioRecorderWithWAVConversion: class {
    startRecording = mocks.startRecording;
    stopRecording = mocks.stopRecording;
    discardRecording = vi.fn();
    getStream = () => null;

    constructor(config: RecorderConfig) {
      mocks.capturedConfig = config;
    }
  },
}));

const peerAudioEvent = {
  role: 'receiver_message',
  message_id: 'm9',
  text: 'Guten Tag',
  source_lang: 'de',
  target_lang: 'en',
  audio_url: '/api/customer/session/A1B2C3D4/audio/m9/translated.wav',
  timestamp: '2026-08-24T10:00:00+00:00',
};

function setup() {
  const player = createFakeAudioPlayer();
  const wire = createRealtimeWire();
  const sendAudio = vi.fn().mockReturnValue(new Promise(() => undefined));

  renderWithProviders(
    <Routes>
      <Route path="/s/:sessionId/live" element={<ConversationScreen />} />
    </Routes>,
    {
      route: '/s/A1B2C3D4/live',
      player: player.port,
      services: {
        message: {
          getHistory: vi.fn().mockResolvedValue([]),
          sendText: vi.fn(),
          sendAudio,
          resolveAudioUrl: (url: string) => url,
        },
        createRealtime: () => wire.transport,
      },
    }
  );

  return { player, wire, sendAudio };
}

/** Ends the recording the way the recorder does: hand over the audio. */
async function finishRecording() {
  await act(async () => {
    mocks.capturedConfig?.onDataAvailable(new Blob(['wav']));
  });
}

describe('ConversationScreen audio while recording', () => {
  beforeEach(() => {
    mocks.capturedConfig = null;
    mocks.startRecording.mockResolvedValue(undefined);
  });

  // The recorder hands over its audio after the stop, which can come after the
  // session ended; nothing may leave the device for an ended session.
  it('does not upload a recording handed over after the conversation ended', async () => {
    const { wire, sendAudio } = setup();

    await userEvent.click(await screen.findByRole('button', { name: 'Start recording' }));
    await wire.receive({ role: 'session_terminated', type: 'session_terminated' });
    await finishRecording();

    expect(sendAudio).not.toHaveBeenCalled();
  });

  it('keeps an arriving message silent while the microphone is open', async () => {
    const { player, wire } = setup();

    await userEvent.click(await screen.findByRole('button', { name: 'Start recording' }));
    await wire.receive(peerAudioEvent);

    expect(player.played).toEqual([]);
  });

  it('plays what arrived once the recording is handed over', async () => {
    const { player, wire } = setup();

    await userEvent.click(await screen.findByRole('button', { name: 'Start recording' }));
    await wire.receive(peerAudioEvent);
    await finishRecording();

    expect(player.played).toEqual([
      '/api/customer/session/A1B2C3D4/audio/m9/translated.wav',
    ]);
  });

  // iOS lets a page that is sounding speech hold the audio session for
  // playback; the microphone has to be asked for after that is let go.
  it('silences a playing clip before the microphone is asked for', async () => {
    const { player, wire } = setup();
    let stoppedBeforeMicrophone: boolean | null = null;
    mocks.startRecording.mockImplementation(async () => {
      stoppedBeforeMicrophone = player.stop.mock.calls.length > 0;
    });

    await screen.findByRole('button', { name: 'Start recording' });
    await wire.receive(peerAudioEvent);
    await player.started();
    player.stop.mockClear();

    await userEvent.click(screen.getByRole('button', { name: 'Start recording' }));

    expect(stoppedBeforeMicrophone).toBe(true);
  });

  it('carries on playing when the microphone is refused', async () => {
    const { player, wire } = setup();
    mocks.startRecording.mockImplementation(async () => {
      mocks.capturedConfig?.onError(new Error('NotAllowedError'));
    });

    await userEvent.click(await screen.findByRole('button', { name: 'Start recording' }));
    await wire.receive(peerAudioEvent);

    expect(player.played).toEqual([
      '/api/customer/session/A1B2C3D4/audio/m9/translated.wav',
    ]);
  });

  it('silences a clip already playing when recording starts, and replays it after', async () => {
    const { player, wire } = setup();

    await screen.findByRole('button', { name: 'Start recording' });
    await wire.receive(peerAudioEvent);
    await player.started();
    await player.progress(0.5);

    await userEvent.click(screen.getByRole('button', { name: 'Start recording' }));

    expect(player.stop).toHaveBeenCalled();

    await finishRecording();

    expect(player.played).toEqual([
      '/api/customer/session/A1B2C3D4/audio/m9/translated.wav',
      '/api/customer/session/A1B2C3D4/audio/m9/translated.wav',
    ]);
  });

  it('resumes playback when the microphone is refused', async () => {
    const { player, wire } = setup();

    await userEvent.click(await screen.findByRole('button', { name: 'Start recording' }));
    await wire.receive(peerAudioEvent);

    await act(async () => {
      mocks.capturedConfig?.onError(new Error('denied'));
    });

    expect(player.played).toEqual([
      '/api/customer/session/A1B2C3D4/audio/m9/translated.wav',
    ]);
  });
});
