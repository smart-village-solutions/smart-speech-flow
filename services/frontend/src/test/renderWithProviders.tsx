import type { ReactElement, ReactNode } from 'react';
import { render, type RenderResult } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { I18nProvider } from '@/app/providers/I18nProvider';
import { LocaleProvider } from '@/app/providers/LocaleProvider';
import { useLocale } from '@/app/providers/locale';
import { ThemeProvider } from '@/app/providers/ThemeProvider';
import { type Theme } from '@/app/providers/theme';
import { BrandProvider } from '@/app/providers/BrandProvider';
import { FeedbackProvider } from '@/app/providers/FeedbackProvider';
import { PlaybackProvider } from '@/app/providers/PlaybackProvider';
import { ServicesProvider } from '@/app/providers/ServicesProvider';
import { createServices, type Services } from '@/app/providers/services';
import { createStaticBrandSource } from '@/domain/brand/StaticBrandSource';
import kasselProfile from '../../branding/kassel/installation.json';
import { readConfig } from '@/app/config/env';
import type { BrandId } from '@/app/config/env';
import type { AudioPlayerPort } from '@/core/audio/player.port';
import type { ClipLoader } from '@/core/audio/clips';
import { WAVE_HEIGHTS } from '@/core/audio/waveform';
import { toPublicContent } from '@/domain/content/content.mapper';
import { contentKeys } from '@/features/content/contentQuery';
import { installationBody } from './contentFixtures';
import { createFakeAudioOutput } from './fakeAudioOutput';
import { createFakeAudioPlayer } from './fakeAudioPlayer';
import { createFakeRealtimeTransport } from './fakeRealtimeTransport';

interface Options {
  route?: string;
  theme?: Theme;
  brand?: BrandId;
  locale?: string;
  /** Override individual services with fakes; the rest are the real ones. */
  services?: Partial<Services>;
  /** Drives playback assertions; jsdom implements no Web Audio at all. */
  player?: AudioPlayerPort;
  /** Supplies waveform shapes; jsdom implements no Web Audio at all. */
  clips?: ClipLoader;
  /**
   * `seeded` (the default) starts with installation content in the cache, as
   * every screen does in production once `PublicContentGate` has opened.
   * `fetched` leaves it to the screen's own request, for tests that drive the
   * installation route; they await `ContentSettled`. Overriding
   * `services.content` implies `fetched`, so the override is what answers.
   */
  publicContent?: 'seeded' | 'fetched';
}

export function renderWithProviders(ui: ReactElement, options: Options = {}): RenderResult {
  const { route = '/', theme = 'dark', brand = 'ssf', locale = 'en' } = options;
  const player = options.player ?? createFakeAudioPlayer().port;
  const clips =
    options.clips ??
    ({
      load: async (url: string) => ({ objectUrl: url, peaks: WAVE_HEIGHTS }),
      peek: () => null,
      dispose: () => undefined,
    } satisfies ClipLoader);

  const services: Services = {
    ...createServices(readConfig({}), () => locale),
    createRealtime: createFakeRealtimeTransport,
    ...options.services,
  };

  // A fresh client per render stops query caches leaking between tests. No refetch on
  // focus, as QueryProvider has it, so a test cannot lean on one production never makes.
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
  const seed = options.publicContent ?? (options.services?.content ? 'fetched' : 'seeded');
  if (seed === 'seeded') {
    queryClient.setQueryData(contentKeys.public, toPublicContent(installationBody));
  }

  function Localised({ children }: Readonly<{ children: ReactNode }>) {
    const { locale: active } = useLocale();
    return (
      <I18nProvider locale={active} appName={brand === 'kassel' ? 'KasselDIALOG' : undefined}>
        {children}
      </I18nProvider>
    );
  }

  return render(
    <MemoryRouter initialEntries={[route]}>
      <LocaleProvider initialLocale={locale}>
        <Localised>
          <ServicesProvider services={services}>
            <QueryClientProvider client={queryClient}>
              <ThemeProvider initialTheme={theme}>
                <BrandProvider
                  source={createStaticBrandSource(brand, brand === 'kassel' ? kasselProfile : undefined)}
                >
                  <FeedbackProvider>
                    <PlaybackProvider
                      player={player}
                      output={options.services?.audio ?? createFakeAudioOutput()}
                      clips={clips}
                    >
                      {ui}
                    </PlaybackProvider>
                  </FeedbackProvider>
                </BrandProvider>
              </ThemeProvider>
            </QueryClientProvider>
          </ServicesProvider>
        </Localised>
      </LocaleProvider>
    </MemoryRouter>
  );
}
