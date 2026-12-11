# Frontend integration

The API Gateway is the browser integration boundary. Use the configured API and WebSocket origins for the installation. For local development, Vite proxies `/api` and `/ws` to the gateway on port 8000. See the [frontend README](../../services/frontend/README.md) for configuration.

## Start and join a conversation

1. Staff select an organisation through the login directory and authenticate through its Keycloak realm. Send the tenant access token as `Authorization: Bearer …` on staff requests. The gateway derives the tenant from the verified issuer and checks session ownership. [Administrative access](../operations/keycloak-admin-access.md)
2. Create the conversation with `POST /api/admin/session/create`. The response contains the `session_id` and `client_url`. Use the returned URL for invitations.
3. The guest chooses a supported language and activates the conversation with `POST /api/customer/session/activate`, supplying `session_id` and `customer_language`. The SSF frontend creates a session-scoped guest token before activation so it can reuse the same token on a retry. If activation returns a `guest_token`, retain that value for the session. Send it as `X-Guest-Token` on subsequent guest requests. [Guest session client](../../services/frontend/src/domain/session/session.repository.ts)
4. Use role-scoped routes for messages, audio, and history. Staff routes are under `/api/admin/session/{session_id}` and guest routes are under `/api/customer/session/{session_id}`. [Gateway routes](../../services/api_gateway/README.md#routes)

## Send and read messages

Use `POST …/message` with JSON fields `text`, `source_lang`, and `target_lang` for text. For audio, send multipart fields `file`, `source_lang`, and `target_lang`. The route determines the sender role. Use `GET …/messages` for message history. The supported-language endpoint and session content supply the available choices. [REST contract](../../tests/gateway_contract/snapshots/openapi.json) · [Message client](../../services/frontend/src/domain/message/message.repository.ts)

## Connect for realtime updates

| Participant | Ticket request | WebSocket URL path |
| --- | --- | --- |
| Staff | `POST /api/admin/session/{session_id}/realtime-ticket` with the bearer token and JSON body `{"transport":"websocket"}` | `/ws/admin/{session_id}?ticket=…` |
| Guest | `POST /api/customer/session/{session_id}/realtime-ticket` after activation with the guest token | `/ws/customer/{session_id}?ticket=…` |

Use each ticket once and request a new ticket when reconnecting. Use `wss://` for HTTPS installations, answer `heartbeat_ping` with `heartbeat_pong`, and reconcile message history after reconnecting. The polling fallback uses the same role-scoped session prefixes. [Realtime architecture](../architecture/websocket-architecture.md) · [Browser transport](../../services/frontend/src/core/realtime/WebSocketTransport.ts)
