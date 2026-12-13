"""A malformed message body is the client's error: 400, never 500 (#230).

Both cases used to reach send_unified_message's catch-all and answer 500.
"""

from __future__ import annotations

import httpx
import pytest

from services.api_gateway.app import app
from services.api_gateway.request_body_policy import (
    MAX_AUDIO_BODY_BYTES,
    MAX_SESSION_BODY_BYTES,
)

ERROR_FIELDS = {"status", "error_code", "error_message", "details", "timestamp"}


@pytest.fixture
def active_session(conversations) -> str:
    session_id = conversations.create()
    conversations.activate(session_id, "en")
    return session_id


def _error(response) -> dict:
    detail = response.json()["detail"]
    assert set(detail) == ERROR_FIELDS
    return detail


@pytest.mark.usefixtures("speech_services")
@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        # Starlette answers these itself with its own HTTPException(400) ...
        (b"--x\r\n", "multipart/form-data"),
        # ... and lets python-multipart's parse errors escape raw.
        (
            b"--x\r\nContent-Disposition form-data\r\n\r\nv\r\n--x--\r\n",
            "multipart/form-data; boundary=x",
        ),
        (b"\xff\xfe\x00garbage", "multipart/form-data; boundary=x"),
    ],
    ids=["no-boundary", "bad-part-header", "garbage"],
)
def test_a_malformed_multipart_body_is_a_400(client, active_session, body, content_type):
    response = client.post(
        f"/api/admin/session/{active_session}/message",
        content=body,
        headers={"content-type": content_type},
    )

    assert response.status_code == 400
    assert _error(response)["error_code"] == "INVALID_FORM_DATA"


@pytest.mark.usefixtures("speech_services")
@pytest.mark.parametrize("body", [b"[]", b'"hello"', b"null", b"42"], ids=str)
def test_json_that_is_not_an_object_is_a_400(client, active_session, body):
    response = client.post(
        f"/api/admin/session/{active_session}/message",
        content=body,
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 400
    assert _error(response)["error_code"] == "INVALID_JSON"


@pytest.mark.usefixtures("speech_services")
@pytest.mark.parametrize(
    ("content_type", "prefix", "limit", "chunk_size"),
    [
        ("application/json", b'{"text":"', MAX_SESSION_BODY_BYTES, 16 * 1024),
        (
            "multipart/form-data; boundary=audio",
            b'--audio\r\nContent-Disposition: form-data; name="file"; filename="test.wav"\r\n\r\n',
            MAX_AUDIO_BODY_BYTES,
            1024 * 1024,
        ),
    ],
)
@pytest.mark.parametrize("with_length", [True, False], ids=["content-length", "streamed"])
def test_message_body_ceiling_is_enforced_before_consuming_the_upload(
    client, active_session, content_type, prefix, limit, chunk_size, with_length
):
    chunks_read = 0

    async def request_body():
        nonlocal chunks_read
        yield prefix
        chunk = b"a" * chunk_size
        for _ in range(limit // chunk_size + 2):
            chunks_read += 1
            yield chunk
        pytest.fail("The gateway consumed the whole oversized request")

    async def send():
        headers = {"content-type": content_type}
        if with_length:
            headers["content-length"] = str(limit + chunk_size)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as transport:
            return await transport.post(
                f"/api/admin/session/{active_session}/message",
                headers=headers,
                content=request_body(),
            )

    response = client.portal.call(send)

    assert response.status_code == 413
    assert chunks_read == (0 if with_length else limit // chunk_size)
