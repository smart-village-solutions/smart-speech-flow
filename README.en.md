# Smart Speech Flow Backend

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-compose-blue.svg)](https://docs.docker.com/compose/)

Smart Speech Flow is a containerized microservice backend for real-time speech processing and translation. It orchestrates a speech-to-speech pipeline consisting of automatic speech recognition (ASR), translation, text-to-speech (TTS), session management, and optional LLM refinement.

## Accessibility, fairness, and known limitations

SSF supports spoken and typed conversations. Speech recognition can be less reliable for some accents and speech impairments, and machine translation can introduce errors or reinforce gender stereotypes. Translation refinement is skipped for selected target languages where testing found quality problems or earlier language exclusions still apply.

Full accessibility conformance and comparable performance across user groups have not been established for SSF. See [the model evaluations and open questions](docs/architecture/models.md#accessibility-fairness-and-known-limitations).

## Quick start

```bash
git clone https://github.com/smart-village-solutions/smart-speech-flow.git
cd smart-speech-flow
docker compose up -d traefik redis ollama api_gateway asr translation tts frontend
curl http://localhost:8000/health
```

The gateway is available at `http://localhost:8000`. Every image in `docker-compose.yml` builds from this repository alone; copy `.env.example` to `.env` first (see Configuration).

## Development prerequisites

- Docker Engine and Docker Compose v2
- Python 3.12 or newer for local development
- At least 16 GB RAM and approximately 20 GB free disk space for models and containers
- NVIDIA GPU and NVIDIA Container Toolkit are optional, but recommended for inference performance

Install local development dependencies and run the hermetic test suite:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

The development, ASR, translation, and TTS lockfiles use Python 3.12. Regenerate the API Gateway lockfile with Python 3.15 to include its conditional `audioop-lts` dependency. [Lock regeneration commands](README.md#python-dependency-locking)

## Services

| Service | Reachable at | Responsibility |
| --- | --- | --- |
| API Gateway | `localhost:8000` | REST/WebSocket entry point and pipeline orchestration |
| ASR | `http://asr:8000`, internal | Audio transcription |
| Translation | `http://translation:8000`, internal | M2M100 text translation |
| TTS | `http://tts:8000`, internal | Speech synthesis |
| Redis | internal | Session and message persistence |
| Ollama | internal | Optional translation refinement |

Since #221 the three model services are not published on the host at all: they
listen on port 8000 inside the compose network and nothing maps them to
`localhost:8001-8003` any more. Reach them with
`docker compose exec api_gateway curl http://asr:8000/health`, or, for direct
access from the host, through an SSH tunnel that binds both the Docker bridge
(serving the socat containers) and loopback (serving the native-gateway
workflow):

The tunnel must target the containers, not the GPU host's own ports -- those
are what this change closed. Take the same route the `ollama` tunnel does:
read the container addresses on the GPU host, then forward to them on 8000.

```bash
# 1. Container addresses (they change on every recreate)
ssh <user>@<gpu-host> \
  'for s in asr translation tts; do sudo docker inspect \
     -f "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" \
     $(sudo docker ps -qf name=$s | head -1); done'

# 2. Forward to those addresses on port 8000, binding both the Docker bridge
#    (serving the socat containers) and loopback (serving the native gateway)
ssh -N \
  -L 172.17.0.1:8001:<asr-ip>:8000 -L 127.0.0.1:8001:<asr-ip>:8000 \
  -L 172.17.0.1:8002:<translation-ip>:8000 -L 127.0.0.1:8002:<translation-ip>:8000 \
  -L 172.17.0.1:8003:<tts-ip>:8000 -L 127.0.0.1:8003:<tts-ip>:8000 \
  <user>@<gpu-host>
```

`<gpu-host>` is the GPU server that runs the model containers; its address
comes from the deployment inventory, not from this repository.

The gateway is the public integration boundary. Clients use the session and messaging endpoints under `/api/*`.

## Session workflow

1. An administrator creates a session: `POST /api/admin/session/create`.
2. A customer activates it: `POST /api/customer/session/activate`.
3. Both parties send text or audio through `POST /api/session/{session_id}/message`.
4. Clients read message history through `GET /api/session/{session_id}/messages`.
5. Real-time clients connect to `WS /ws/{session_id}/{client_type}`.

For concrete REST and WebSocket payloads, use [the English developer guide](docs/DEVELOPER_GUIDE.en.md).

## Configuration

Copy `.env.example` to `.env` and adjust it for your environment. Do not commit `.env`; it is ignored by Git. Common development settings include Redis connection details, CORS origins, model refinement flags, audio-retention limits, rate limits, and local Grafana credentials.

`LLM_REFINEMENT_ENABLED=true` enables the optional Ollama step. Pull its model once after starting the stack:

```bash
docker compose exec ollama ollama pull gpt-oss:20b
```

## Quality and contribution workflow

Create a feature branch, add or update tests with each behavior change, run the relevant checks, and open a pull request. Use Conventional Commit prefixes such as `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `perf:`, and `chore:`.

```bash
pre-commit install
./scripts/quality-check.sh
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the complete contribution process and [English code-quality standards](docs/testing/code-quality.en.md) for the tooling and CI expectations.

## English technical documentation

- [Developer guide](docs/DEVELOPER_GUIDE.en.md)
- [ASR service](services/asr/README.en.md)
- [Translation service](services/translation/README.en.md)
- [TTS service](services/tts/README.en.md)
- [Code-quality standards](docs/testing/code-quality.en.md)
- [Documentation index](docs/README.md)

## License

This project is licensed under the [MIT License](LICENSE).
