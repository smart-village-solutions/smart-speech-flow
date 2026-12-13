import axios, { type AxiosInstance } from 'axios';
import type { AppConfig } from '@/app/config/env';
import { randomId } from '@/core/ids';
import { toAppError } from './AppError';
import { getAdminAccessToken } from '@/app/auth/keycloak';
import type { GuestTokenStore } from './guest-token.port';

const NO_GUEST_TOKEN: GuestTokenStore = { read: () => null, save: () => undefined };

/** Return a path only for requests aimed at the configured gateway. */
function gatewayPath(
  requestUrl: string | undefined,
  requestBase: string | undefined,
  apiBaseUrl: string
): string | null {
  if (requestUrl === undefined) return null;
  try {
    const gateway = new URL(apiBaseUrl || globalThis.location?.origin || 'http://localhost');
    const target = new URL(requestUrl, new URL(requestBase || gateway.href, gateway));
    return target.origin === gateway.origin ? target.pathname : null;
  } catch {
    return null;
  }
}

const GUEST_SESSION_PATH = /^\/api\/customer\/session\/([^/?#]+)/;

/**
 * No default Content-Type is set on purpose: axios infers application/json for
 * plain objects and generates the multipart boundary for FormData. Forcing a
 * default here would break multipart audio uploads.
 *
 * `guestTokens` is the guest's credential for its one session; clients that
 * never act as a guest leave it out.
 */
export function createHttpClient(
  config: AppConfig,
  getLocale: () => string,
  guestTokens: GuestTokenStore = NO_GUEST_TOKEN
): AxiosInstance {
  const client = axios.create({
    baseURL: config.apiBaseUrl,
    timeout: config.requestTimeoutMs,
  });

  client.interceptors.request.use(async (request) => {
    request.headers.set('X-Correlation-Id', randomId());
    request.headers.set('Accept-Language', getLocale());
    const path = gatewayPath(request.url, request.baseURL, config.apiBaseUrl);
    if (path?.startsWith('/api/admin/') || path === '/api/health/summary') {
      const token = await getAdminAccessToken();
      if (token !== null) {
        request.headers.set('Authorization', `Bearer ${token}`);
      }
    }
    const sessionId = path === null ? null : (GUEST_SESSION_PATH.exec(path)?.[1] ?? null);
    const guestToken = sessionId === null ? null : guestTokens.read(sessionId);
    if (guestToken !== null && !request.headers.has('X-Guest-Token')) {
      request.headers.set('X-Guest-Token', guestToken);
    }
    return request;
  });

  client.interceptors.response.use(
    (response) => response,
    (error: unknown) => Promise.reject(toAppError(error))
  );

  return client;
}
