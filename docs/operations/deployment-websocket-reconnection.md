# WebSocket reconnection during deployment

See the [production deployment and rollback procedure](production-recovery.md#controlled-activation-or-rollback) and the [production realtime checklist](WEBSOCKET_PRODUCTION_CHECKLIST.md). Clients obtain a fresh ticket and reconnect, then read the current message history. See the [realtime client contract](../guides/frontend-integration.md#connect-for-realtime-updates) and [broadcast failure runbook](runbooks/websocket-broadcast-failures.md) for diagnosis.

[Previous revision for historical reference](https://github.com/smart-village-solutions/smart-speech-flow/blob/ee5932c91584f90c051337b766f7bbedd398e190/docs/operations/deployment-websocket-reconnection.md)
