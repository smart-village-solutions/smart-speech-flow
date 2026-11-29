# Change: Configure production endpoints per installation

## Why

Havelland needs an independent SSF deployment. The canonical production
definition, frontend build inputs and operations checks currently carry
endpoints from the Kassel deployment. A deployment can consequently route
traffic to one installation while the browser or health checks use another.

## What changes

- Define one set of local production settings for the browser, API, Keycloak,
  Studio and ACME contact.
- Use those settings for Traefik, the gateway, the production frontend build
  and its Content Security Policy, and the deployment and health checks.
- Allow installation-specific aliases and monitoring routes through a local
  Traefik configuration. Retain the existing tenant ingress contract.
- Document the migration of the Kassel configuration and verify the same
  deployment inputs with a second, independent set of test hostnames.

## Scope

This change covers endpoint configuration for the canonical production
deployment. Frontend branding, editorial content, local development, Studio
tenant provisioning, and the Helsinki host installation are separate work.

Existing production installations must supply explicit endpoints before
switching to the new definition. The Kassel migration instructions will
identify the current values and any routes that must be preserved locally.
