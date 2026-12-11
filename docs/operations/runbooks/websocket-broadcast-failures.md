# WebSocket broadcast failures

`WebSocketBroadcastFailureRateHigh` fires when the five-minute broadcast failure ratio exceeds 1% for two minutes. Check the currently deployed rules and the time window of the alert. [Prometheus alert rules](../../../monitoring/alert_rules.yml)

## Diagnose the affected path

1. Confirm the affected installation and time window. Check whether failures began after a deployment, a gateway restart, or a routing change.
2. In the installation's authorised Prometheus or Grafana view, compare successful and failed broadcasts with active WebSocket connections:

   ```promql
   rate(websocket_broadcast_failure_total[5m])
   rate(websocket_broadcast_total[5m])
   rate(websocket_broadcast_messages_failed_total[5m])
   websocket_connections_active
   ```

3. From the production checkout, inspect gateway health and relevant logs:

   ```bash
   source scripts/lib/production-common.sh
   production_compose ps api_gateway
   production_compose logs --since 15m --tail 200 api_gateway
   ```

4. If connections fail to open, check the browser origin, the role-specific ticket request, and the WebSocket upgrade. A reconnect needs a fresh ticket. If sockets open and messages are missing, compare the realtime result with the REST message history and polling fallback. [Frontend integration](../../guides/frontend-integration.md)

## Confirm recovery

Verify both directions in an approved test conversation, end the conversation, and confirm the failure rate returns to its normal range. If a reviewed rollback is required, use the [production recovery procedure](../production-recovery.md#controlled-activation-or-rollback). Include the affected installation, release, time window, and checks in the incident record.
