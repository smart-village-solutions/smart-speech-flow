# Smart Speech Flow frontend

The React, TypeScript, and Vite frontend provides a staff interface for creating and running conversations, a guest interface for language selection and messaging, and a start page for entering an invitation code.

## Routes

| Route | Purpose |
| --- | --- |
| `/` | Guest session code entry |
| `/join/:sessionId` | Invitation link and QR entry |
| `/s/:sessionId/language`, `/s/:sessionId/info/:languageCode`, `/s/:sessionId/live` | Guest language selection, information, and conversation |
| `/login` | Organisation chooser for staff |
| `/login/:tenantId` | Tenant Keycloak sign-in and staff dashboard |

See the [frontend integration guide](../../docs/guides/frontend-integration.md) for role-scoped REST routes and realtime tickets.

## Local development

Use Node.js 24. From this directory:

```bash
npm ci
npm run dev
```

Vite prints its local URL and proxies `/api` and `/ws` to the gateway on port 8000. See the [developer quick start](../../docs/DEVELOPER_GUIDE.en.md#2-quick-start) for the gateway and model services.

```bash
npm test
npm run lint
npm run build
```

## Configuration

- `VITE_API_BASE_URL` and `VITE_WS_BASE_URL` can point at an explicit gateway. By default development uses the Vite origin and proxy.
- `VITE_KEYCLOAK_URL` and `VITE_KEYCLOAK_CLIENT_ID` select the authentication origin and browser client. Authenticated integration testing also needs an admitted test realm and the local origin registered in Keycloak.
- The production build takes `SSF_DISPLAY_NAME` and the branding profile from the installation configuration. Studio supplies content, branding, and legal links where configured. The profile supplies local assets and fallback legal links. [Installation branding design](../../openspec/changes/externalize-installation-branding/design.md)

## Studio administration navigation

The staff menu shows **Organisation verwalten** when the access token contains `ssf.configuration.tenant.manage` in `ssf_permissions` and `studio_tenant_id` matches the selected tenant. The destination comes from the validated `studioUrl` in the tenant directory. Studio authorises the destination independently. Token refresh and tenant or session changes re-evaluate the menu.

## Production

The production frontend is an installation-specific Nginx image. Build and verify it through the production workflow. [Installation configuration](../../docs/operations/runbooks/production-installation-configuration.md) · [Bundle integrity](../../docs/operations/runbooks/frontend-bundle-integrity.md)

## Source map

- `src/app/` holds application setup, routing, and configuration.
- `src/pages/` and `src/features/` hold user workflows.
- `src/domain/` holds application data and API repositories.
- `src/core/` holds HTTP, audio, and realtime transport.
- `src/ui/` holds shared interface components.
