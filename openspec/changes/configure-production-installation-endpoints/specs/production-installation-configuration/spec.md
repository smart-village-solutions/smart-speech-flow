## ADDED Requirements

### Requirement: Production endpoints belong to the installation

The canonical production deployment SHALL use explicitly configured local
settings for the frontend, API, Keycloak and Studio endpoints and the ACME
contact. It SHALL support installation-specific aliases and monitoring routes
through local ingress configuration.

#### Scenario: A second installation renders its production configuration

- **WHEN** an operator supplies the second installation's production settings
- **THEN** the core routers and public service origins use those settings
- **AND** the installation can add its own ingress routes through local configuration

#### Scenario: The installation has incomplete endpoint settings

- **WHEN** a required endpoint is absent or invalid
- **THEN** the production preflight identifies the invalid setting
- **AND** it stops before container reconciliation

### Requirement: Frontend build and deployment agree on origins

The production frontend build SHALL use the installation's declared API,
WebSocket and Keycloak origins for both browser configuration and Content
Security Policy. The deployment preflight SHALL verify that the selected
frontend artifact matches those origins.

#### Scenario: The selected frontend belongs to another installation

- **WHEN** the selected frontend image has origin metadata that differs from
  the installation configuration or has no verifiable origin metadata
- **THEN** preflight fails before container reconciliation

### Requirement: Public health probes verify the selected installation

Production health checks SHALL derive the public login and authentication
targets from the active installation configuration and support explicit
production probe overrides.

#### Scenario: Health checks run for a new installation

- **WHEN** no explicit probe override is configured
- **THEN** the public probes target the API and Keycloak of that installation
