# Production realtime checklist

Use the installation's configured frontend and API origins, an approved test account, and a test conversation. The [tester release check](runbooks/tester-release-check.md) documents the two-tenant production check and its prerequisites.

- Confirm staff sign-in and conversation creation through the selected organisation.
- Join through the guest invitation and activate the conversation after choosing a language.
- Confirm successful role-specific ticket requests and WebSocket upgrades for staff and guest. Check delivery in both directions. [Ticket and route reference](../guides/frontend-integration.md#connect-for-realtime-updates)
- Verify reconnect issues a fresh ticket and catches up on missed messages. Check the polling fallback in a controlled test.
- End the test conversation and record the installation, revision, and observed results. Keep session details and tickets out of test reports.

For failed delivery, see the [broadcast-failure runbook](runbooks/websocket-broadcast-failures.md).
