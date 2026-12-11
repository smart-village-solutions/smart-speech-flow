# Smart Speech Flow documentation

Start with the [project overview](../README.md) for the conversation workflow, capabilities, and known limitations.

## Product and rollout

- [Public product vision](PRODUCT_VISION.md) and [strategic product roadmap](PRODUCT_ROADMAP.md) describe the target state and priorities.
- [Delivery roadmap](../ROADMAP.md) explains the October 2026 delivery snapshot and links to the operational status source.
- [KasselDIALOG overview for partners and testers (German)](guides/kasseldialog-one-pager-project-partners-and-testers.md) and [information and training material (German)](guides/kasseldialog-information-and-training-foundation.md) describe local rollout preparation.
- [KasselDIALOG user guide draft (German)](user-guide/README.md) contains the source material and publication checks.

## Development and integration

- [Developer guide](DEVELOPER_GUIDE.en.md) covers local setup, dependency locking, testing, and development practices.
- [System architecture](architecture/SYSTEM_ARCHITECTURE.md) explains service boundaries, data flow, and operational dependencies.
- [Frontend integration](guides/frontend-integration.md) explains authentication, session routes, and realtime tickets. See also the [frontend README](../services/frontend/README.md), [gateway reference](../services/api_gateway/README.md), and [REST contract](../tests/gateway_contract/snapshots/openapi.json).
- [AI models and known limitations](architecture/models.md) documents models, licences, evaluation findings, and open accessibility and fairness questions.
- [Studio control plane](architecture/sva-studio-control-plane.md) describes the administrative boundary. The [Studio inventory](architecture/sva-studio-ssf-inventory.md), [user stories](guides/sva-studio-ssf-user-stories.md), and [function checks](guides/sva-studio-ssf-function-checks.md) record the Kassel configuration and acceptance work.
- [Code quality](testing/code-quality.en.md) and [contributing](../CONTRIBUTING.md) cover checks and review.

## Deployment and operations

- [Production installation](operations/runbooks/production-installation-configuration.md), [deployment security](deployment/SECURITY.md), and [frontend bundle integrity](operations/runbooks/frontend-bundle-integrity.md).
- [Production recovery, backups, and rollback](operations/production-recovery.md).
- [Service-down alerts](operations/runbooks/service-down-alerts.md), [WebSocket broadcast failures](operations/runbooks/websocket-broadcast-failures.md), and [Keycloak operations](operations/runbooks/keycloak-operations.md).
- [Recording design draft](architecture/recording-mode.md), [archive storage setup](operations/runbooks/archive-storage-deployment.md), [recording keys](operations/runbooks/recording-keys-deployment.md), [retention](operations/runbooks/recording-retention-deployment.md), and [revocation](operations/runbooks/recording-revocation.md).
- [ClickHouse operations](operations/runbooks/clickhouse-operations.md), [feedback database setup](operations/runbooks/feedback-database-deployment.md), and [conversation quality KPIs](operations/conversation-quality-kpis.en.md) ([German](operations/conversation-quality-kpis.md)).

## Testing and release evidence

- [Testing guide](testing/TESTING_GUIDE.md), [user testing strategy](testing/USER_TESTING_STRATEGY.md), and [tester release check](operations/runbooks/tester-release-check.md).
- [Audio browser test matrix](testing/AUDIO_RECORDING_TEST_MATRIX.md) lists scenarios and accessibility checks. [Integration test status](testing/INTEGRATION_TESTS_STATUS.md) explains how to verify the current revision.
- [Architecture decisions](adr/), [meeting notes](meeting-notes/), [design and implementation plans](superpowers/), and [historical reports](archive/) provide context for previous decisions and tests.

See the [project language policy](../AGENTS.md#project-language-policy) for documentation changes.
