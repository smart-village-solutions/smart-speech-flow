"""Tenant-scoped session persistence contract tests."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from fnmatch import fnmatch

import pytest

from services.api_gateway.session_models import ClientType, Session, SessionMessage, SessionStatus
from services.api_gateway.tenant_session import (
    TenantSessionKey,
)
from services.api_gateway.session_store import (
    MemoryTenantSessionStore,
    RedisTenantSessionStore,
    SessionStoreConsistencyError,
    _join_payload,
    join_key,
    session_key,
    tenant_active_sessions_key,
    tenant_sessions_key,
)

REVISION = f"sha256:{'a' * 64}"
TERMINATED_AT = datetime(2026, 9, 14, 9, 30, tzinfo=timezone.utc)


def make_session(tenant_id: str, session_id: str) -> Session:
    return Session(
        id=session_id,
        tenant_id=tenant_id,
        configuration_revision=REVISION,
    )


async def test_v2_keys_include_encoded_tenant() -> None:
    key = TenantSessionKey("tenant-a", "ABC12345")

    assert session_key("ssf", key) == "ssf:v2:tenant:dGVuYW50LWE:session:ABC12345"
    assert tenant_sessions_key("ssf", "tenant-a") == ("ssf:v2:tenant:dGVuYW50LWE:sessions")
    assert tenant_active_sessions_key("ssf", "tenant-a") == (
        "ssf:v2:tenant:dGVuYW50LWE:active-admin"
    )
    assert join_key("ssf", "ABC12345") == "ssf:v2:join:ABC12345"


async def test_memory_store_refuses_global_join_collision_and_retains_tombstone() -> None:
    store = MemoryTenantSessionStore()
    session_a = make_session("tenant-a", "ABC12345")
    session_b = make_session("tenant-b", "ABC12345")

    assert await store.create(session_a) is True
    assert await store.create(session_b) is False

    session_a.status = SessionStatus.TERMINATED
    await store.terminate(session_a)

    assert await store.resolve_join(session_a.id) is None
    assert await store.load(session_a.key) == session_a
    assert await store.create(session_b) is False
    assert await store.list_for_tenant("tenant-b") == []


async def test_memory_store_fails_closed_for_mismatched_session_payload() -> None:
    store = MemoryTenantSessionStore()
    session = make_session("tenant-a", "ABC12345")
    assert await store.create(session) is True

    store._sessions[session.key] = replace(session, tenant_id="tenant-b")

    assert await store.load(session.key) is None
    assert await store.resolve_join(session.id) is None


class RecordingRedis:
    def __init__(self, eval_result: int = 1) -> None:
        self.eval_result = eval_result
        self.eval_calls: list[tuple[object, ...]] = []
        self.values: dict[str, str] = {}
        self.sets: dict[str, set[str]] = {}

    async def eval(self, *arguments: object) -> int:
        self.eval_calls.append(arguments)
        return self.eval_result

    def set(self, key: str, value: str) -> None:
        self.values[key] = value

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def mget(self, *keys: str) -> list[str | None]:
        return [self.values.get(key) for key in keys]

    async def smembers(self, key: str) -> set[str]:
        return self.sets.get(key, set())


class PruningRedis(RecordingRedis):
    """Index sets and records as Redis holds them, with SREM recorded."""

    def __init__(self) -> None:
        super().__init__()
        self.srem_calls: list[tuple[str, tuple[str, ...]]] = []

    def add_record(self, store: RedisTenantSessionStore, session: Session) -> None:
        self.values[session_key("ssf", session.key)] = store._session_payload(session)
        self.values[join_key("ssf", session.id)] = _join_payload(session.key, active=True)
        self.sets.setdefault(tenant_sessions_key("ssf", session.key.tenant_id), set()).add(
            session.id
        )

    async def srem(self, key: str, *members: str) -> int:
        self.srem_calls.append((key, members))
        held = self.sets.get(key, set())
        removed = held & set(members)
        held -= removed
        return len(removed)


async def test_redis_create_is_one_atomic_script_with_exact_v2_keys() -> None:
    redis = RecordingRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    session = make_session("tenant-a", "ABC12345")

    assert await store.create(session) is True

    call = redis.eval_calls[0]
    assert call[1] == 4
    assert call[2:6] == (
        session_key("ssf", session.key),
        tenant_sessions_key("ssf", "tenant-a"),
        join_key("ssf", "ABC12345"),
        tenant_active_sessions_key("ssf", "tenant-a"),
    )
    assert json.loads(call[8])["active"] is True


async def test_redis_session_payload_never_contains_audio_bytes() -> None:
    session = make_session("tenant-a", "ABC12345")
    session.messages.append(
        SessionMessage(
            id="message-1",
            sender=ClientType.ADMIN,
            original_text="Hallo",
            translated_text="Hello",
            audio_base64="UklGRnNlbnNpdGl2ZS1hdWRpbw==",
            source_lang="de",
            target_lang="en",
            timestamp=datetime.now(timezone.utc),
        )
    )

    payload = RedisTenantSessionStore._session_payload(session)

    assert "audio_base64" not in payload
    assert "UklGRnNlbnNpdGl2ZS1hdWRpbw==" not in payload


async def test_redis_terminate_updates_tombstone_in_one_atomic_script() -> None:
    redis = RecordingRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    session = make_session("tenant-a", "ABC12345")
    session.status = SessionStatus.TERMINATED

    await store.terminate(session)

    call = redis.eval_calls[0]
    assert call[1] == 3
    assert call[2:5] == (
        session_key("ssf", session.key),
        tenant_active_sessions_key("ssf", "tenant-a"),
        join_key("ssf", "ABC12345"),
    )
    # ARGV: payload, session_id, join_active, join_inactive, tenant_id, ttl
    assert json.loads(call[8])["active"] is False
    assert call[9] == "tenant-a"


def apply_terminate_script(redis: RecordingRedis, call: tuple[object, ...]) -> None:
    """Write what TERMINATE_SESSION_LUA's success branch writes.

    RecordingRedis has no Lua interpreter, so the tombstone the store reads
    back has to be seeded from the script's own arguments rather than a
    hand-written copy that could drift from it: the session record under
    KEYS[1], and the revoked join payload -- ARGV[4] -- under KEYS[3].
    """
    redis.set(str(call[2]), str(call[5]))
    redis.set(str(call[4]), str(call[8]))


def active_join_payload(tenant_id: str, session_id: str) -> str:
    return json.dumps(
        {"active": True, "session_id": session_id, "tenant_id": tenant_id},
        sort_keys=True,
        separators=(",", ":"),
    )


async def terminated_redis_store(tenant_id: str, session_id: str):
    """A store whose one session has been terminated the way the script does it.

    The live state is seeded first. TERMINATE_SESSION_LUA reads the join key
    and returns 0 unless it holds the active payload, so terminating against an
    empty keyspace is a state real Redis would refuse -- RecordingRedis accepts
    it only because its eval is canned, which would leave the Redis half of
    these tests resting on a termination that cannot happen.
    """
    redis = RecordingRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    session = make_session(tenant_id, session_id)
    live_join = active_join_payload(tenant_id, session_id)
    redis.set(session_key("ssf", session.key), store._session_payload(session))
    redis.set(join_key("ssf", session_id), live_join)

    session.status = SessionStatus.TERMINATED
    session.terminated_at = TERMINATED_AT
    await store.terminate(session)

    # ARGV[3] is the value the script compares the stored join against; if the
    # seed above ever stops matching it, this fixture is fiction.
    assert redis.eval_calls[0][7] == live_join
    apply_terminate_script(redis, redis.eval_calls[0])
    return store, redis, session


class TestEndedJoinResolution:
    """The narrow tombstone reader the feedback path uses (#324).

    `resolve_ended_join` is the mirror of `resolve_join`: it answers only for a
    join the store has already revoked, and only when the record behind it
    loads as terminated. Neither answers for what the other does, so nothing
    that resolves a live session can reach an ended one, and -- the point of
    the pair -- nothing that reaches an ended one can rejoin or observe it.
    """

    async def test_memory_store_does_not_resolve_a_live_join(self) -> None:
        store = MemoryTenantSessionStore()
        session = make_session("tenant-a", "ABC12345")
        assert await store.create(session) is True

        assert await store.resolve_join(session.id) == session.key
        assert await store.resolve_ended_join(session.id) is None

    async def test_memory_store_resolves_a_revoked_join_to_its_key(self) -> None:
        store = MemoryTenantSessionStore()
        session = make_session("tenant-a", "ABC12345")
        await store.create(session)
        session.status = SessionStatus.TERMINATED
        session.terminated_at = TERMINATED_AT
        await store.terminate(session)

        assert await store.resolve_ended_join(session.id) == (session.key, TERMINATED_AT)

    async def test_memory_store_does_not_resolve_an_unknown_id(self) -> None:
        store = MemoryTenantSessionStore()

        assert await store.resolve_ended_join("NOSUCH99") is None

    async def test_memory_store_fails_closed_on_a_mismatched_record(self) -> None:
        store = MemoryTenantSessionStore()
        session = make_session("tenant-a", "ABC12345")
        await store.create(session)
        session.status = SessionStatus.TERMINATED
        session.terminated_at = TERMINATED_AT
        await store.terminate(session)

        store._sessions[session.key] = replace(session, tenant_id="tenant-b")

        assert await store.resolve_ended_join(session.id) is None

    async def test_redis_store_does_not_resolve_a_live_join(self) -> None:
        redis = RecordingRedis()
        store = RedisTenantSessionStore(redis, namespace="ssf")
        session = make_session("tenant-a", "ABC12345")
        redis.set(session_key("ssf", session.key), store._session_payload(session))
        redis.set(join_key("ssf", session.id), active_join_payload("tenant-a", session.id))

        assert await store.resolve_join(session.id) == session.key
        assert await store.resolve_ended_join(session.id) is None

    async def test_redis_store_resolves_a_revoked_join_to_its_key(self) -> None:
        store, _redis, session = await terminated_redis_store("tenant-a", "ABC12345")

        assert await store.resolve_ended_join(session.id) == (session.key, TERMINATED_AT)

    async def test_redis_store_does_not_resolve_an_unknown_id(self) -> None:
        store = RedisTenantSessionStore(RecordingRedis(), namespace="ssf")

        assert await store.resolve_ended_join("NOSUCH99") is None

    async def test_redis_store_fails_closed_on_a_mismatched_record(self) -> None:
        store, redis, session = await terminated_redis_store("tenant-a", "ABC12345")
        redis.set(
            session_key("ssf", session.key),
            store._session_payload(replace(session, tenant_id="tenant-b")),
        )

        assert await store.resolve_ended_join(session.id) is None

    async def test_a_revoked_join_still_cannot_be_rejoined_in_either_store(self) -> None:
        """Criterion 3 of #324, stated as a test rather than a claim.

        Both stores must keep answering `None` from `resolve_join` for exactly
        the id `resolve_ended_join` now answers for. This is the test that
        fails if a later change tries to satisfy feedback by reactivating the
        join instead of reading the tombstone.
        """
        memory = MemoryTenantSessionStore()
        session = make_session("tenant-a", "ABC12345")
        await memory.create(session)
        session.status = SessionStatus.TERMINATED
        session.terminated_at = TERMINATED_AT
        await memory.terminate(session)
        redis_store, _redis, redis_session = await terminated_redis_store("tenant-a", "ABC12345")

        for store, ended in ((memory, session), (redis_store, redis_session)):
            assert await store.resolve_ended_join(ended.id) == (ended.key, TERMINATED_AT)
            assert await store.resolve_join(ended.id) is None


async def _terminal_ttl(session: Session) -> object:
    redis = RecordingRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    session.status = SessionStatus.TERMINATED

    await store.terminate(session)

    call = redis.eval_calls[-1]
    assert call[0].count("EXPIRE") == 1
    return call[10]


async def test_a_terminal_record_expires_after_the_default_period(monkeypatch) -> None:
    """The terminal record is immutable, so its lifetime is an expiry, not a prune.

    Nothing else can remove it: the save script refuses every change to a
    terminated record, and there is no purge job.
    """
    monkeypatch.delenv("SSF_TERMINAL_RECORD_HOURS", raising=False)

    assert await _terminal_ttl(make_session("tenant-a", "ABC12345")) == 24 * 3600


async def test_the_terminal_record_period_is_configurable(monkeypatch) -> None:
    monkeypatch.setenv("SSF_TERMINAL_RECORD_HOURS", "48")

    assert await _terminal_ttl(make_session("tenant-a", "ABC12345")) == 48 * 3600


async def test_a_zero_terminal_record_period_falls_back_to_the_default(monkeypatch) -> None:
    # A record must not live forever, so zero is refused like any unusable value.
    monkeypatch.setenv("SSF_TERMINAL_RECORD_HOURS", "0")

    assert await _terminal_ttl(make_session("tenant-a", "ABC12345")) == 24 * 3600


async def test_an_expired_terminal_record_is_gone() -> None:
    store = MemoryTenantSessionStore()
    session = make_session("tenant-a", "ABC12345")
    assert await store.create(session) is True
    session.status = SessionStatus.TERMINATED
    await store.terminate(session)

    assert await store.load(session.key) is not None
    store.expire_now(session.key)
    assert await store.load(session.key) is None


async def test_the_memory_store_mirrors_the_terminal_record_period(monkeypatch) -> None:
    monkeypatch.setenv("SSF_TERMINAL_RECORD_HOURS", "72")
    store = MemoryTenantSessionStore()
    session = make_session("tenant-a", "ABC12345")
    before = datetime.now(timezone.utc)
    assert await store.create(session) is True
    session.status = SessionStatus.TERMINATED
    await store.terminate(session)

    lifetime = store._expiries[session.key] - before
    assert timedelta(hours=72) <= lifetime < timedelta(hours=72, seconds=5)


async def test_listing_prunes_index_members_whose_record_is_gone() -> None:
    redis = PruningRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    live = make_session("tenant-a", "LIVEAAAA")
    redis.add_record(store, live)
    redis.sets[tenant_sessions_key("ssf", "tenant-a")].add("GONEAAAA")
    redis.sets[tenant_sessions_key("ssf", "tenant-b")] = {"GONEBBBB"}

    listed = await store.list_for_tenant("tenant-a")

    assert [session.id for session in listed] == ["LIVEAAAA"]
    assert redis.srem_calls == [(tenant_sessions_key("ssf", "tenant-a"), ("GONEAAAA",))]
    assert redis.sets[tenant_sessions_key("ssf", "tenant-a")] == {"LIVEAAAA"}
    assert redis.sets[tenant_sessions_key("ssf", "tenant-b")] == {"GONEBBBB"}


async def test_listing_keeps_a_quarantined_record_indexed() -> None:
    # Present but unreadable is not expired; only an absent record is pruned.
    redis = PruningRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    broken = make_session("tenant-a", "BROKENAA")
    redis.add_record(store, broken)
    redis.values[session_key("ssf", broken.key)] = "{not json"

    assert await store.list_for_tenant("tenant-a") == []
    assert redis.srem_calls == []


async def test_listing_without_expired_members_writes_nothing() -> None:
    redis = PruningRedis()
    store = RedisTenantSessionStore(redis, namespace="ssf")
    redis.add_record(store, make_session("tenant-a", "LIVEAAAA"))

    await store.list_for_tenant("tenant-a")

    assert redis.srem_calls == []


async def test_the_memory_store_forgets_expired_records_of_the_listed_tenant_only() -> None:
    store = MemoryTenantSessionStore()
    ended = {}
    for tenant in ("tenant-a", "tenant-b"):
        session = make_session(tenant, f"ENDED{tenant[-1].upper()}AA")
        await store.create(session)
        session.status = SessionStatus.TERMINATED
        await store.terminate(session)
        store.expire_now(session.key)
        ended[tenant] = session

    assert await store.list_for_tenant("tenant-a") == []

    assert ended["tenant-a"].key not in store._sessions
    assert ended["tenant-a"].key not in store._expiries
    assert ended["tenant-b"].key in store._sessions
    # The tombstone still stops the identifier being reused.
    assert await store.create(make_session("tenant-a", "ENDEDAAA")) is False


async def test_the_join_tombstone_outlives_the_expired_record(monkeypatch) -> None:
    # The tombstone carries no conversation content and is what stops a
    # session identifier being reused, so it must not expire with the record.
    store = MemoryTenantSessionStore()
    session = make_session("tenant-a", "ABC12345")
    assert await store.create(session) is True
    session.status = SessionStatus.TERMINATED
    await store.terminate(session)
    store.expire_now(session.key)

    assert await store.load(session.key) is None
    assert await store.create(make_session("tenant-a", "ABC12345")) is False


class RetainedRedis(PruningRedis):
    async def scan_iter(self, *, match: str) -> AsyncIterator[bytes]:
        for name in self.values:
            if fnmatch(name, match):
                yield name.encode()

    async def get(self, key: bytes | str) -> str | None:
        return self.values.get(key.decode() if isinstance(key, bytes) else key)


async def test_retained_replay_reads_only_session_records() -> None:
    redis = RetainedRedis()
    store = RedisTenantSessionStore(redis)
    session = make_session("tenant-a", "ABC12345")
    redis.add_record(store, session)
    base = session_key("ssf", session.key)
    redis.values[base + ":sequence"] = "3"
    redis.values[base + ":recording"] = redis.values[base]
    assert [entry.key for entry in await store.list_retained()] == [session.key]


async def test_retained_replay_rejects_a_corrupt_base_record() -> None:
    redis = RetainedRedis()
    store = RedisTenantSessionStore(redis)
    redis.values[session_key("ssf", TenantSessionKey("tenant-a", "ABC12345"))] = "3"
    with pytest.raises(SessionStoreConsistencyError):
        await store.list_retained()
