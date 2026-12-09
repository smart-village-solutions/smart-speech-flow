# Documentation Index

Welcome to the Smart Speech Flow Backend documentation! This guide helps you find the right documentation for your needs.

## 📚 Quick Navigation

### For Developers
- [English Developer Guide](DEVELOPER_GUIDE.en.md) - Local setup, architecture, API integration, WebSockets, and quality workflow
- [Product Vision](PRODUCT_VISION.md) - Product purpose, positioning and target state
- [Internal Product Vision](PRODUCT_VISION_INTERNAL.md) - Strategic platform, operating-model, and business vision
- [Product Roadmap](PRODUCT_ROADMAP.md) - Path from the current MVP to the product vision
- [Architecture Overview](architecture/SYSTEM_ARCHITECTURE.md) - System design and components
- [AI models and known limitations](architecture/models.md#accessibility-fairness-and-known-limitations) - Model evaluations, language-specific behavior, and accessibility and fairness evidence
- [Roles and Permissions](architecture/roles-and-permissions.md) - Target model for multi-tenant roles and authorization
- [Customer Journey](architecture/customer-journey.md) - Tenant lifecycle from onboarding through decommissioning
- [SVA Studio Control Plane](architecture/sva-studio-control-plane.md) - Canonical SSF administrative boundary, first delivery scope, and later-stage limits
- [SSF and KasselDIALOG in SVA Studio](architecture/sva-studio-ssf-inventory.md) - Administration pages, shared Studio functions, integrations, Kassel checks and open acceptance work as of 2 December 2026
- [SSF and KasselDIALOG user stories in SVA Studio](guides/sva-studio-ssf-user-stories.md) — User intentions, task flows and gaps in the current interface, with [function checks](guides/sva-studio-ssf-function-checks.md) for the underlying Studio activities
- [Frontend Integration Guide](guides/frontend-integration.md) - How to integrate with the frontend
- [API Conventions](guides/api-conventions.md) - API design patterns and standards
- [Code Quality Standards](testing/code-quality.md) - Coding standards and quality checks
- [English Code Quality Standards](testing/code-quality.en.md) - English reference for quality tooling and CI expectations
- Python dependency workflow:
  - Sources live in `requirements*.in` and `services/*/requirements.in`
  - Pinned lockfiles are generated via `../scripts/compile_requirements.sh`
  - Validation runs via `../scripts/check_dependencies.sh`

### For Operators
- [Deployment Rollback Procedure](operations/deployment-rollback-procedure.md) - How to rollback deployments
- [WebSocket Production Checklist](operations/WEBSOCKET_PRODUCTION_CHECKLIST.md) - Pre-deployment checklist
- [Audio Recording Rollback Strategy](operations/AUDIO_RECORDING_ROLLBACK_STRATEGY.md) - Rollback procedures
- [WebSocket Broadcast Failures Runbook](operations/runbooks/websocket-broadcast-failures.md) - Troubleshooting guide
- [ClickHouse Operations Runbook](operations/runbooks/clickhouse-operations.md) - Internal analytics database operations
- [ClickHouse Telemetry Probe Findings](operations/clickhouse-telemetry-probe-findings.md) - Observed behaviour from the issue #199 discovery task
- [Keycloak Operations Runbook](operations/runbooks/keycloak-operations.md) - Identity-provider operations and recovery
- [Feedback Database Deployment Runbook](operations/runbooks/feedback-database-deployment.md) - Bringing the feedback store into production from nothing
- [Recording Protocol v2 Test Cutover](operations/runbooks/recording-key-v2-test-cutover.md) - Explicit operator reset for disposable legacy recording data
- [Recording Keys Deployment Runbook](operations/runbooks/recording-keys-deployment.md) - The recording database, gateway secrets, personal keys and tenant login MFA
- [Archive Storage Deployment Runbook](operations/runbooks/archive-storage-deployment.md) - The SeaweedFS archive store, its off-site replica and tenant buckets
- [Recording Mode Cutover Runbook](operations/runbooks/recording-mode-cutover.md) - Retiring `ask` storage: Redis without persistence, tmpfs audio and the purge
- [Recording Retention Deployment Runbook](operations/runbooks/recording-retention-deployment.md) - Retention workers on both archive sites, the 14-day database dump, early erasure and restores
- [Conversation Quality KPI Catalog](operations/conversation-quality-kpis.en.md) - Precise quality, reliability, and privacy-aware telemetry definitions ([German](operations/conversation-quality-kpis.md))
- [Conversation Quality KPI Ideas CSV](operations/conversation-quality-kpis.csv) - Filterable inventory of defined KPIs and supplementary measurement candidates

### For KasselDIALOG Rollout
- [KasselDIALOG Information and Training Foundation](guides/kasseldialog-information-and-training-foundation.md) - German working basis for local information and training materials
- [KasselDIALOG One-Pager for Project Partners and Testers](guides/kasseldialog-one-pager-project-partners-and-testers.md) - German outreach draft for interested project partners and potential testers

### For Testers
- [User Testing Strategy](testing/USER_TESTING_STRATEGY.md) - How product-oriented user testing should be designed and used
- [Integration Tests Status](testing/INTEGRATION_TESTS_STATUS.md) - Current test coverage
- [Audio Recording Test Summary](testing/AUDIO_RECORDING_TEST_SUMMARY.md) - Audio feature test results
- [Manual Test Checklist](testing/AUDIO_RECORDING_MANUAL_TEST_CHECKLIST.md) - Manual testing procedures
- [Browser Test Matrix](testing/AUDIO_RECORDING_BROWSER_TEST.md) - Cross-browser compatibility

## 📖 Documentation Structure

### `/architecture/` - System Architecture
High-level system design, component interactions, and architectural decisions.

**Contents:**
- `SYSTEM_ARCHITECTURE.md` - Overall system architecture
- `websocket-architecture.md` - WebSocket implementation details
- `websocket-architecture-analysis.md` - Architecture analysis and patterns
- `websocket-message-flow-diagrams.md` - Message flow visualizations
- `session-flow.md` - Session lifecycle and state management
- `models.md` - AI model versions, voices, licenses, and evaluation findings
- `roles-and-permissions.md` - Target role hierarchy, responsibilities, and authorization principles
- `customer-journey.md` - Tenant lifecycle, role handoffs, and shutdown process
- `sva-studio-control-plane.md` - Canonical Studio–SSF administrative boundary, first delivery scope, and later-stage limits

### `/guides/` - User & Integration Guides
Step-by-step guides for common tasks and integrations.

**Contents:**
- `frontend-integration.md` - Frontend integration guide
- `audio-format-handling.md` - Audio format conversion and handling
- `audio-recording-monitoring.md` - Post-deployment monitoring
- `api-conventions.md` - API design patterns
- `customer-api.md` - Customer-facing API documentation
- `frontend_api.md` - Frontend API reference
- `kasseldialog-information-and-training-foundation.md` - German working basis for KasselDIALOG information and training materials
- `kasseldialog-one-pager-project-partners-and-testers.md` - German outreach draft for interested project partners and potential testers

### `/operations/` - Operational Documentation
Deployment procedures, monitoring, and incident response.

**Contents:**
- `deployment-rollback-procedure.md` - How to rollback deployments
- `deployment-websocket-reconnection.md` - WebSocket reconnection handling
- `WEBSOCKET_PRODUCTION_CHECKLIST.md` - Pre-deployment checklist
- `AUDIO_RECORDING_ROLLBACK_STRATEGY.md` - Audio feature rollback
- `conversation-quality-kpis.md` / `conversation-quality-kpis.en.md` - KPI definitions, event schema, SLO structure, and privacy constraints
- `conversation-quality-kpis.csv` - Filterable KPI and measurement-idea inventory
- **`/runbooks/`** - Troubleshooting runbooks
  - `websocket-broadcast-failures.md` - WebSocket broadcast issues

### `/testing/` - Test Documentation
Test strategies, results, and quality assurance procedures.

**Contents:**
- `USER_TESTING_STRATEGY.md` - Product-oriented user testing goals and methods
- `INTEGRATION_TESTS_STATUS.md` - Integration test coverage
- `AUDIO_RECORDING_TEST_SUMMARY.md` - Audio feature test results
- `AUDIO_RECORDING_MANUAL_TEST_CHECKLIST.md` - Manual testing procedures
- `AUDIO_RECORDING_TEST_MATRIX.md` - Test coverage matrix
- `AUDIO_RECORDING_BROWSER_TEST.md` - Cross-browser testing
- `code-quality.md` - Code quality standards and tools

### `/archive/` - Historical Documentation
Development logs, old decisions, and archived documentation.

**Contents:**
- **`/development-log/`** - Historical development notes
  - Various bug fixes, feature implementations, and debugging sessions
  - Kept for reference but not part of active documentation

### `/adr/` - Architecture Decision Records
Important architectural decisions and their rationale.

### `/frontend-integration/` - Frontend Integration Details
Detailed frontend integration examples and patterns.

### `/reports/` - Analysis Reports
Performance reports, security audits, and analysis documents.

## 🔍 Finding Documentation

### By Topic
- **WebSocket:** `architecture/websocket-*.md`, `operations/WEBSOCKET_*.md`
- **Audio Recording:** `guides/audio-*.md`, `testing/AUDIO_RECORDING_*.md`
- **Frontend:** `guides/frontend-*.md`, `frontend-integration/`
- **Deployment:** `operations/deployment-*.md`
- **Testing:** `testing/` directory

### By Role
- **Backend Developer:** Start with `architecture/SYSTEM_ARCHITECTURE.md`
- **Frontend Developer:** Start with `guides/frontend-integration.md`
- **DevOps Engineer:** Start with `operations/` directory
- **QA Engineer:** Start with `testing/` directory
- **New Contributor:** See main `../README.md` and `../CONTRIBUTING.md` (coming soon)

## 📝 Contributing to Documentation

When adding new documentation:

1. **Choose the right location:**
   - Technical architecture → `/architecture/`
   - How-to guides → `/guides/`
   - Operations/deployment → `/operations/`
   - Testing procedures → `/testing/`
   - Historical/archived → `/archive/`

2. **Follow naming conventions:**
   - Use kebab-case: `my-new-guide.md`
   - Be descriptive but concise
   - Avoid abbreviations in filenames

3. **Update this index:**
   - Add your new document to the appropriate section
   - Update the quick navigation if relevant

4. **Cross-link related documents:**
   - Link to related documentation
   - Use relative paths: `[Link](../architecture/file.md)`

## 🔗 External Resources

- [Main README](../README.md) - Project overview and quick start
- [OpenAPI snapshot](../tests/gateway_contract/snapshots/openapi.json) - REST API document generated from the running gateway
- [Repository](https://github.com/smart-village-solutions/smart-speech-flow) - Source code

## 📮 Questions?

If you can't find what you're looking for:
1. Check the main [README](../README.md)
2. Search the codebase for relevant comments
3. Open an issue on GitHub
4. Contact the maintainers

---

**Last Updated:** 2026-08-30
**Maintained by:** Smart Village Solutions Team
