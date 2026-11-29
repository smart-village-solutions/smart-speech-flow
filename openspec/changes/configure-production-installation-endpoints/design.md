# Design

## Configuration ownership

Use the existing production `.env` file on each host. Extend the checked-in
example with placeholders for the required frontend, API, Keycloak and Studio
hostnames and the ACME contact. Store the actual values alongside the existing
protected deployment configuration. Keep the Studio OAuth token URL and
credentials as explicit inputs. The token URL has a realm-specific path.

Derive the public HTTPS origins and the API WebSocket origin from the same
hostnames. Use these values for Traefik's core routers, the gateway's
`CLIENT_BASE_URL`, `KEYCLOAK_BASE_URL` and Studio runtime base URL, and
Keycloak's public hostname. Preserve the current HTTPS and WebSocket origin
checks. Keep historical API aliases and public monitoring routes in local
Traefik configuration where required. The base deployment keeps monitoring
services available internally. The existing Studio-owned tenant router
directory and provider boundary continue to work.

## Frontend artifact and checks

Keep Vite's existing build-time configuration. A frontend image is built for
one installation from the corresponding API, WebSocket and Keycloak origins.
The existing CSP generator receives those same inputs. Associate the selected
frontend image with verifiable build metadata for those origins. A change to
these origins requires the corresponding frontend artifact.

Preflight validates the declared endpoints, their effective routing and the
frontend artifact before Compose reconciles containers. Report the setting or
route that failed without exposing secrets. Retain the current ACME DNS check.
Derive public health probe targets from the selected installation, including
any explicit probe override required to preserve Kassel operations.

## Migration and verification

For Kassel, stage the new settings and verify that the rendered origins, core
routes, local aliases, monitoring routes and probe endpoints match the existing
deployment before a later rollout. For the second profile, use reserved test
domains and stub DNS in automated tests. Verify that its build and health
checks use only the configured installation endpoints and that a mismatched
frontend artifact is rejected. Use the same backend source and production base
for both profiles.
