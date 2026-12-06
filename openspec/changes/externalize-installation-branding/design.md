# Design

## Default and installation profile

Keep common interface translations and the neutral Smart Speech Flow display
name in the source. Resolve the public installation name once from a local
build input used by both Vite's initial HTML and the translation catalogue
references. Pass the same name to the gateway through its existing
`SSF_DISPLAY_NAME` setting. For fallback text that contains the product name,
reuse the translation catalogue's name interpolation and keep editorial
customer copy in Studio or the explicit installation profile.

Compile optional, non-secret fallback properties into the frontend image.
They include the display name, local logo and icon paths, footer logos with
alternative text, and legal URLs. Keep customer assets outside the default
frontend public directory and package only the assets selected for the image.
Keep the existing public Kassel asset paths in the Kassel build for Studio
content that points to those paths. The neutral build uses the bundled SSF logo, a
neutral icon, and renders a footer logo row only when the selected profile
provides logos.

## Studio and authentication

Reuse Studio content and the existing cache. Where Studio provides an
installation or tenant field, it takes precedence over the safe local
fallback. Where it does not provide a field, such as the static document title
or funding-logo row, the local deployment profile owns it. Use the existing
URL validation for legal links. Require imprint and privacy URLs in the
production profile so they remain available when Studio is unreachable.

Keep Kassel's Keycloak theme and its assets available for the Kassel image and
realm. Neutral builds use the default Keycloak theme unless their installation
explicitly selects another. Keycloak realm and client provisioning continue to
belong to Studio.

## Migration and verification

Provide a Kassel reference profile and document the production inputs for
another installation. Verify names, icons, header and footer, legal links,
and login branding in the default and configured builds. Exercise fresh
Studio data, unavailable Studio data, and partial content. Verify the asset
paths used by the Kassel migration profile before any production rollout.
