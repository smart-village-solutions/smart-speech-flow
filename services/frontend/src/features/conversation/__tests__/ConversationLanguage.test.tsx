import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { Route, Routes } from 'react-router-dom';
import { AppError } from '@/core/http/AppError';
import { renderWithProviders } from '@/test/renderWithProviders';
import { createRealtimeWire } from '@/test/realtimeWire';
import { createFakeAudioPlayer } from '@/test/fakeAudioPlayer';
import { server } from '@/test/setup';
import { ConversationScreen } from '@/features/conversation/ConversationScreen';
import { CATALOGUES } from '@/i18n';

const route = '/s/A1B2C3D4/live';

function tree() {
  return (
    <Routes>
      <Route path="/s/:sessionId/live" element={<ConversationScreen />} />
    </Routes>
  );
}

/** The session as the gateway reports it, in whichever language it holds now. */
function serveSession(language: { current: string }, reads: { count: number }) {
  server.use(
    http.get('*/api/customer/session/A1B2C3D4', () => {
      reads.count += 1;
      return HttpResponse.json({
        session_id: 'A1B2C3D4',
        status: 'active',
        customer_language: language.current,
        admin_connected: true,
        customer_connected: true,
        created_at: '2026-10-12T10:00:00+00:00',
      });
    })
  );
}

describe('the conversation follows the guest language', () => {
  it('plays the Kassel welcome and shows its transcript in the guest language', async () => {
    serveSession({ current: 'fr' }, { count: 0 });
    const player = createFakeAudioPlayer();
    const { guestGuide } = CATALOGUES.fr;

    renderWithProviders(tree(), { route, brand: 'kassel', player: player.port });

    await userEvent.click(await screen.findByRole('button', { name: guestGuide.listen }));
    await waitFor(() =>
      expect(player.played).toEqual([expect.stringMatching(/\/welcome\/kassel\/fr\.mp3$/)])
    );
    await player.started();

    const welcome = screen.getByRole('region', { name: guestGuide.interpreter });
    expect(welcome.querySelector('p')?.textContent).toBe(guestGuide.kasselWelcome);
    expect(screen.getByRole('button', { name: guestGuide.stopWelcome })).toBeVisible();
  });

  it('offers typed Somali messages and skips microphone guidance', async () => {
    serveSession({ current: 'so' }, { count: 0 });
    const player = createFakeAudioPlayer();
    const { conversation, guestGuide } = CATALOGUES.so;

    renderWithProviders(tree(), { route, brand: 'kassel', player: player.port });

    const welcome = await screen.findByRole('region', { name: guestGuide.interpreter });
    expect(welcome.querySelector('p')?.textContent).toBe(guestGuide.kasselWelcome);
    expect(screen.queryByRole('button', { name: guestGuide.start })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Start recording' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: guestGuide.write }));
    expect(await screen.findByPlaceholderText(conversation.placeholder)).toBeVisible();
    expect(player.played).toEqual([]);
  });

  it('re-reads the session when the gateway says the guest language changed', async () => {
    const language = { current: 'en' };
    const reads = { count: 0 };
    serveSession(language, reads);
    const wire = createRealtimeWire();

    renderWithProviders(tree(), {
      route,
      services: {
        message: {
          getHistory: vi.fn().mockResolvedValue([]),
          sendText: vi.fn(),
          sendAudio: vi.fn(),
          resolveAudioUrl: (url: string) => url,
        },
        createRealtime: () => wire.transport,
      },
    });
    await screen.findByRole('button', { name: 'Start recording' });
    expect(screen.getByRole('note')).toHaveTextContent(
      'Translation with artificial intelligence – errors are possible.'
    );
    await waitFor(() => expect(reads.count).toBe(1));

    language.current = 'tr';
    await wire.receive({
      role: 'customer_language_changed',
      type: 'customer_language_changed',
      customer_language: 'tr',
    });

    await waitFor(() => expect(reads.count).toBe(2));
    expect(await screen.findByText('Yapay zekâ ile çeviri – hatalar olabilir.')).toHaveRole('note');
  });

  it('retries a send refused for its language in the language the session holds now', async () => {
    const language = { current: 'en' };
    const reads = { count: 0 };
    serveSession(language, reads);
    const sendText = vi
      .fn()
      .mockImplementationOnce(() => {
        language.current = 'tr';
        return Promise.reject(new AppError('languageChanged', { status: 400 }));
      })
      .mockResolvedValueOnce({
        messageId: 'm2',
        originalText: 'hello',
        translatedText: 'merhaba',
        audioUrl: null,
      });

    renderWithProviders(tree(), {
      route,
      services: {
        message: {
          getHistory: vi.fn().mockResolvedValue([]),
          sendText,
          sendAudio: vi.fn(),
          resolveAudioUrl: (url: string) => url,
        },
      },
    });

    await userEvent.click(await screen.findByRole('button', { name: 'Write' }));
    await userEvent.type(screen.getByPlaceholderText('Type your message…'), 'hello');
    await userEvent.click(screen.getByRole('button', { name: 'Send text' }));
    // The refusal re-reads the session, which now holds Turkish; the screen follows it.
    await waitFor(() => expect(reads.count).toBe(2));

    await userEvent.click(await screen.findByRole('button', { name: 'Tekrar dene' }));

    await waitFor(() => expect(sendText).toHaveBeenCalledTimes(2));
    expect(sendText.mock.calls[0][1]).toMatchObject({ sourceLanguage: 'en' });
    expect(sendText.mock.calls[1][1]).toMatchObject({ sourceLanguage: 'tr' });
  });
});
