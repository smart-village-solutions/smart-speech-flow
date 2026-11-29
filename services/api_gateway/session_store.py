"""Tenant-scoped in-memory and Redis persistence for conversation sessions."""

from __future__ import annotations

import hmac
import json
import logging
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Protocol

from .content_retention import terminal_record_hours
from .keyed_locks import KeyedLocks
from .tenant_session import TenantSessionKey

if TYPE_CHECKING:
    from .session_models import Session


logger = logging.getLogger(__name__)

_ACTIVE_SESSION_MISMATCH = "active session index does not match session"


CREATE_SESSION_LUA = """
if redis.call('EXISTS', KEYS[3]) == 1 then return 0 end
redis.call('SET', KEYS[1], ARGV[1])
redis.call('SADD', KEYS[2], ARGV[2])
redis.call('SET', KEYS[3], ARGV[3])
redis.call('SADD', KEYS[4], ARGV[2])
return 1
"""

SAVE_SESSION_LUA = """
local current_session = redis.call('GET', KEYS[1])
local current_join = redis.call('GET', KEYS[2])
if not current_session or not current_join then return 0 end
local current_decoded, current = pcall(cjson.decode, current_session)
local proposed_decoded, proposed = pcall(cjson.decode, ARGV[1])
if not current_decoded or not proposed_decoded then return 0 end
if current['id'] ~= ARGV[2] or current['tenant_id'] ~= ARGV[3] then return 0 end
if proposed['id'] ~= ARGV[2] or proposed['tenant_id'] ~= ARGV[3] then return 0 end
if current['status'] == 'terminated' then
  if current_join ~= ARGV[5] then return 0 end
  if redis.call('SISMEMBER', KEYS[3], ARGV[2]) ~= 0 then return 0 end
  if current_session ~= ARGV[1] then return 0 end
  return 1
end
if current_join ~= ARGV[4] then return 0 end
if redis.call('SISMEMBER', KEYS[3], ARGV[2]) ~= 1 then return 0 end
if proposed['status'] == 'terminated' then return 0 end
redis.call('SET', KEYS[1], ARGV[1])
return 1
"""

# The terminal record is immutable -- SAVE_SESSION_LUA refuses every change to
# one -- so its expiry is set here, at the moment it becomes terminal. The join
# tombstone deliberately does not expire: it carries no content and is what
# stops a session identifier being reused while Redis keeps it. ARGV[6] is the
# record's lifetime in seconds.
TERMINATE_SESSION_LUA = """
local current_join = redis.call('GET', KEYS[3])
if current_join == ARGV[3] then
  redis.call('SET', KEYS[1], ARGV[1])
  local ttl = tonumber(ARGV[6])
  if ttl and ttl > 0 then
    redis.call('EXPIRE', KEYS[1], ttl)
  end
  redis.call('SREM', KEYS[2], ARGV[2])
  redis.call('SET', KEYS[3], ARGV[4])
  return 1
end
if current_join ~= ARGV[4] then return 0 end
if redis.call('SISMEMBER', KEYS[2], ARGV[2]) ~= 0 then return 0 end
local current_session = redis.call('GET', KEYS[1])
if not current_session then return 0 end
local decoded, payload = pcall(cjson.decode, current_session)
if not decoded then return 0 end
if payload['id'] ~= ARGV[2] then return 0 end
if payload['tenant_id'] ~= ARGV[5] then return 0 end
if payload['status'] ~= 'terminated' then return 0 end
return 2
"""


class SessionStoreConsistencyError(RuntimeError):
    """A security-sensitive store mutation observed inconsistent state."""


class TenantSessionStore(Protocol):
    async def list_retained(self) -> list[Session]:
        raise NotImplementedError

    async def create(self, session: Session) -> bool:
        raise NotImplementedError

    async def save(self, session: Session) -> None:
        raise NotImplementedError

    async def load(self, key: TenantSessionKey) -> Session | None:
        raise NotImplementedError

    async def resolve_join(self, session_id: str) -> TenantSessionKey | None:
        raise NotImplementedError

    async def resolve_ended_join(
        self, session_id: str
    ) -> tuple[TenantSessionKey, datetime | None] | None:
        raise NotImplementedError

    async def list_for_tenant(self, tenant_id: str) -> list[Session]:
        raise NotImplementedError

    async def list_active(self) -> list[Session]:
        raise NotImplementedError

    async def terminate(self, session: Session) -> Session:
        raise NotImplementedError


def session_key(namespace: str, key: TenantSessionKey) -> str:
    return f"{namespace}:v2:tenant:{key.redis_tenant_component}:" f"session:{key.session_id}"


def tenant_sessions_key(namespace: str, tenant_id: str) -> str:
    key = TenantSessionKey(tenant_id, "index")
    return f"{namespace}:v2:tenant:{key.redis_tenant_component}:sessions"


def tenant_active_sessions_key(namespace: str, tenant_id: str) -> str:
    key = TenantSessionKey(tenant_id, "index")
    return f"{namespace}:v2:tenant:{key.redis_tenant_component}:active-admin"


def join_key(namespace: str, session_id: str) -> str:
    TenantSessionKey("validation", session_id)
    return f"{namespace}:v2:join:{session_id}"


def _terminal_record_seconds() -> int:
    """How long a terminated record, which holds metadata only, is kept."""
    return terminal_record_hours() * 3600


def _join_payload(key: TenantSessionKey, *, active: bool) -> str:
    return json.dumps(
        {
            "active": active,
            "session_id": key.session_id,
            "tenant_id": key.tenant_id,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _decode_join(raw: str | None) -> tuple[TenantSessionKey, bool] | None:
    if raw is None:
        return None
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict) or not isinstance(payload["active"], bool):
            return None
        key = TenantSessionKey(payload["tenant_id"], payload["session_id"])
    except (KeyError, TypeError, ValueError):
        return None
    return key, payload["active"]


def _same_key(left: TenantSessionKey, right: TenantSessionKey) -> bool:
    return hmac.compare_digest(left.tenant_id, right.tenant_id) and hmac.compare_digest(
        left.session_id, right.session_id
    )


class MemoryTenantSessionStore:
    """Process-local implementation with the same collision rules as Redis.

    The coroutines never suspend, so each operation is atomic on the loop.
    """

    def __init__(self) -> None:
        self._sessions: dict[TenantSessionKey, Session] = {}
        self._joins: dict[str, tuple[TenantSessionKey, bool]] = {}
        self._expiries: dict[TenantSessionKey, datetime] = {}

    def clear(self) -> None:
        self._sessions.clear()
        self._joins.clear()
        self._expiries.clear()

    async def list_retained(self) -> list[Session]:
        return [
            session
            for key in tuple(self._sessions)
            if (session := await self.load(key)) is not None
        ]

    async def create(self, session: Session) -> bool:
        if session.id in self._joins:
            return False
        self._sessions[session.key] = deepcopy(session)
        self._joins[session.id] = (session.key, True)
        return True

    async def save(self, session: Session) -> None:
        if session.key not in self._sessions:
            raise SessionStoreConsistencyError("session does not exist")
        self._sessions[session.key] = deepcopy(session)

    def expire_now(self, key: TenantSessionKey) -> None:
        """Bring a pending expiry forward, for tests that cannot wait it out."""
        if key in self._expiries:
            self._expiries[key] = datetime.min.replace(tzinfo=timezone.utc)

    def _is_expired(self, key: TenantSessionKey) -> bool:
        expires_at = self._expiries.get(key)
        return expires_at is not None and datetime.now(timezone.utc) >= expires_at

    async def load(self, key: TenantSessionKey) -> Session | None:
        if self._is_expired(key):
            return None
        session = self._sessions.get(key)
        join = self._joins.get(key.session_id)
        if session is None or join is None or not _same_key(session.key, key):
            return None
        join_key_value, active = join
        expected_active = session.status.value != "terminated"
        if not _same_key(join_key_value, key) or active is not expected_active:
            return None
        return deepcopy(session)

    async def resolve_join(self, session_id: str) -> TenantSessionKey | None:
        join = self._joins.get(session_id)
        if join is None:
            return None
        key, active = join
        if not active or await self.load(key) is None:
            return None
        return key

    async def resolve_ended_join(
        self, session_id: str
    ) -> tuple[TenantSessionKey, datetime | None] | None:
        """The key behind a revoked join, and when that session ended.

        The mirror of resolve_join, and deliberately disjoint from it: this
        answers only once the join has been revoked, resolve_join only while it
        is live, and neither reactivates anything.

        The key and the termination time, never the session. A caller learns
        that the conversation existed, which tenant owns it and when it ended
        -- enough to decide whether feedback about it is still in time -- and
        gains no route to what was said in it. The time comes from the record
        loaded here so the caller does not have to load it a second time
        (#324).
        """
        join = self._joins.get(session_id)
        if join is None:
            return None
        key, active = join
        if active:
            return None
        session = await self.load(key)
        if session is None or session.status.value != "terminated":
            return None
        return key, session.terminated_at

    async def list_for_tenant(self, tenant_id: str) -> list[Session]:
        keys = [
            key for key in tuple(self._sessions) if hmac.compare_digest(key.tenant_id, tenant_id)
        ]
        # Mirrors the Redis index pruning; the tombstone in `_joins` stays.
        for key in keys:
            if self._is_expired(key):
                del self._sessions[key]
                del self._expiries[key]
        return [session for key in keys if (session := await self.load(key)) is not None]

    async def list_active(self) -> list[Session]:
        return [
            session
            for key in tuple(self._sessions)
            if (session := await self.load(key)) is not None
            and session.status.value != "terminated"
        ]

    async def terminate(self, session: Session) -> Session:
        join = self._joins.get(session.id)
        if join is None or not _same_key(join[0], session.key):
            raise SessionStoreConsistencyError("join index does not match session")
        if not join[1]:
            persisted = self._sessions.get(session.key)
            if persisted is None or persisted.status.value != "terminated":
                raise SessionStoreConsistencyError("terminal join index does not match session")
            return deepcopy(persisted)
        self._sessions[session.key] = deepcopy(session)
        self._joins[session.id] = (session.key, False)
        # Mirrors the Redis EXPIRE: the record goes, the tombstone stays.
        self._expiries[session.key] = datetime.now(timezone.utc) + timedelta(
            seconds=_terminal_record_seconds()
        )
        return deepcopy(session)


class RedisTenantSessionStore:
    """Redis v2 implementation with atomic create and terminate mutations."""

    def __init__(self, redis: Any, *, namespace: str = "ssf") -> None:
        self.redis = redis
        self.namespace = namespace
        # Two EVALs for one session can reach Redis on different pool
        # connections in either order, and the older snapshot landing last
        # would roll the record back. Writes to one session therefore run one
        # at a time, in issue order, and build their payload inside the lock,
        # so each carries the session as it is when the write runs.
        self._write_locks: KeyedLocks[TenantSessionKey] = KeyedLocks()

    async def create(self, session: Session) -> bool:
        key = session.key
        async with self._write_locks.hold(key):
            result = await self.redis.eval(
                CREATE_SESSION_LUA,
                4,
                session_key(self.namespace, key),
                tenant_sessions_key(self.namespace, key.tenant_id),
                join_key(self.namespace, key.session_id),
                tenant_active_sessions_key(self.namespace, key.tenant_id),
                self._session_payload(session),
                key.session_id,
                _join_payload(key, active=True),
            )
        return result == 1

    async def save(self, session: Session) -> None:
        key = session.key
        async with self._write_locks.hold(key):
            result = await self.redis.eval(
                SAVE_SESSION_LUA,
                3,
                session_key(self.namespace, key),
                join_key(self.namespace, key.session_id),
                tenant_active_sessions_key(self.namespace, key.tenant_id),
                self._session_payload(session),
                key.session_id,
                key.tenant_id,
                _join_payload(key, active=True),
                _join_payload(key, active=False),
            )
        if result != 1:
            raise SessionStoreConsistencyError("session lifecycle does not permit save")

    async def load(self, key: TenantSessionKey) -> Session | None:
        # One MGET, so a termination cannot commit between the two reads.
        raw_session, raw_join = await self.redis.mget(*self._record_keys(key))
        return self._verified(key, raw_session, raw_join)

    def _record_keys(self, key: TenantSessionKey) -> tuple[str, str]:
        return session_key(self.namespace, key), join_key(self.namespace, key.session_id)

    @staticmethod
    def _verified(
        key: TenantSessionKey, raw_session: str | None, raw_join: str | None
    ) -> Session | None:
        """The record under `key`, or None when it is absent or disagrees with its join."""
        if raw_session is None:
            return None
        try:
            from .session_models import Session

            session = Session.from_dict(json.loads(raw_session))
        except (KeyError, TypeError, ValueError):
            logger.warning(
                "tenant_session_record_quarantined",
                extra={"tenant_ref": key.tenant_ref},
            )
            return None
        decoded_join = _decode_join(raw_join)
        expected_active = session.status.value != "terminated"
        if (
            decoded_join is None
            or not _same_key(session.key, key)
            or not _same_key(decoded_join[0], key)
            or decoded_join[1] is not expected_active
        ):
            logger.warning(
                "tenant_session_record_quarantined",
                extra={"tenant_ref": key.tenant_ref},
            )
            return None
        return session

    async def resolve_join(self, session_id: str) -> TenantSessionKey | None:
        decoded = _decode_join(await self.redis.get(join_key(self.namespace, session_id)))
        if decoded is None or not decoded[1]:
            return None
        key = decoded[0]
        return key if await self.load(key) is not None else None

    async def resolve_ended_join(
        self, session_id: str
    ) -> tuple[TenantSessionKey, datetime | None] | None:
        decoded = _decode_join(await self.redis.get(join_key(self.namespace, session_id)))
        if decoded is None or decoded[1]:
            return None
        key = decoded[0]
        session = await self.load(key)
        if session is None or session.status.value != "terminated":
            return None
        return key, session.terminated_at

    async def list_for_tenant(self, tenant_id: str) -> list[Session]:
        members = await self.redis.smembers(tenant_sessions_key(self.namespace, tenant_id))
        keys = [TenantSessionKey(tenant_id, session_id) for session_id in members]
        if not keys:
            return []
        # Every record and join in one MGET: one round trip, one snapshot.
        raw = await self.redis.mget(*(name for key in keys for name in self._record_keys(key)))
        # Only CREATE_SESSION_LUA adds a member, with its record, and the join
        # tombstone stops the id ever being reused: an absent record has
        # expired for good. A present but unreadable one stays indexed.
        expired = [key.session_id for index, key in enumerate(keys) if raw[2 * index] is None]
        if expired:
            await self.redis.srem(tenant_sessions_key(self.namespace, tenant_id), *expired)
        return [
            session
            for index, key in enumerate(keys)
            if (session := self._verified(key, raw[2 * index], raw[2 * index + 1])) is not None
        ]

    async def list_active(self) -> list[Session]:
        """Load the installation's active indexes only during startup.

        Request handlers continue to use the tenant-specific index. The global
        scan exists solely to rebuild process-local timeout and replacement
        enforcement after a gateway restart.
        """

        sessions: list[Session] = []
        pattern = f"{self.namespace}:v2:tenant:*:active-admin"
        async for raw_active_key in self.redis.scan_iter(match=pattern):
            active_key = (
                raw_active_key.decode("utf-8")
                if isinstance(raw_active_key, bytes)
                else raw_active_key
            )
            for raw_session_id in await self.redis.smembers(active_key):
                session_id = (
                    raw_session_id.decode("utf-8")
                    if isinstance(raw_session_id, bytes)
                    else raw_session_id
                )
                sessions.append(await self._load_active_session(active_key, session_id))
        return sessions

    async def list_retained(self) -> list[Session]:
        """Startup-only replay of retained metadata, including terminal records."""
        from .session_models import Session

        sessions: list[Session] = []
        prefix = f"{self.namespace}:v2:tenant:"
        async for name in self.redis.scan_iter(match=f"{prefix}*:session:*"):
            record_key = name.decode() if isinstance(name, bytes) else name
            # Sequence counters and recording state share the base key plus a suffix.
            parts = record_key.removeprefix(prefix).split(":")
            if len(parts) != 3 or parts[1] != "session":
                continue
            raw = await self.redis.get(name)
            if raw is None:
                continue
            try:
                payload = json.loads(raw)
                if not isinstance(payload, dict):
                    raise ValueError
                session = Session.from_dict(payload)
                if session_key(self.namespace, session.key) != record_key:
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                raise SessionStoreConsistencyError("invalid retained session record") from None
            verified = await self.load(session.key)
            if verified is not None:
                sessions.append(verified)
        return sessions

    async def _load_active_session(self, active_key: str, session_id: str) -> Session:
        record_key = active_key.removesuffix(":active-admin")
        raw_session = await self.redis.get(f"{record_key}:session:{session_id}")
        try:
            from .session_models import Session

            session = Session.from_dict(json.loads(raw_session))
            key = session.key
        except (KeyError, TypeError, ValueError):
            raise SessionStoreConsistencyError(_ACTIVE_SESSION_MISMATCH) from None
        if (
            session.id != session_id
            or tenant_active_sessions_key(self.namespace, key.tenant_id) != active_key
            or session_key(self.namespace, key) != f"{record_key}:session:{session_id}"
        ):
            raise SessionStoreConsistencyError(_ACTIVE_SESSION_MISMATCH)
        loaded = await self.load(key)
        if loaded is None or loaded.status.value == "terminated":
            raise SessionStoreConsistencyError(_ACTIVE_SESSION_MISMATCH)
        return loaded

    async def terminate(self, session: Session) -> Session:
        key = session.key
        async with self._write_locks.hold(key):
            result = await self.redis.eval(
                TERMINATE_SESSION_LUA,
                3,
                session_key(self.namespace, key),
                tenant_active_sessions_key(self.namespace, key.tenant_id),
                join_key(self.namespace, key.session_id),
                self._session_payload(session),
                key.session_id,
                _join_payload(key, active=True),
                _join_payload(key, active=False),
                key.tenant_id,
                _terminal_record_seconds(),
            )
        if result == 1:
            return session
        if result == 2:
            persisted = await self.load(key)
            if persisted is not None and persisted.status.value == "terminated":
                return persisted
        raise SessionStoreConsistencyError("join index does not match session")

    @staticmethod
    def _session_payload(session: Session) -> str:
        return json.dumps(
            session.to_dict(include_messages=True),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
