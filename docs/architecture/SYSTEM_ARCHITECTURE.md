# Smart Speech Flow architecture

SSF is a browser application and a set of services for multilingual public-service conversations. The API Gateway handles conversation state and coordinates the speech pipeline. SVA Studio and Keycloak provide administrative configuration and staff identity.

## Components and boundaries

| Component | Responsibility |
| --- | --- |
| React frontend | Staff sign-in and conversation tools, guest invitations and language selection, text and audio input, translated messages, and audio playback. [Frontend README](../../services/frontend/README.md) |
| Traefik | TLS and routing for the installation's browser, API, and authentication hosts. [Production installation](../operations/runbooks/production-installation-configuration.md) |
| API Gateway | Tenant and session access, role-scoped REST and realtime APIs, admission control, and speech pipeline orchestration. [Gateway reference](../../services/api_gateway/README.md) |
| SVA Studio and Keycloak | Tenant configuration, user-facing content, staff login, and the tenant identity boundary. [Studio control plane](sva-studio-control-plane.md) · [Administrative access](../operations/keycloak-admin-access.md) |
| ASR, translation, and TTS | Whisper transcribes audio, M2M100 translates text, and Piper plus the Amharic MMS-TTS voice synthesise audio where available. Each model service listens on port 8000 on the Compose network. Optional refinement uses the configured backend. The production Compose definition defaults to Qwen3.5-4B on vLLM. [Models and evaluation](models.md) |
| Redis | In-memory session and message state. The production configuration disables snapshots and append-only persistence. A Redis restart ends live conversations. [Production Compose](../../deploy/production/docker-compose.production.yml) |
| Prometheus, Grafana, and Loki | Internal metrics, dashboards, and logs. Operator access is configured per installation. [Deployment security](../deployment/SECURITY.md) |

## Conversation and message flow

1. Staff authenticate with their organisation's Keycloak realm. The gateway resolves the tenant and creates the conversation for the authenticated staff member.
2. The guest opens the invitation, chooses a language, and activates the conversation. The guest uses a session-scoped capability on subsequent requests.
3. Each side sends text or audio through its role-scoped REST route. The gateway checks access and capacity, transcribes audio if needed, translates, optionally refines eligible translations, and synthesises supported speech output.
4. The gateway broadcasts the result over WebSocket. Both participants receive single-use tickets through their role-specific routes. Polling provides a fallback, and clients can read history to reconcile after reconnecting.

See the [frontend integration guide](../guides/frontend-integration.md), [session lifecycle](session-flow.md), and [WebSocket architecture](websocket-architecture.md) for endpoint details. The gateway audio validator caps uploads at 200 seconds and 32 MiB. The browser microphone limit is configured separately. [Gateway audio validation](../../services/api_gateway/audio_processing.py)

## Data lifecycle

Live delivery audio uses the gateway's tmpfs. The gateway deletes it when the session ends, with an expiry cleanup for leftovers. Redis holds live message state without disk persistence. Where recording is configured and the guest consents, selected sections can be encrypted and stored in the dedicated archive. Archive access, retention, legal holds, and deletion use the recording subsystem. [Gateway recording documentation](../../services/api_gateway/README.md) · [Recording retention runbook](../operations/runbooks/recording-retention-deployment.md)

## Studio runtime configuration and display text

`GET /api/languages/supported` supplies conversation and pipeline languages.
The gateway reads Studio runtime configuration contract v2. Its policy is read
live and never cached: at session create, at guest activation (a suspended
tenant starts no session) and by recording mode, whose optional `recording`
block it carries. A session keeps the `configurationRevision` it was created
on. Outside a recording a conversation leaves nothing behind: the terminal
record holds metadata only and expires after `SSF_TERMINAL_RECORD_HOURS`, and
delivery audio on the gateway's tmpfs goes when the session ends. The retired
`conversationContentStorage` block is ignored if Studio still sends it.

Content sections (staff texts, guest languages, feedback forms, branding, legal
links) are parsed leniently: an invalid section is dropped on its own and the
rest of the read stays usable. The gateway caches content by revision for
`STUDIO_CONTENT_CACHE_SECONDS`, passes every HTML field through
`studio_html.safe_html` once when it caches it, and serves it to browsers through
`GET /api/content/installation`, `GET /api/customer/session/{id}/languages`,
`GET /api/customer/session/{id}/content/{language}` and `GET /api/admin/content`.
When Studio cannot be read, those routes answer from the last known content or
with 503, and the frontend falls back to its bundled copy; the guest content
route then reports the storage mode as `unknown`. Feedback forms come from the
same content; a submission names the revision of the form it answers. Staff
feedback goes to `POST /api/admin/feedback`. The login directory stays on
contract v1. See the [gateway reference](../../services/api_gateway/README.md) for the contract and metrics.

## Deployment and recovery

Use the development Compose definition for local work and the pinned production definition through the deployment script for production. The recovery runbook covers backup contents, verification, and rollback. [Developer setup](../DEVELOPER_GUIDE.en.md#2-quick-start) · [Production recovery](../operations/production-recovery.md)
