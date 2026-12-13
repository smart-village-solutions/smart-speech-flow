# Multi-stage Dockerfile for React SPA
# Stage 1: Build the application
FROM node:24-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies with peer-dependency compatibility, then restore the
# required esbuild binary explicitly after disabling install scripts.
RUN npm ci --legacy-peer-deps --ignore-scripts \
 && npm rebuild esbuild

# Copy only the files required for the SPA build
COPY src ./src
COPY public ./public
COPY index.html ./
COPY eslint.config.js ./
COPY tsconfig.app.json ./
COPY tsconfig.json ./
COPY tsconfig.node.json ./
COPY vite.config.ts ./
COPY security ./security
COPY branding ./branding

# Vite replaces these values while compiling the static SPA. Runtime
# environment variables in the Nginx container cannot change the bundle.
ARG VITE_API_BASE_URL
ARG VITE_WS_BASE_URL
ARG VITE_KEYCLOAK_URL
ARG VITE_KEYCLOAK_CLIENT_ID
ARG VITE_BRAND=ssf
ARG VITE_APP_NAME="Smart Speech Flow"
ARG SSF_BRANDING_PROFILE=ssf
ARG SSF_REQUIRE_LEGAL_LINKS=0
# An installation awaiting CSP acceptance can explicitly build in report-only mode.
ARG SSF_CSP_MODE=enforce

# Never produce a deployable image that sends browser traffic to localhost.
RUN if [ -z "${VITE_API_BASE_URL}" ] || [ -z "${VITE_WS_BASE_URL}" ]; then \
      echo >&2 "VITE_API_BASE_URL and VITE_WS_BASE_URL must be set"; \
      exit 1; \
    fi \
 && api_base_url_lower="$(printf '%s' "${VITE_API_BASE_URL}" | tr '[:upper:]' '[:lower:]')" \
 && ws_base_url_lower="$(printf '%s' "${VITE_WS_BASE_URL}" | tr '[:upper:]' '[:lower:]')" \
 && case "${api_base_url_lower}" in \
      *localhost*|*127.0.0.1*) echo >&2 "VITE_API_BASE_URL must not target localhost"; exit 1 ;; \
    esac \
 && case "${ws_base_url_lower}" in \
      *localhost*|*127.0.0.1*) echo >&2 "VITE_WS_BASE_URL must not target localhost"; exit 1 ;; \
    esac

# The policy comes from the same build values the bundle is compiled with (#620),
# and runs first so a bad value fails before the long build.
RUN VITE_API_BASE_URL="${VITE_API_BASE_URL}" \
    VITE_WS_BASE_URL="${VITE_WS_BASE_URL}" \
    VITE_KEYCLOAK_URL="${VITE_KEYCLOAK_URL}" \
    SSF_CSP_MODE="${SSF_CSP_MODE}" \
    node security/writeSecurityHeaders.ts /app/security-headers.conf

# Build the application
RUN case "${SSF_BRANDING_PROFILE}" in \
      ssf) ;; \
      kassel|local) cp "branding/${SSF_BRANDING_PROFILE}/installation.json" src/app/config/installation.json \
        && if [ -d "branding/${SSF_BRANDING_PROFILE}/public" ]; then \
          cp -R "branding/${SSF_BRANDING_PROFILE}/public/." public/; \
        fi ;; \
      *) echo >&2 "Unknown SSF_BRANDING_PROFILE"; exit 1 ;; \
    esac
RUN VITE_API_BASE_URL="${VITE_API_BASE_URL}" \
    VITE_WS_BASE_URL="${VITE_WS_BASE_URL}" \
    VITE_KEYCLOAK_URL="${VITE_KEYCLOAK_URL}" \
    VITE_KEYCLOAK_CLIENT_ID="${VITE_KEYCLOAK_CLIENT_ID}" \
    VITE_BRAND="${VITE_BRAND}" \
    VITE_APP_NAME="${VITE_APP_NAME}" \
    SSF_REQUIRE_LEGAL_LINKS="${SSF_REQUIRE_LEGAL_LINKS}" \
    npm run build

# Stage 2: Serve with non-root Nginx
FROM nginxinc/nginx-unprivileged:alpine

USER root
# Require patched Alpine packages in the Nginx runtime.
RUN apk add --no-cache \
      'brotli-libs>=1.2.1-r0' \
      'busybox-binsh>=1.37.0-r32' \
      'busybox>=1.37.0-r32' \
      'curl>=8.23.0-r0' \
      'libcrypto3>=3.5.10-r0' \
      'libcurl>=8.23.0-r0' \
      'libexpat>=2.10.0-r0' \
      'libssl3>=3.5.10-r0' \
      'libxml2>=2.13.9-r5' \
      'libxslt>=1.1.43-r4' \
      'musl-utils>=1.2.6-r3' \
      'musl>=1.2.6-r3' \
      'ssl_client>=1.37.0-r32' \
      'zlib>=1.4-r0'
USER 101

ARG VITE_API_BASE_URL
ARG VITE_WS_BASE_URL
ARG VITE_KEYCLOAK_URL
ARG VITE_APP_NAME
ARG SSF_BRANDING_PROFILE
ARG SSF_REQUIRE_LEGAL_LINKS
LABEL com.smartvillage.ssf.api-origin="${VITE_API_BASE_URL}" \
      com.smartvillage.ssf.websocket-origin="${VITE_WS_BASE_URL}" \
      com.smartvillage.ssf.auth-origin="${VITE_KEYCLOAK_URL}" \
      com.smartvillage.ssf.display-name="${VITE_APP_NAME}" \
      com.smartvillage.ssf.branding-profile="${SSF_BRANDING_PROFILE}" \
      com.smartvillage.ssf.required-legal-links="${SSF_REQUIRE_LEGAL_LINKS}"

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/security-headers.conf /etc/nginx/snippets/security-headers.conf

# Copy built files from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Expose non-privileged port
EXPOSE 8080

# Health check (use IPv4 explicitly)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://127.0.0.1:8080/health || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
