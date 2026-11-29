## ADDED Requirements

### Requirement: Installation-specific presentation

The shared SSF frontend and gateway SHALL use neutral presentation defaults.
Frontend builds SHALL accept the installation's display name, fallback assets
and legal destinations. Valid display content from Studio SHALL take precedence
where Studio supplies the field. Tenant display names remain subject to the
existing visibility requirement.

#### Scenario: Studio is unavailable on the first load

- **WHEN** a browser opens an installation before any Studio content is cached
- **AND** Studio cannot supply the content
- **THEN** the browser shows the selected installation fallback with no content
  from another installation

#### Scenario: A neutral login is provisioned

- **WHEN** an installation provisions its login realm without a custom theme
- **THEN** the login uses the default Keycloak theme
- **AND** it does not use assets from the Kassel theme

## MODIFIED Requirements

### Requirement: Legal links on every page

Every production page SHALL link to the installation's imprint and privacy
policy and, when provided, the accessibility statement. The production
installation configuration SHALL provide fallback imprint and privacy URLs.
On conversation screens the links SHALL sit in a row below the microphone row.

#### Scenario: Conversation screen

- **WHEN** a guest is on the conversation screen
- **THEN** the legal links are visible below the microphone row

#### Scenario: Accessibility statement absent

- **WHEN** neither installation content nor the installation's bundled fallback
  has an accessibility statement URL
- **THEN** that link is omitted

#### Scenario: Invalid legal URL from Studio

- **WHEN** installation content has no valid URL for a legal link and the
  bundled fallback has one
- **THEN** the bundled URL is linked
