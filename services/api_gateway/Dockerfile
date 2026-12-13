FROM python:3.15-slim AS dependency-builder

WORKDIR /build
COPY services/api_gateway/requirements.txt ./requirements.txt

# langdetect publishes a source archive only. Validate it against the runtime
# lock and build it with a pinned backend, without downloads during the build
# step. Keep all other dependencies binary and hash-checked.
RUN printf '%s%s\n' \
    'pip==26.2.2 --hash=sha256:' \
    'fd7f4dfa8190e014013b9f08f3e973f4e4c26ffd179a204895533a7254813a70' \
    > /tmp/pip-bootstrap.txt \
    && printf '%s%s\n' \
        'setuptools==84.0.0 --hash=sha256:' \
        '51a52592b3b99e102b609654876bd65f19f999935166d1352678931132b0c670' \
        > /tmp/build-backend.txt \
    && python -m pip install \
        --disable-pip-version-check --no-cache-dir --only-binary=:all: \
        --require-hashes -r /tmp/pip-bootstrap.txt -r /tmp/build-backend.txt \
    && python -m pip install \
        --disable-pip-version-check --no-cache-dir --only-binary=:all: \
        --require-hashes --ignore-installed --prefix /install -r /tmp/pip-bootstrap.txt \
    && python -m pip install \
        --disable-pip-version-check --no-cache-dir --only-binary=:all: \
        --no-binary=langdetect --no-build-isolation \
        --require-hashes --ignore-installed --prefix /install -r requirements.txt

FROM python:3.15-slim

WORKDIR /app
COPY --from=dependency-builder /install/ /usr/local/
COPY services/api_gateway/requirements.txt ./requirements.txt

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && addgroup --system app \
    && adduser --system --ingroup app app \
    && chown -R app:app /app \
    # Compose mounts the archive spool (#615), a named volume, here. Docker
    # initialises such a volume from the image path, so the directory must
    # exist and belong to app -- otherwise the volume is created root:root and
    # the container, which runs as app, cannot write a single file into it.
    # The retention worker's state volume (#618) on the archive VMs likewise.
    && mkdir -p /data/archive-spool /var/lib/ssf-retention /var/lib/ssf-usage \
    && chown -R app:app /data /var/lib/ssf-retention \
    && chown -R app:app /var/lib/ssf-usage \
    && chmod 700 /var/lib/ssf-usage

COPY services/api_gateway/ /app/services/api_gateway/
COPY services/__init__.py /app/services/__init__.py

ENV PYTHONPATH=/app
USER app

# The explicit backend applies websockets' fragment limit. Uvicorn's auto
# backend currently uses a SansIO assembler without that limit. The selected
# backend logs ticket-bearing URLs at INFO even when access logs are off.
CMD ["uvicorn", "services.api_gateway.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--ws", "websockets", "--log-level", "warning"]
