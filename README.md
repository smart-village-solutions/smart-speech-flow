# Smart Speech Flow

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Smart Speech Flow (SSF) helps public-service staff and residents have a conversation when they speak different languages. Staff start a conversation and share a link, QR code, or session code. The guest joins in a browser and chooses a language. Both participants can speak or type, read translated messages, and listen to them where a voice is available.

KasselDIALOG uses SSF for multilingual conversations in Kassel. Its German project overview describes the workflow and the conditions for local testing. [KasselDIALOG project overview (German)](docs/guides/kasseldialog-one-pager-project-partners-and-testers.md)

## Capabilities and limits

- **Browser-based conversations.** A staff member signs in through their organisation. A guest joins the specific conversation without creating an account.
- **Installation and administration.** SSF runs on operator-managed infrastructure. SVA Studio supplies tenant settings and user-facing content where configured. Available languages and features depend on the installation. [Studio administration](docs/architecture/sva-studio-control-plane.md)
- **Conversation data.** Live messages and delivery audio are temporary. An installation can offer encrypted archival of selected conversation sections, subject to the recording configuration and guest consent. [Recording and retention](docs/operations/runbooks/recording-retention-deployment.md)
- **Translation quality and accessibility.** Speech recognition can be less reliable for some accents and speech impairments. Machine translation can change details or reinforce stereotypes. Confirm consequential details such as names, dates, and amounts during the conversation. Full accessibility conformance and comparable performance across user groups remain unverified. [Model evaluations and known limitations](docs/architecture/models.md#accessibility-fairness-and-known-limitations)

## Find the right documentation

| If you are… | Start here |
| --- | --- |
| Evaluating SSF for a project | [Product vision](docs/PRODUCT_VISION.md) · [Delivery roadmap and status sources](ROADMAP.md) |
| Preparing a KasselDIALOG test or training | [Project overview (German)](docs/guides/kasseldialog-one-pager-project-partners-and-testers.md) · [User guide draft (German)](docs/user-guide/README.md) |
| Developing or integrating SSF | [Developer guide](docs/DEVELOPER_GUIDE.en.md) · [Frontend integration](docs/guides/frontend-integration.md) · [API Gateway reference](services/api_gateway/README.md) |
| Deploying or operating SSF | [Production installation](docs/operations/runbooks/production-installation-configuration.md) · [Recovery and backups](docs/operations/production-recovery.md) |

See the [documentation index](docs/README.md) for testing, architecture, and additional runbooks.

## Developer quick start

The model-service containers require Docker Compose v2 with NVIDIA GPU access. Start the development gateway and model services from the repository root:

```bash
test -e .env || cp .env.example .env
LLM_REFINEMENT_ENABLED=false docker compose up -d api_gateway asr translation tts
curl --fail http://localhost:8000/health
```

Allow time for model downloads and initialisation. Check that ASR, Translation, and TTS report `ok` in the response. For local frontend work, Python tests, and an authenticated conversation setup, see the [developer quick start](docs/DEVELOPER_GUIDE.en.md#2-quick-start).

## Production deployment

Prepare the installation and verify the release image using the [production installation runbook](docs/operations/runbooks/production-installation-configuration.md). From the production checkout, run the preflight before applying the reviewed release:

```bash
./scripts/deploy-production.sh --check
./scripts/deploy-production.sh --apply
./scripts/production-health-check.sh --timeout-seconds 300
```

## Contributing and licence

See the [contribution guide](CONTRIBUTING.md) for development and review, the [code of conduct](CODE_OF_CONDUCT.md) for participation, and the [security policy](SECURITY.md) for vulnerability reporting. The project is distributed under the [MIT License](LICENSE). [AI-assisted development notes](AI_DEVELOPMENT.md)
