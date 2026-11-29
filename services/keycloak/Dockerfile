# Keycloak 26.8.1, pinned by digest.
FROM quay.io/keycloak/keycloak@sha256:a78d6b79572168cb25886b80a8b5b8d4ed4390743e3eecb810538683e209dd6b AS builder

RUN /opt/keycloak/bin/kc.sh build --db=postgres --health-enabled=true

FROM quay.io/keycloak/keycloak@sha256:a78d6b79572168cb25886b80a8b5b8d4ed4390743e3eecb810538683e209dd6b AS neutral

COPY --from=builder /opt/keycloak/ /opt/keycloak/
USER 1000

FROM neutral AS kassel
COPY services/keycloak/theme /opt/keycloak/themes/kasseldialog/
COPY services/keycloak/login-relief.css /opt/keycloak/themes/kasseldialog/login/resources/css/login-relief.css
COPY services/frontend/src/ui/styles/theme.css /opt/keycloak/themes/kasseldialog/login/resources/css/theme.css
COPY services/frontend/branding/kassel/public/assets/Logo.png /opt/keycloak/themes/kasseldialog/login/resources/img/header-logo.png
COPY services/frontend/branding/kassel/public/assets/Foerdermittelgeber.png /opt/keycloak/themes/kasseldialog/login/resources/img/footer-funding.png
COPY services/frontend/branding/kassel/public/assets/Stadt.png /opt/keycloak/themes/kasseldialog/login/resources/img/footer-city.png
COPY services/frontend/public/fonts/Inter-Variable.woff2 /opt/keycloak/themes/kasseldialog/login/resources/fonts/Inter-Variable.woff2

FROM neutral AS production
