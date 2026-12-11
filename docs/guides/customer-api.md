# Guest conversation API

Use `POST /api/customer/session/activate` with `session_id` and `customer_language` to activate a conversation. Keep the guest capability for the session and send it as `X-Guest-Token` on guest requests. Write clients that can retry activation with the same token. [Frontend integration](frontend-integration.md#start-and-join-a-conversation)

The guest status endpoint is `GET /api/customer/session/{session_id}`. Use that same role-scoped prefix for `message`, `messages`, `languages`, `content/{language}`, `audio/{message_id}/{variant}.wav`, and `realtime-ticket`. Obtain a fresh realtime ticket after activation before connecting to the guest WebSocket. [Gateway routes](../../services/api_gateway/README.md#routes) · [REST response and error schemas](../../tests/gateway_contract/snapshots/openapi.json)

[Previous revision for historical reference](https://github.com/smart-village-solutions/smart-speech-flow/blob/ee5932c91584f90c051337b766f7bbedd398e190/docs/guides/customer-api.md)
