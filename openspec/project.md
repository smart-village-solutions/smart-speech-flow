# Project context

Smart Speech Flow supports multilingual conversations between public-service staff and guests. The project includes the React frontend, API Gateway, inference services, and operational integration with SVA Studio and Keycloak. [Project overview](../README.md) · [System architecture](../docs/architecture/SYSTEM_ARCHITECTURE.md)

## Technical baseline

- The FastAPI gateway coordinates REST, WebSocket and polling traffic, tenant and session access, and the speech pipeline. Its container uses Python 3.15. Development and inference service locks use Python 3.12. [Developer guide](../docs/DEVELOPER_GUIDE.en.md)
- The pipeline uses Whisper, M2M100, and Piper plus MMS-TTS for Amharic. Optional translation refinement is environment-specific. The Compose inference services require NVIDIA GPU access. [Model reference](../docs/architecture/models.md)
- Redis stores live conversation state in memory. Delivery audio uses tmpfs. Encrypted recording of selected sections uses a separate storage and retention system. [Data lifecycle](../docs/architecture/SYSTEM_ARCHITECTURE.md#data-lifecycle)
- Traefik routes installation-specific origins. Operators use the pinned production Compose definition and internal monitoring stack. [Production installation](../docs/operations/runbooks/production-installation-configuration.md)

## Conventions

- Use feature branches, Conventional Commits, pull request review, and automated checks. The production deployment has its own promotion workflow. [Contributing](../CONTRIBUTING.md)
- Follow the configured formatting and lint checks. Use type hints and structured request or response models where appropriate. [Code quality](../docs/testing/code-quality.en.md)
- Use the appropriate unit, contract, integration, or load tests for the change. CI runs a hermetic test subset. Model and full-system checks require the relevant local or test deployment dependencies. [Testing guide](../docs/testing/TESTING_GUIDE.md)
- Follow the [OpenSpec workflow](AGENTS.md) for new capabilities, breaking changes, and architectural changes. The [project language policy](../AGENTS.md#project-language-policy) applies to documentation, issues, and pull requests.

## Domain terms and constraints

- The `admin` participant is an authenticated staff member who owns the conversation. The `customer` participant is the invited guest. Reserve *client* for the technical client.
- Sessions move from pending to active to terminated. Staff and guests use role-scoped routes and single-use realtime tickets. [Session lifecycle](../docs/architecture/session-flow.md) · [Frontend integration](../docs/guides/frontend-integration.md)
- The gateway accepts text and audio inputs. Its upload limits are 200 seconds and 32 MiB. The browser microphone limit is configured separately. Available conversation languages and voices depend on the installation. [Audio validation](../services/api_gateway/audio_processing.py)
- Treat accessibility and privacy as product requirements. Record evidence about the tested installation and users. [Accessibility and fairness evidence](../docs/architecture/models.md#accessibility-fairness-and-known-limitations)
