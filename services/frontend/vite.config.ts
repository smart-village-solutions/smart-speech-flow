import { configDefaults, defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import path from 'node:path';
import { existsSync, readFileSync } from 'node:fs';
import { loadEnv } from 'vite';
import { securityHeaders } from './security/securityPolicy.ts';
import { installation } from './src/app/config/installation.ts';

const localHttpTarget = `${'http'}://localhost:8000`;
const localWsTarget = `${'ws'}://localhost:8000`;
const defaultName = (
  JSON.parse(readFileSync(new URL('./src/i18n/locales/de.json', import.meta.url), 'utf8')) as {
    app: { name: string };
  }
).app.name;
function escapeHtml(value: string): string {
  const entities: Record<string, string> = {
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  };
  return value.replace(/[&<>"']/g, (character) => entities[character]);
}

export default defineConfig(({ mode }) => {
  // The preview policy follows the env files of the mode Vite was started with.
  const env = loadEnv(mode, import.meta.dirname, '');
  const previewPolicy = securityHeaders(env, false);
  const appName = env.VITE_APP_NAME?.trim() || defaultName;
  if (
    env.SSF_REQUIRE_LEGAL_LINKS === '1' &&
    (!installation.legal.imprintUrl || !installation.legal.privacyPolicyUrl)
  ) {
    throw new Error('Production branding requires HTTPS fallback imprint and privacy links');
  }
  const assetPaths = [
    installation.logo,
    installation.icon,
    installation.touchIcon,
    ...installation.footerLogos.map(({ url }) => url),
  ];
  for (const asset of assetPaths) {
    if (asset && !existsSync(new URL(`./public${asset}`, import.meta.url))) {
      throw new Error(`Missing installation public asset: ${asset}`);
    }
  }
  return {
    plugins: [
      react(),
      tailwindcss(),
      {
        name: 'installation-html',
        transformIndexHtml: (html: string) =>
          html
            .replace('%APP_NAME%', () => escapeHtml(appName))
            .replace('%APP_ICON%', () => installation.icon)
            .replace('%APP_TOUCH_ICON%', () =>
              installation.touchIcon
                ? `<link rel="apple-touch-icon" href="${installation.touchIcon}" />`
                : ''
            ),
      },
    ],
    resolve: {
      alias: {
        '@': path.resolve(import.meta.dirname, './src'),
      },
    },
    server: {
      proxy: {
        '/api': {
          target: localHttpTarget,
          changeOrigin: true,
        },
        '/ws': {
          target: localWsTarget,
          ws: true,
        },
      },
    },
    preview: {
      headers: { [previewPolicy.name]: previewPolicy.policy },
    },
    test: {
      exclude: [...configDefaults.exclude, 'e2e/**'],
      globals: true,
      environment: 'jsdom',
      environmentOptions: { jsdom: { url: 'http://api.test' } },
      setupFiles: ['./src/test/setup.ts'],
      css: false,
      restoreMocks: true,
    },
  };
});
