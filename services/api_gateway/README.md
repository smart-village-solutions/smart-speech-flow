# API Gateway Service

## Shared-key laboratory text translation

The optional synchronous laboratory API provides `POST /api/v1/translate` and
`GET /api/v1/languages` with a fixed shared API key and no Keycloak login or per-user key management.
It is disabled by default.
To opt in, set `SSF_TEXT_TRANSLATION_ENABLED=1` and configure the same nonempty
`SSF_TEXT_TRANSLATION_INTERNAL_TOKEN` in the gateway and translation service.
Generate a private random token, for example with `openssl rand -hex 32`.
The internal token authenticates service-to-service calls and must never be
sent to API clients. Separately generate and store one fixed client key in the
host's protected `.env` as `SSF_TEXT_TRANSLATION_API_KEY`. On the deployed host,
the operator copy is `/etc/ssf/text-translation-api-key` (root-only). Both public endpoints
require that key in `X-API-Key`; missing or incorrect keys return 401
`INVALID_API_KEY` before rate accounting or inference. An enabled installation
without a configured client key fails closed with 503. Client keys are never
accepted in query parameters or JSON fields. Changing the key requires updating
the server environment and recreating only the gateway.

```bash
curl http://localhost:8000/api/v1/translate \
  -H 'Content-Type: application/json' \
  -H "X-API-Key: $SSF_API_KEY" \
  --data '{"text":["Guten Tag.","Bitte bringen Sie Ihren Ausweis mit."],"source_lang":"de","target_lang":"en"}'
```

The response has one `{"text": "..."}` object per input in `translations`,
followed by `source_lang` and `target_lang`. Source language is mandatory.
`GET /api/v1/languages` returns `{"languages": [...]}` from the installed model
intersected with `SSF_TEXT_TRANSLATION_LANGUAGES` (default
`de,en,fr,es,ar,tr`). These are translation capabilities, not the guest UI or
TTS language list. Unknown fields and generation/debug options are rejected.

An input array contains 1–10 nonblank strings totaling at most 5,000 Unicode
code points, counting original whitespace. The HTTP body is limited to 64 KiB.
One API request runs at a time and up to four wait in memory; a 30-second total
deadline includes queueing. The two routes share a per-IP limit of six requests
per rolling minute by default. `SSF_TEXT_TRANSLATION_REQUESTS_PER_MINUTE` in
the Compose environment sets the limit at startup. See the
[production runbook](../../docs/operations/runbooks/production-installation-configuration.md#change-the-text-translation-rate-limit)
for applying an override. Caller identity uses
the server's resolved socket address, not arbitrary forwarded headers. Configure
trusted proxy handling at the server boundary if individual client IP limits
are needed behind a proxy; otherwise those callers share the proxy's allowance.

Long text is split using the actual model tokenizer, preserving paragraph
separators. Incomplete output triggers bounded subdivision, never successful
delivery of a knowingly capped translation. The whole request succeeds or
fails; no partial result array is returned. Identical supported languages
return the original text without inference. Content is not added to session
history, Redis, application content logs or analytics. Responses use
`Cache-Control: no-store`.

The strict engine starts with a 256-token segment target, including special
tokens, and at most 256 generated tokens per attempt, further bounded by the
installed encoder/decoder capacities. A request allows at most 64 planned and
recovery segments, 96 attempts, eight subdivision levels and 8,192 reserved
output tokens across attempts. These conservative finite defaults are tuning
candidates, not measured GPU throughput guarantees.

Set `SSF_API_KEY` to the shared client key supplied separately by the operator.

Expected failures have `{"error":{"code":"...","message":"..."}}` with
`limits` where applicable: 400 malformed JSON, 401 missing/invalid API key, 422 invalid fields/languages,
413 size or preflight work limit, 429 rate limit, 503 unavailable/full queue,
504 processing deadline, and 502 malformed or incomplete upstream output. Rate and
capacity rejections include `Retry-After`. Capacity failures use the stable
error code `SYSTEM_BUSY` with HTTP 503, including expiry while waiting for
conversation priority. Rate rejections use `RATE_LIMIT_EXCEEDED` with HTTP 429.

For example, a full queue returns:

```http
HTTP/1.1 503 Service Unavailable
Retry-After: 1
Cache-Control: no-store
Content-Type: application/json

{"error":{"code":"SYSTEM_BUSY","message":"Translation queue is full."}}
```

Conversation work takes priority. Before each background segment, the
translation service checks the authenticated internal
`/internal/text-translation/activity` endpoint at
`SSF_TEXT_TRANSLATION_ACTIVITY_URL` (Compose supplies the gateway address).
Queued and executing conversation pipelines count as busy, including a worker
that continues after its HTTP waiter disconnects. This covers ASR, translation,
refinement and TTS. Unknown activity blocks new background work. An idle open
session does not block it. Legacy translation work also takes precedence at
the translation service. Activity is checked again in the inference worker
after executor waiting. Private ephemeral cancellation references allow the
service to stop subsequent segments after the API caller disconnects; unknown
references stop processing. These references are not exposed as public jobs.
An API segment already dispatched is allowed to finish;
shared GPU hardware does not provide a guarantee of unchanged conversation
latency.

This V1 scheduling model supports one gateway process and one translation
scheduler. Do not enable independent replicas without coordinating activity
and admission. Queue entries and partial results disappear on restart or
expiry; there are no job IDs, polling endpoints or durable jobs. Sustained
conversation traffic may expire laboratory requests intentionally.

The owner waived a dedicated load test on 2026-11-17 for rare laboratory use,
based on stable observed server utilization and sufficient capacity. No mixed-load
benchmark was performed. Queue bounds, conversation priority and work limits
remain enforced; additional performance tuning is optional if actual usage
requires it. Roll back by disabling the feature in both services; conversation
routes and the internal legacy translation contract remain available.

## Studio runtime configuration contract v2

The gateway reads one tenant's runtime configuration from Studio's
`/internal/plugins/ssf/v2/runtime-configuration` with the shared `ssf-runtime`
service token. A read has two halves, parsed differently. The policy (tenant,
revision, and the optional `recording` block) is strict and read live every
time it decides something: at staff session create, at guest activation (a
suspended tenant starts no session), and by recording mode. It is never cached.
The retired `conversationContentStorage` block and guest `storageQuestionHtml`
are ignored if Studio still sends them: outside a recording a conversation
leaves nothing behind. The display content (staff
texts, guest languages and their texts, feedback forms, branding, legal links)
is lenient: an invalid section is dropped on its own, the rest stays usable,
and every HTML field is sanitised once, through `studio_html.safe_html`, when
the read is cached by its `configurationRevision`. Installation-wide content
comes from Studio's installation endpoint and is cached the same way.

Browsers never call Studio. They read content through four routes:

| Route | Caller | Serves |
| --- | --- | --- |
| `GET /api/content/installation` | anyone (start, login and access-code pages) | installation texts, legal links, logo, icon and the public feedback form; `ETag`, `Cache-Control: max-age=60` |
| `GET /api/customer/session/{session_id}/languages` | the session's guest capability | every guest language SSF offers, with Studio's name and icon and `provided: true` where Studio supplies texts for it |
| `GET /api/customer/session/{session_id}/content/{language}` | the session's guest capability | that language's guest texts and form, and the live storage mode (`ask`, `disabled` or `unknown`) |
| `GET /api/admin/content` | a staff token | the tenant's staff texts, time zone and staff feedback form |

Both guest routes keep answering for an ended session during the feedback grace
period. Every live policy read, successful or not, counts in `ssf_studio_policy_read_total{stage,outcome}`
(`session_create | activation | message`; `ok | unavailable | contract_error | tenant_conflict`)
and `StudioPolicyReadsFailing` pages once failures persist. A gateway
that started without a runtime client reads nothing at all;
`ssf_studio_policy_gate_bound` is then 0 and `StudioPolicyGateUnbound` pages.
Every content route answer counts in `ssf_studio_content_fetch_total{endpoint,outcome}`
by where its content came from, and `StudioContentStale`
warns when a route has served no fresh answer (`live` or `cached`) for twenty
minutes. None of these carries a tenant or session id.

## Studio-backed login directory

`GET /api/login/tenants` is an anonymous, read-only facade over Studio's
validated login directory. Studio is the source of truth for ready tenant
realms. The gateway uses one trusted `KEYCLOAK_BASE_URL`, admits only issuers
derived from current directory entries, and binds a validated token to the
unique tenant identified by its verified issuer. Legacy user-token tenant and
authorization-revision claims are not conversation admission criteria.

Conversation HTTP and polling routes reject request-side tenant selectors
with HTTP 400, including query parameters, headers, cookies and JSON fields
(including nested fields). Both WebSocket handshakes reject selectors in query
parameters, headers or cookies before accepting a connection or consuming an
admin ticket (policy violation, code 1008). Anonymous customers still join via
the existing session capability; a supplied bearer token must belong to that
session's verified tenant. WebSocket tickets remain bound to their issuing
tenant, session and transport.

The tenant-login production rollout requires these settings:

```text
KEYCLOAK_BASE_URL=https://auth.dialog.kassel.de
KEYCLOAK_AUDIENCE=ssf-frontend
KEYCLOAK_REQUIRED_ROLE=ssf-user
STUDIO_RUNTIME_CONFIGURATION_BASE_URL=https://studio.dialog.kassel.de
STUDIO_RUNTIME_TOKEN_URL=<OAuth2 token endpoint>
STUDIO_RUNTIME_CLIENT_ID=ssf-runtime
STUDIO_RUNTIME_AUDIENCE=sva-studio-ssf-runtime
STUDIO_RUNTIME_CLIENT_SECRET=<deployment secret>
STUDIO_LOGIN_DIRECTORY_CACHE_SECONDS=60
STUDIO_RUNTIME_CONFIGURATION_TIMEOUT_SECONDS=5.0
STUDIO_CONTENT_CACHE_SECONDS=60
STUDIO_INSTALLATION_CONTENT_TIMEOUT_SECONDS=3
SSF_TERMINAL_RECORD_HOURS=24
```

`STUDIO_RUNTIME_CONFIGURATION_TIMEOUT_SECONDS` bounds one live policy read and
must be greater than 0 and at most 30. `KEYCLOAK_REQUIRED_ROLE` guards
feedback reads and the telemetry probe, not conversation admission.

Studio display content (texts, feedback forms, logo, icon, legal links) is
sanitised once per `configurationRevision` and reused for
`STUDIO_CONTENT_CACHE_SECONDS` (default 60, at most 3600). Every live read the
gateway already makes refreshes it; once it has aged, the next browser request
makes one live read per tenant, shared by every concurrent content request.
When that read fails, the gateway leaves Studio alone for one cache period and
answers from the last known content, or with 503 when it has none, so the
browser falls back to bundled copy. `STUDIO_INSTALLATION_CONTENT_TIMEOUT_SECONDS`
(default 3, at most 30) bounds the installation content read.

The storage mode is never cached: `GET /api/customer/session/{id}/content/{language}`
reads it live and answers `unknown` when Studio cannot be read, at once during
that pause, with the last known texts. A mode that was read is never paired with
another revision's texts: they come from that same read, or are left out.

The last known content outlasts a Studio outage only on the routes that do not
need Studio to authenticate. Every `/api/admin` route first resolves the
token's issuer through the Studio login directory, cached for
`STUDIO_LOGIN_DIRECTORY_CACHE_SECONDS`; once Studio has been unreachable for
longer than that, `GET /api/admin/content` answers 503 like every other staff
route, and the dashboard shows its bundled texts.

Outside a recording a conversation leaves nothing behind (secure recording
mode, #615): what a guest agrees to keep is archived, encrypted, by recording
mode alone. A session's messages live in Redis, which keeps nothing on disk,
and its delivery audio on the gateway's `/tmp/audio` tmpfs
(`SSF_AUDIO_BASE_DIR`). When the session ends, the terminal record keeps its
metadata and message count but no message, and its audio is deleted; the
record itself expires after `SSF_TERMINAL_RECORD_HOURS` (default 24,
positive). A session that passes `SSF_SESSION_MAX_HOURS` without ending is
stripped by the hourly pass, which also deletes any delivery audio an ending
missed once it is older than `SSF_SESSION_MAX_HOURS` plus an hour. The join tombstone outlives
the record -- it holds no conversation content and is what stops a session
identifier being reused while Redis runs.

The client secret must come from the deployment environment or secret store;
it must never be embedded in an image, browser bundle, or checked-in file.
Studio owns production realm provisioning once the tenant-login rollout is
activated. Until compatible gateway and frontend images are built, verified,
and pinned atomically, the canonical production Compose file remains on the
legacy single-realm contract. Do not combine its legacy application image pins
with the settings above.

## Multi-tenant rollout gate

Directory-based login establishes a trusted tenant identity, but it does not
make conversation persistence tenant-isolated. Before exposing real
conversations through multi-realm login, operators must complete all of the
following:

1. Confirm the Studio directory returns at least two ready tenant entries.
2. Confirm every listed realm has the common public client, PKCE S256, the
   exact application origin and `/login/*` redirects, and the configured
   audience. Regular users need no legacy SSF role or claims for conversations.
   For the frontend's Account settings link, the realm's built-in
   `account-console` client must be enabled and every administrator must hold
   `default-roles-<realm>` (or
   `account`/`manage-account`); users imported from JSON with an explicit
   `realmRoles` list do not get it automatically.
3. Complete the separate OpenSpec change `add-multi-tenant-operations` and pass
   its isolation tests for session creation, history, lookup, termination,
   messages, audio, and customer joins. This is an independent release gate,
   not part of the tenant-login-directory implementation.
4. Manually verify fresh attribute-free tokens in two admitted realms, login,
   existing SSO, logout, unknown-tenant handling, a
   Studio outage after cache expiry, and cross-tenant negative paths in the
   deployed environment.

If any gate is incomplete, keep real multi-tenant conversations disabled. A
healthy directory or successful login alone is not production approval.

## What the gateway does

The API gateway is the single entry point of Smart Speech Flow. It connects the
ASR, translation and TTS services to the tenant-scoped admin and customer
conversations in the frontend: session lifecycle, text and audio messages,
realtime delivery over WebSockets and the polling fallback, persistence with
consent and retention, and health, resilience and metrics.

## Routes

The frontends use the tenant-scoped routes. An admin route requires a signed
tenant bearer token; a customer route accepts the session's anonymous
capability or a bearer token of the same tenant.

- Admin sessions: `POST /api/admin/session/create`, `GET /api/admin/session/current`,
  `GET /api/admin/session/history`, and below `/api/admin/session/{session_id}`:
  `status`, `terminate` (DELETE), `message` (POST), `messages`,
  `audio/{message_id}/{variant}.wav`, `realtime-ticket` (POST) and
  `realtime/connections`; `GET /api/admin/realtime/connections` for the admin's
  own sessions. Each of these serves only the admin who created the session; a
  colleague's session, or one without an owner, answers `404` like an unknown id
  (#476).
- Customer sessions: `POST /api/customer/session/activate`,
  `GET /api/customer/session/{session_id}`, and below it `message` (POST),
  `messages`, `audio/{message_id}/{variant}.wav`, and `realtime-ticket` (POST);
  `GET /api/customer/languages/supported`. Once the guest has claimed a session,
  guest routes require its `X-Guest-Token`.
- Realtime: `WS /ws/admin/{session_id}?ticket=...` and
  `WS /ws/customer/{session_id}?ticket=...`. Each connection uses a single-use
  ticket from its role-specific `realtime-ticket` endpoint. Guests obtain
  their ticket after activation. The polling fallback
  lives below `/api/{admin|customer}/session/{session_id}/polling`: `activate`,
  then `{polling_id}` (GET polls, DELETE disconnects), `send`, `recover` and
  `status`.
- Studio content: `GET /api/content/installation`,
  `GET /api/customer/session/{session_id}/languages`,
  `GET /api/customer/session/{session_id}/content/{language}` and
  `GET /api/admin/content` (see "Studio runtime configuration contract v2").
- Login and feedback: `GET /api/login/tenants`; `POST /api/feedback` for guest
  and installation feedback, `POST /api/admin/feedback` for staff feedback
  (staff token; the tenant comes from the token, never from the body);
  `GET /api/feedback` and `GET /api/feedback/{feedback_id}` for Studio.
  A submission names its `audience` (`guest | staff | installation`), its
  `session_id` (required for a guest, absent for installation feedback),
  `locale`, `form_source` (`studio | bundled`), the `configuration_revision` of
  the Studio form it answers (null for the bundled form) and `answers` by
  question id. The gateway checks the answers against that revision's form while
  the content cache holds it, and against the current form otherwise; a form
  that changed answers 409 `feedback_form_changed`, one that cannot be read
  answers 503 `feedback_form_unavailable`. The older body with four fixed
  ratings is still accepted for browsers holding a frontend from before the
  Studio forms, and is retired after the deploy.
- Health and operations: `GET /health`, `GET /metrics`, `/api/health/*`,
  `POST /api/admin/telemetry/probe` and
  `GET /api/websocket/monitoring/health`, which is public and reports only
  aggregate counts. `GET /health` responds with HTTP 200 while the gateway
  is live and reports speech-service reachability from the last background
  probe. Until the first successful probe, an unchecked service is reported
  as unreachable. Connection metadata is served only by the admin
  `realtime/connections` routes above; see the monitoring contract in
  `docs/architecture/websocket-architecture.md`.
  The read-only circuit-breaker status routes are
  `/api/health/services`, `/api/health/services/{service_name}`,
  `/api/health/circuit-breakers`, `/api/health/degradation` and
  `/api/health/summary` (used by the dashboard).
  Both `POST /api/admin/circuit-breakers/*` reset routes require a verified
  bearer token with the configured `KEYCLOAK_REQUIRED_ROLE`.
- Language lists: `GET /api/languages/supported` and its alias `GET /languages`.

`tests/gateway_contract/snapshots/openapi.json` is the complete, pinned
OpenAPI document.

## HTTP request sizes

Conversation session endpoints accept bodies up to 64 KiB. Multipart audio
messages may use up to 33 MiB, including multipart framing, with a 32 MiB
limit per audio file. Other gateway requests have a 4 MiB ceiling to allow
batch recording recovery requests. Endpoints with stricter limits keep
their own limits. The gateway returns HTTP 413 when a size limit is exceeded.

## Internal structure

### Composition root

`create_app()` in `app.py` builds one app. It keeps two collaborators that
outlive a lifespan: the app's Prometheus registry and metric objects
(`GatewayMetrics`, at `app.state.gateway_metrics`) and its rate limits
(`RateLimits`, handed to `RateLimitMiddleware`). `app = create_app()` is the
module attribute uvicorn and the Dockerfile start.

The lifespan builds everything else, in this order: the translation refiner
(a malformed `LLM_REFINEMENT_*` setting refuses startup here), the verified
Redis connection (`configure_tenant_persistence`; production without
`REDIS_URL` refuses startup), the Studio runtime flow and its runtime policy,
the pipeline admission gate and quality telemetry, and then the app's
`GatewayDependencies` (`build_gateway_dependencies` in `dependencies.py`). It
rehydrates the tenant sessions from Redis, keeps the container at
`app.state.dependencies`, wires feedback persistence, and starts the
background tasks: session timeouts, health polling, the WebSocket monitor,
audio retention and feedback maintenance. Shutdown stops those tasks and the
heartbeat, releases the refiner, telemetry, Redis and feedback pools, and sets
`app.state.dependencies` to `None`.

### Providers

Route handlers reach collaborators only through `Depends(provider)`. Every
provider in `dependencies.py` takes the `HTTPConnection` and reads the app's
container, so it serves HTTP and WebSocket routes alike and adds nothing to the
OpenAPI document: `get_session_manager`, `get_realtime_ticket_store`,
`get_polling_store`, `get_websocket_manager`, `get_conversation_service`,
`get_session_lifecycle`, `get_studio_runtime_flow`, `get_login_directory`,
`get_studio_content`, `get_guest_grace_window`, `get_circuit_breaker_client`, `get_connection_monitor`, `get_prometheus_registry`, `get_oidc_key_cache` and
`get_quality_telemetry`. A test replaces one with
`app.dependency_overrides[provider]`, or builds its own app with
`create_app()` and runs its lifespan.

### Application services

- `SessionLifecycleService` (`session_lifecycle.py`) decides create, current,
  terminate, history and activation; the routes map its results and errors
  onto HTTP.
- `ConversationService` (`conversation_service.py`) is the only entry point to
  message processing (`message_processing.py`): parsing, validation, the
  pipeline, audio storage, persistence authorization and the differentiated
  broadcast.
- `TenantSessionManager` (`session_manager.py`) holds the sessions, keyed by
  `TenantSessionKey` on every public method.

No module outside `routes/` imports from `routes/`, except `app.py`, which
registers the routers.

### Ports and adapters

| Port | Adapters | Module |
| --- | --- | --- |
| `TenantSessionStore` | `RedisTenantSessionStore`, `MemoryTenantSessionStore` | `session_store.py` |
| `RealtimeTicketBackend` | `RedisRealtimeTicketBackend` (the only code that runs the consume Lua), `MemoryRealtimeTicketBackend` | `realtime_ticket.py` |
| `SpeechServices` | `HttpSpeechServices`, each call through its service's circuit breaker | `speech_services.py` |
| `AudioValidator` | `WavAudioValidator`; the only production module that imports `audioop` | `audio_processing.py` |
| `SessionRegistry[KeyT]`, `SessionSockets[KeyT]` | `TenantSessionManager` and `WebSocketManager`, each on `TenantSessionKey` | `session_manager.py` |
| `FeedbackSessions` | `TenantSessionManager` | `feedback/service.py` |

`AudioStore` (`audio_storage.py`) is built per app from `SSF_AUDIO_BASE_DIR`
and stores the v2 layout,
`v2/<tenant_ref>/<session_id>/<original|translated>/<message_id>.wav`.
Both variants count toward the 256 MiB session quota and the 512 MiB tenant
quota. Set `SSF_AUDIO_SESSION_QUOTA_BYTES` and `SSF_AUDIO_TENANT_QUOTA_BYTES`
to override them. The session quota must be positive and no larger than the
tenant quota. A save that would grow storage past a quota raises
`AudioQuotaExceededError` without modifying the existing clip. Translation
text remains available if a delivery clip cannot be stored.

Without `REDIS_URL`, as in local development and most tests, the container
uses the memory adapters. A production process never does.

### Realtime collaborators

`WebSocketManager` (`websocket.py`) is a facade over four collaborators, each
given its dependencies by constructor:

| Collaborator | Module | Owns |
| --- | --- | --- |
| `ConnectionRegistry` | `realtime_registry.py` | the session pools keyed by `TenantSessionKey` and the app-wide connection map |
| `BroadcastDispatcher` | `realtime_dispatch.py` | broadcasts, the differentiated message and delivery to pollers |
| `Heartbeat` | `realtime_heartbeat.py` | pings, pong latency and closing a silent socket |
| `ClientStatusHandler` | `realtime_client_status.py` | tab, battery and network reports and the adaptive polling interval |

`realtime_protocol.py` builds every server frame. The polling fallback is the
`TenantPollingStore` and routes in `websocket_polling_routes.py`, which receive
the same broadcasts. `WebSocketMonitor` (`websocket_monitor.py`) keeps the
connection records and counts into the app's `WebSocketMetrics`.

### Per app and process-wide

Everything above is built per app, and every lifespan builds a fresh container,
except the metrics and rate limits `create_app()` keeps. Two apps in one
process share no collaborator (`tests/test_gateway_app_isolation.py`).

What stays process-wide is the module attribute `app` and configuration read
at import: the speech-service URLs and schemes (`DOCKER_COMPOSE`,
`SERVICE_SCHEME`, `LOCAL_SERVICE_SCHEME`). No gateway module adds a
module-level collaborator or rebinds a global
(`tests/test_gateway_dependency_ownership.py`).

The str-keyed `LegacySessionManager` (`legacy_session_manager.py`) is a
compatibility adapter no app builds; only its tests use it, and no gateway
module may import it. The OpenSpec change `refactor-api-gateway-boundaries`
records the decision and the full ownership table.

## Local development

```bash
python3.12 -m venv .venv
source .venv/bin/activate
# Separate calls: the gateway's requirements are hash-pinned.
pip install -r requirements-dev.txt
pip install -r services/api_gateway/requirements.txt
uvicorn services.api_gateway.app:app --reload --port 8000
```

## Docker

The service starts from the repository's `docker-compose.yml`:

```bash
docker compose up -d api_gateway
```

## Tests

```bash
PYTHONPATH=. pytest tests/gateway_contract
PYTHONPATH=. pytest services/api_gateway/tests
```

`tests/gateway_contract` pins the public REST, WebSocket, polling, OpenAPI and
metrics behaviour of the gateway.

## Dashboard conversation usage

`GET /api/admin/usage` returns rolling thirty-day conversation time for the
authenticated owner, their current organisation and the deployment, each with a
customer-language breakdown. Time runs from first activation to termination,
including pauses. Waiting before activation does not count; language changes
split the elapsed interval. Responses contain aggregate seconds and coverage
metadata only and use `Cache-Control: no-store`.

Set `SSF_USAGE_DATABASE_PATH` to a writable SQLite file on persistent storage.
Both Compose definitions mount the dedicated `conversation-usage` volume at
`/var/lib/ssf-usage`; the gateway image initialises the directory for its app user.
Keep this volume across gateway and Redis recreates. SQLite schema setup is
automatic. Without a configured path, non-production processes use an in-memory
ledger; production defaults to `/var/lib/ssf-usage/usage.sqlite3` and returns 503
if it cannot be opened. There is no fallback from broken disk storage to memory.

The ledger holds only internal attribution and timing/language metadata, never
conversation content. Records expire when their end leaves the thirty-day
window. This implementation supports the existing single-gateway deployment;
multiple gateway replicas need a shared transactional store.

Clean shutdown flushes usage before closing. Startup replays retained session
metadata, including terminal sessions. After a crash or loss of canonical live
state, uncertain open projections are discarded and continuous coverage restarts;
known completed totals remain available. The dashboard explicitly marks the
window incomplete until thirty days of complete measurement are available.
Historical sessions without activation metadata cannot be backfilled reliably.
