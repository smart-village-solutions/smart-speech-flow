# Strategic product roadmap

This roadmap describes the direction from the conversation product to a platform that organisations can integrate and operate. The phases express product priorities and outcomes. See the [product vision](PRODUCT_VISION.md) and [delivery roadmap](../ROADMAP.md) for the status sources.

## Phase 1 — Stabilise the conversation product

Make it reliable for staff and guests to start, conduct, and end a conversation. Improve session and message delivery, audio processing under difficult conditions, visible status and error handling, and WebSocket recovery. Reduce technical debt in the gateway and keep critical tests reliable. Establish a baseline for models and configurations and test with real users so pilots can run with less support from the team.

## Phase 2 — Complete the standalone experience

Make the standalone application usable with minimal instruction across the journey from invitation to conversation end. Prioritise mobile usability, resilient audio input, clear participant roles, visible translation and connection status, and recovery after interruption or timeout. Evaluate single-device conversations, alternative interfaces, and voice interaction patterns such as automatic recording for speech input. User tests should show which patterns support comprehension and a natural conversation.

## Phase 3 — Make SSF easier to integrate

Separate conversation logic from presentation. Stabilise and document session, message, event, WebSocket, and fallback interfaces for partner portals and specialised applications. Explore reference clients and SDK paths, configurable branding, native or app-like clients, and white-label operation. Evaluate ways to integrate approved glossaries and knowledge sources where context improves translation.

## Phase 4 — Support shared operation

Define operating models for single organisations and shared installations. Set governance for roles, access, responsibilities, and support. Establish reliable upgrades and releases, security and audit processes, retention capabilities, and usage metrics that can support later cost allocation. Make model, configuration, and deployment benchmarks reproducible.

The narrowly scoped Studio foundation supports operator and tenant pilots earlier in the roadmap. It covers provisioning, initial administrators, tenant-local roles, readiness, and auditable reconciliation. Wider analytics, billing, support access, and complete export and deletion workflows are outside that foundation. The reliable conversation flow and standalone experience remain the first product priorities. [Studio control plane](architecture/sva-studio-control-plane.md)

## Phase 5 — Develop repeatable domain deployments

Use domain-specific configurations, language sets, glossaries, and knowledge sources for concrete service contexts. Establish repeatable integration and rollout patterns, reference implementations, and partner operating models. Tune models and settings for the languages and operating goals of each deployment.

## Research and prioritisation

Test with real participants throughout the phases. Record friction, failures, and unmet needs in realistic conversations. Compare speech recognition, translation, and synthesis models and configurations for quality, latency, and stability.

Evaluate new interaction patterns such as kiosk, text-first, assisted turn-taking, and explicit communication of transcription or translation uncertainty. Prioritise ideas that address frequent problems, improve comprehension, speed, or trust, and can be integrated, explained, and operated.

When priorities compete, assess conversation success first, then operational reliability, ease of use, integration cost, and the value of additional features. The product focus is multilingual conversation in public services.

## Evidence of progress

- Staff and guests can complete a conversation without technical assistance.
- An organisation can run SSF and update it safely.
- An external client can integrate SSF without rebuilding conversation logic.
- Operators can support multiple organisations and use contexts with clear responsibilities.
- Teams can show how user evidence and model comparisons informed product priorities.
