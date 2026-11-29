# Change: Externalize SSF installation branding

## Why

An independent SSF installation currently inherits Kassel display names,
graphics and legal fallback links even when the neutral visual brand is
selected. Some are visible before Studio content loads. Others appear on
paths such as the start page footer and Keycloak login.

## What changes

- Give shared SSF builds neutral names, default text and browser assets.
- Load supported editorial fields, logos and legal links through the existing
  Studio content routes. Supply installation-specific initial and fallback
  values through an explicit local deployment profile.
- Provide a Kassel migration profile that retains the current branding and
  asset URLs. Keep the Kassel Keycloak theme available as an explicitly selected
  installation artifact.
- Verify that the shared build and a second installation do not expose Kassel
  fallback content on first paint, while Studio is unavailable, or on login.

This change covers SSF application and Keycloak build inputs. Customer copy,
legal URLs and artwork for the live Havelland deployment will come from its
installation owners. Studio provisioning and production rollouts are separate
operations.
