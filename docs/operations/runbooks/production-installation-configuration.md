# Production installation configuration

Set the following values in the protected `.env` in the repository root on
each production host. Copy `deploy/production/production.env.example` for a
new installation and fill in its remaining settings and secrets before use.

| Setting | Purpose |
| --- | --- |
| `SSF_FRONTEND_HOST` | Public browser host and gateway origin for join links, CORS and WebSocket handshakes |
| `SSF_API_HOST` | Public HTTPS API and WSS host |
| `SSF_AUTH_HOST` | Public Keycloak host used by the gateway and browser |
| `SSF_STUDIO_HOST` | Studio host serving runtime configuration and the login directory |
| `STUDIO_RUNTIME_CONFIGURATION_BASE_URL` | Optional direct Studio origin for the gateway's internal requests, for example `http://studio-app:3000` on a shared private Docker network |
| `SSF_ACME_EMAIL` | Certificate contact for Traefik |
| `GRAFANA_ADMIN_PASSWORD` | Required Grafana bootstrap password. Set a unique secret in the protected production environment before validating or applying Compose. |
| `SSF_FRONTEND_IMAGE` | Locally available frontend release tag or image digest |
| `SSF_KEYCLOAK_IMAGE` | Locally available Keycloak release tag or image digest |
| `SSF_DISPLAY_NAME` | Public display name used by the web bundle and gateway. Defaults to Smart Speech Flow |
| `SSF_BRANDING_PROFILE` | Frontend asset and fallback profile. Defaults to `local` for production |

On an existing Grafana installation, changing the bootstrap password in
Compose does not rotate the password of the administrator account stored in
Grafana. Verify the existing account separately.

Use bare DNS names for the four host settings and distinct frontend, API and
Auth names. Set
`STUDIO_RUNTIME_CONFIGURATION_BASE_URL` when Studio's internal routes require
direct access. It defaults to `https://${SSF_STUDIO_HOST}`. Set
`STUDIO_RUNTIME_TOKEN_URL` to the full OAuth endpoint for the installation's
Studio root realm and set its client credentials separately. Publish the Studio
route as part of the Studio deployment. Give production DNS and TLS time to
become available before running the public checks.

The health check uses the installation's Auth root and API login directory.
`SSF_AUTH_SMOKE_URL` and `SSF_LOGIN_DIRECTORY_SMOKE_URL` can explicitly
select different probe URLs. Traefik still reads installation aliases and
Studio tenant routers from `traefik/dynamic`. Put installation routes in a
dedicated YAML file in that directory so they can be managed separately from
Studio's files. Verify DNS for any local ACME-enabled route before adding it.

## Change the text translation rate limit

Set `SSF_TEXT_TRANSLATION_REQUESTS_PER_MINUTE` to a positive integer in the
installation's protected production `.env`. The default is six requests per
rolling minute per client IP. The Havelland setting is
`SSF_TEXT_TRANSLATION_REQUESTS_PER_MINUTE=10`.

With an image containing this setting, recreate the gateway from the
production checkout using the standard production Compose configuration.

```bash
source scripts/lib/production-common.sh
production_compose up -d --no-deps --force-recreate api_gateway
```

The gateway can briefly interrupt connections while Compose recreates it.
The gateway starts with an empty rate-limit window.

## Build and verify the frontend

Choose a new, versioned `prod-...` tag in `SSF_FRONTEND_IMAGE` for a local
build. Run the script from the matching release source. It uses one set of
origins for the Vite bundle, CSP and image labels. The deployment check also
accepts a prebuilt image selected by digest when it has the matching labels.

```bash
scripts/build-production-frontend.sh
scripts/deploy-production.sh --check
```

For a new installation, copy
`services/frontend/branding/installation.json.example` to
`services/frontend/branding/local/installation.json` and replace the example
legal URLs with the approved public HTTPS destinations. The production build
requires an imprint and a privacy URL for use during a Studio outage. The
accessibility URL, logos and browser icon overrides are optional. Store local
images in `services/frontend/branding/local/public/` and enter their root-relative
paths in the profile. The local profile is ignored by Git and packaged into
the frontend image. Keep a protected copy with the installation configuration.

Studio provides the start, login, staff and guest texts and can supply logos,
icons and legal links through its existing content contract. The local profile
provides the initial page presentation and fallbacks. Serve Studio media through
the frontend origin when enforcing CSP. The production image enforces CSP by
default. Build with `--build-arg SSF_CSP_MODE=report-only` until the installation's
iPad and media checks are complete. Retain the release image and record
the deployment using the
[frontend bundle integrity runbook](frontend-bundle-integrity.md) where the
installation is monitored.

## Build Keycloak

Build and select the versioned neutral Keycloak image for an independent
installation. Use the default Keycloak theme when provisioning its realms.

```bash
docker build --file services/keycloak/Dockerfile --target production \
  --tag ssf-keycloak:prod-26.8.1-neutral .
```

Set `SSF_KEYCLOAK_IMAGE` to that tag. The explicit `kassel` build target packages
the Kassel theme for realms which select `kasseldialog`.

## Common runtime baseline

Use one application source revision for Kassel and Havelland. The frontend build
takes each installation's origins and branding profile. Build the gateway from
the same checkout using `services/api_gateway/Dockerfile` with the repository
root as the build context. The baseline deployed at both sites is `4fb1b9c5`.
Compose image references and release manifests on each host identify its
promoted images.

The following versions are the target for the next coordinated infrastructure
release.

| Component | Target | Verification before promotion |
| --- | --- | --- |
| Keycloak | [26.8.2](https://www.keycloak.org/docs/26.8.2/upgrading/) | Build the assurance mapper against the pinned server base. Verify login, logout, and the recording token exchange. Package each site's theme in its image. Follow the 26.8.2 recreate upgrade instructions. |
| Application and Keycloak PostgreSQL | [17.12](https://www.postgresql.org/docs/release/17.12/) | Check the cumulative minor release notes and affected indexes. Verify a full backup and restore and preserve each database volume. |
| Redis | [7.4.12](https://github.com/redis/redis/releases/tag/7.4.12) | Verify retained sessions and realtime reconnects against the installation's Redis configuration. |
| Traefik | [3.7.22](https://github.com/traefik/traefik/releases/tag/v3.7.22) | Kassel and Havelland both reported 3.7.22 after the staged update on 2026-12-13. Verify HTTPS, ACME, aliases, monitoring routes and WebSocket traffic after updating each installation. |
| Grafana | [12.4.17](https://github.com/grafana/grafana/releases/tag/v12.4.17), Ubuntu image | Before promotion, back up SQLite and validate dashboard rendering, data-source queries, alert configuration and API backup access. Keep the matching pre-upgrade SQLite backup with the previous image for recovery. |
| Loki | [3.7.11](https://github.com/grafana/loki/releases/tag/v3.7.11) | Restore a copy of the 2.9.3 store and rehearse the [index and schema upgrade](https://grafana.com/docs/loki/latest/setup/upgrade/), then query history and newly ingested logs. |
| Promtail replacement | [Grafana Alloy 1.22.1](https://github.com/grafana/alloy/releases/tag/v1.22.1) | Verify Docker discovery, container labels, Loki ingestion and collector alerts with synthetic logs. Keep the Promtail state during the cutover. |
| Prometheus | [3.17.0](https://github.com/prometheus/prometheus/releases/tag/v3.17.0) | Validate the scrape and alert configuration, then verify every active target and rule group. |
| node-exporter | [1.13.1](https://github.com/prometheus/node_exporter/releases/tag/v1.13.1) | Compare filesystem and node metrics on the host before promotion. |
| vLLM | 0.30.0, digest `sha256:8a69ffad015f138d7170c4ddc429e230a3bc1c1719f67e14324749df200a4b90` | Keep the shared registry reference and verify model loading and inference with each installation's configured model. |
| ASR, translation, TTS | Rebuild from one source revision and the same pinned dependencies, including `filelock==4.2.1` for the current locks | Verify the package versions and run speech inference and the Studio text translation probe where enabled. Keep model choices in installation configuration. |

Registry index digests for the common infrastructure targets:

- Keycloak `quay.io/keycloak/keycloak@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3`
- PostgreSQL `postgres@sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73`
- Redis `redis@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe`
- Traefik `traefik@sha256:bf60d74737622fa3afae634d6d438eb3504befd8c31ea0d89728455e66f57cc2`
- Loki `grafana/loki@sha256:4c86f2ad5003304c8da84d29da2279b04eb999d716f8089c88e4fa4a44b0781e`
- Alloy `grafana/alloy@sha256:74a1164f67d9ca7aa08e2d83cbe757bfcc1347376f89b90ac41ab1b668881ee9`
- Prometheus `prom/prometheus@sha256:a6f2ddb4d32d78318cb4b13444db5bc15121785be19b74599ae1067a9a20761c`
- node-exporter `prom/node-exporter@sha256:7296504d4ada44b7d7ab4431e27e9f9900d8488f8d55842f4b12ae2704e16dfe`

Kassel runs Grafana 12.4.17 Ubuntu. On 2026-12-13, its production SQLite
integrity check passed, the backup API listed four dashboards, and ClickHouse,
Loki, and Prometheus each passed a data-source health check. External access
was denied outside the operator VPN. Prometheus 3.17.0, node-exporter 1.13.1,
and OpenTelemetry Collector 0.167.0 were verified with historical time series
and the previously healthy scrape targets. Keep the Promtail-to-Alloy cutover
in a separate maintenance step and verify historical reads and new ingestion.

Scan each production image for the host architecture, including
installation-specific builds, and review the report before promotion.

Apply platform updates independently of recording activation. Keep the last
known-good images and their matching configuration for recovery.

## Gateway network access

Public gateway traffic enters through Traefik over HTTPS. Keep the gateway's
container port on the shared Docker network. If local diagnostics require a
host port, bind it to `127.0.0.1` or `::1`. The deployment check validates the
rendered Compose configuration, including installation overrides, before
starting services.

## Migrate Kassel to the explicit settings

Add these values to the host's existing `.env`.

```dotenv
SSF_FRONTEND_HOST=dialog.kassel.de
SSF_API_HOST=api.dialog.kassel.de
SSF_AUTH_HOST=auth.dialog.kassel.de
SSF_STUDIO_HOST=studio.dialog.kassel.de
SSF_ACME_EMAIL=admin@smart-village.solutions
SSF_LOGIN_DIRECTORY_SMOKE_URL=https://ssf.smart-village.solutions/api/login/tenants
SSF_DISPLAY_NAME=KasselDIALOG
SSF_BRANDING_PROFILE=kassel
SSF_KEYCLOAK_IMAGE=ssf-keycloak:prod-replace-with-current-kassel-release
```

Production derives `KEYCLOAK_BASE_URL` and the default Studio runtime origin
from the new host values. Keep the existing Studio token URL and credentials.
Set `SSF_KEYCLOAK_IMAGE` to the approved release running on the Kassel host.
Select a versioned frontend image built
with the new metadata for origins, display name, branding profile and legal
fallback. The previous Kassel image is recorded in `known-good-images.lock` for
recovery with its matching Compose revision.

Review `deploy/production/kassel-traefik.yml.example` against all active
routers for the installation before the guarded apply. The two public API
routers exclude metrics, API documentation and WebSocket monitoring. Continue
scraping `api_gateway:8000` from Prometheus over the Docker network. Keep the
Prometheus interface on that network and remove any previous public router
for it. Liveness remains public at `/health`. The aggregate WebSocket probe is
available on the internal gateway listener.

An existing installation can publish the API alias, Prometheus and Grafana
through Docker service labels instead of the file provider. Check the
running router rules and the effective Compose configuration. Remove the
previous public monitoring labels as part of the guarded configuration
change and verify that no parallel alias rule exposes metrics or API docs.
Updating the dynamic file alone leaves existing Docker routers in place.

Both public API hosts apply a 33 MiB request limit to conversation session
POSTs. Traefik uses a RAM-backed `/tmp` for the request buffer. The gateway's
smaller JSON limit still applies, and the proxy leaves WebSocket upgrades
and other GET responses outside the buffering route.

Use the Grafana route with Traefik 3 and replace the example loopback ranges
with the approved operator VPN CIDRs. Grafana still requires its own login.
After applying, verify the frontend, API, Auth, API alias, internal scrape and
Grafana access from an approved operator client. Verify that an external client
cannot reach the restricted routes. Keep the previous matching deployment,
configuration and image available for rollback.

## Somali text and speech output for Kassel

Build the Kassel TTS image with `--build-arg SSF_SOMALI_ENABLED=1` after confirming the installation's rights for the pinned MMS checkpoint. Set `SSF_SOMALI_ENABLED=1` and `SSF_SOMALI_TENANT_ID=tenant-kassel` in the protected installation configuration. The flag must reach both TTS and the API gateway.

Deploy and verify the TTS image before enabling Somali in the gateway catalogue. Once `/api/languages/supported` returns `so`, add Soomaali to the Kassel Studio template with reviewed guest text and feedback wording, then verify the effective tenant language list. Verify keyboard input and Somali playback with a synthetic conversation. For rollback, disable Somali for the tenant in Studio and restore the previous matching gateway, frontend and TTS images and deployment configuration.
