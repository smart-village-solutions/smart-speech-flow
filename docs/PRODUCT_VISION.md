# Product vision

Smart Speech Flow helps people have important conversations across language barriers. Its goal is an open platform for multilingual communication and speech AI in public services, with infrastructure that operators can run and govern themselves.

## How organisations use SSF

- **Standalone.** Staff and guests use the browser application to start, join, and conduct a conversation by voice or text.
- **Embedded.** Portals and specialised applications integrate the conversation capability through stable APIs and realtime interfaces. SDKs and white-label delivery are future options.

The conversation is the first use case for a broader platform. The target architecture supports different interaction modes and devices, replaceable speech recognition, translation and speech synthesis models, and controlled operation on an organisation's own infrastructure or a shared installation.

## Product principles

- Make the everyday workflow simple enough to start, join, speak, or type with minimal instruction.
- Measure whether conversations succeed in real public-service settings, including when inputs or connections are unreliable.
- Prioritise comprehensibility, responsiveness, and continuity throughout the conversation.
- Make quality, latency, and resource consumption measurable so operators can select and run suitable models.
- Build trust through tenant isolation, privacy, controlled access, and transparent limitations.

## Open source and operations

SSF is open source and self-hostable. Organisations can build services around installation, hosting, support and service levels, systems integration, and shared operation. A municipality or service provider can use an installation itself and offer access to partner organisations.

In the target operating model, a system administrator operates the installation, a tenant administrator manages their own organisation, staff run conversations, and guests join the conversation they were invited to. [Roles and permissions](architecture/roles-and-permissions.md) · [Tenant lifecycle](architecture/customer-journey.md)

## SVA Studio and the first administration scope

SVA Studio is the administrative control plane for tenants, administrative identities, roles, configuration, and lifecycle workflows. SSF owns conversation state and the speech runtime. The design uses versioned interfaces and explicit service identity, with separate data ownership.

The first administration scope supports pilot operators through tenant provisioning, root and tenant identity separation, initial tenant administrators, tenant-local user and role management, plugin activation, and auditable reconciliation. Wider analytics, costs, support access, and complete lifecycle and privacy workflows are separate stages in the strategic roadmap. [Control plane target architecture](architecture/sva-studio-control-plane.md) · [Strategic roadmap](PRODUCT_ROADMAP.md)

See the [project README](../README.md) for available capabilities and the [delivery roadmap](../ROADMAP.md) for status sources.
