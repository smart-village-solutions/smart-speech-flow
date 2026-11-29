## 1. Production configuration

- [x] 1.1 Define required installation endpoint settings in the production
  environment example and wire them into the canonical Compose file.
- [x] 1.2 Provide local configuration for optional ingress aliases and
  monitoring routes while preserving Studio-managed tenant routers.
- [x] 1.3 Read the effective installation endpoints in deployment and health
  checks and preserve ACME validation and explicit probe overrides.

## 2. Frontend configuration

- [x] 2.1 Supply installation origins to the frontend build and CSP generator
  from the same production inputs used by Compose.
- [x] 2.2 Record the frontend image's origin metadata and reject a missing or
  mismatched artifact before container reconciliation.

## 3. Migration and verification

- [x] 3.1 Document required settings, build inputs and the Kassel migration,
  including existing aliases, monitoring and probe targets.
- [x] 3.2 Test the Kassel and independent profiles, missing and invalid input,
  a mismatched frontend artifact, and installation-specific health probes.
- [x] 3.3 Run the affected deployment and frontend checks.
