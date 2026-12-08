"""User-scoped, PHI-guarded memory for the HealthCore support agent."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError


MEMORY_MAX_ENTRIES = 20
MEMORY_TTL_DAYS = 90
PENDING_TTL_HOURS = 24
ALLOWED_FACT_TYPES = {
    "clinic_procedure",
    "incident_pattern",
    "presentation_preference",
}
KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]{1,63}$")
MEMORY_CUE_PATTERN = re.compile(
    r"\b(?:actually|correction|changed|change|now|instead|rather than|"
    r"because of|we learned|prefers?|wants?|needs?)\b",
    re.IGNORECASE,
)
MEMORY_REQUEST_PATTERN = re.compile(
    r"\b(?:remember|save|store|note (?:that|this) down|keep (?:that|this) in mind)\b",
    re.IGNORECASE,
)
OPERATIONAL_PATTERN = re.compile(
    r"\b(?:clinic|branch|referral|no[- ]show|alert|report|front desk|"
    r"procedure|workflow|coordinator|reminder|operations?)\b",
    re.IGNORECASE,
)
_PATIENT_DATA_PATTERNS = (
    re.compile(r"\b(?:mrn|medical record(?: number)?|date of birth|dob|diagnos(?:is|ed)|lab results?|clinical notes?|insurance number|member id)\b", re.IGNORECASE),
    re.compile(
        r"\b[Pp]atient\s+(?:(?:named|called)\s+)?[A-Z][A-Za-z'-]+\b",
    ),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(r"\b\d{3}[-. ]?\d{3}[-. ]?\d{4}\b"),
    re.compile(r"\b\d{1,3}\s*(?:years? old|year[- ]old|yo)\b", re.IGNORECASE),
    re.compile(r"\bage\s+\d{1,3}\b", re.IGNORECASE),
)


class MemoryProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    key: str = Field(min_length=2, max_length=64, pattern=KEY_PATTERN.pattern)
    fact_type: Literal[
        "clinic_procedure", "incident_pattern", "presentation_preference"
    ]
    fact: str = Field(min_length=8, max_length=500)
    reason: str = Field(min_length=8, max_length=240)


@dataclass(frozen=True)
class MemoryDecision:
    action: Literal["approve", "reject", "edit", "unclear"]
    continuation: str = ""
    edited_fact: str = ""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _timestamp(value: datetime | None = None) -> str:
    return (value or _utc_now()).isoformat(timespec="seconds")


def _uuid(value: str, label: str) -> str:
    try:
        return str(UUID(str(value)))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"{label} must be a UUID") from exc


def contains_patient_data(text: str) -> bool:
    """Conservative deterministic screen; uncertain content is never stored."""
    return any(pattern.search(text) for pattern in _PATIENT_DATA_PATTERNS)


def _contains_patient_data_value(value: object) -> bool:
    if isinstance(value, str):
        return contains_patient_data(value)
    if isinstance(value, dict):
        return any(
            contains_patient_data(str(key).replace("_", " "))
            or _contains_patient_data_value(item)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_patient_data_value(item) for item in value)
    return False


def is_explicit_patient_memory_request(text: str) -> bool:
    """Detect an explicit request to remember text that contains patient data."""
    return MEMORY_REQUEST_PATTERN.search(text) is not None and contains_patient_data(text)


def is_memorable_interaction(source_message: str, proposal: MemoryProposal) -> bool:
    """Only recurring operational corrections/preferences qualify for memory."""
    if not MEMORY_CUE_PATTERN.search(source_message):
        return False
    if not OPERATIONAL_PATTERN.search(source_message):
        return False
    return proposal.fact_type in ALLOWED_FACT_TYPES


def validate_proposal(
    source_message: str,
    proposal_data: dict,
) -> tuple[MemoryProposal | None, str | None]:
    """Validate schema, HealthCore never-store rules, and memorable criteria."""
    if contains_patient_data(source_message) or _contains_patient_data_value(proposal_data):
        return None, "possible_patient_data"
    try:
        proposal = MemoryProposal.model_validate(proposal_data)
    except ValidationError:
        return None, "invalid_proposal_schema"
    if not KEY_PATTERN.fullmatch(proposal.key):
        return None, "invalid_memory_key"
    if not is_memorable_interaction(source_message, proposal):
        return None, "not_memorable"
    return proposal, None


def classify_memory_decision(message: str) -> MemoryDecision:
    """Classify explicit commands; unclear text never counts as approval."""
    text = " ".join(message.strip().split())
    patterns = (
        ("approve", re.compile(
            r"^(?:approve memory|yes,?\s+(?:please\s+)?(?:remember|save)\s+(?:that|it))(?:[.!?]\s*(.*))?$", re.IGNORECASE)),
        ("reject", re.compile(
            r"^(?:reject memory|no,?\s+(?:do not|don't)\s+(?:remember|save)\s+(?:that|it))(?:[.!?]\s*(.*))?$", re.IGNORECASE)),
    )
    for action, pattern in patterns:
        match = pattern.fullmatch(text)
        if match:
            return MemoryDecision(action=action, continuation=(match.group(1) or "").strip())

    edit_match = re.fullmatch(
        r"edit memory:\s*(.{8,500}?)(?:\s*\|\s*continue:\s*(.*))?",
        text,
        re.IGNORECASE,
    )
    if edit_match:
        return MemoryDecision(
            action="edit",
            edited_fact=edit_match.group(1).strip(),
            continuation=(edit_match.group(2) or "").strip(),
        )
    return MemoryDecision(action="unclear")


class AgentMemoryStore:
    """SQLite key/value memory, separate from the read-only company RAG store."""

    def __init__(self, path: str | Path | None = None, audit_key: str | None = None):
        default_path = Path(__file__).resolve().parent / \
            "data" / "agent_memory.sqlite3"
        self.path = Path(path or os.getenv(
            "AGENT_MEMORY_DB_PATH", default_path))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        os.chmod(self.path, 0o600)
        key = audit_key or os.getenv("SECRET_KEY")
        if not key:
            raise RuntimeError(
                "SECRET_KEY must be configured for memory audit hashing")
        self._audit_key = key.encode("utf-8")
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS agent_memory_facts (
                    owner_user_uuid TEXT NOT NULL,
                    memory_key TEXT NOT NULL,
                    fact_type TEXT NOT NULL,
                    fact TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    PRIMARY KEY (owner_user_uuid, memory_key)
                );
                CREATE TABLE IF NOT EXISTS agent_memory_pending (
                    proposal_id TEXT PRIMARY KEY,
                    owner_user_uuid TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    memory_key TEXT NOT NULL,
                    fact_type TEXT NOT NULL,
                    fact TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    source_hmac TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    UNIQUE (owner_user_uuid, conversation_id)
                );
                CREATE TABLE IF NOT EXISTS agent_memory_audit (
                    audit_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL,
                    owner_user_uuid TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reason_code TEXT NOT NULL,
                    memory_key TEXT,
                    fact_type TEXT,
                    safe_fact TEXT,
                    source_hmac TEXT NOT NULL,
                    proposal_hmac TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_memory_owner_expiry
                    ON agent_memory_facts(owner_user_uuid, expires_at);
                CREATE INDEX IF NOT EXISTS idx_agent_memory_audit_owner_time
                    ON agent_memory_audit(owner_user_uuid, created_at);
                """
            )

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        connection.execute("BEGIN IMMEDIATE")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _digest(self, value: str) -> str:
        return hmac.new(self._audit_key, value.encode("utf-8"), hashlib.sha256).hexdigest()

    def _insert_audit(
        self,
        connection: sqlite3.Connection,
        *,
        proposal_id: str,
        owner_user_uuid: str,
        conversation_id: str,
        event_type: str,
        decision: str,
        reason_code: str,
        source_hmac: str,
        proposal_hmac: str,
        proposal: MemoryProposal | None = None,
    ) -> None:
        connection.execute(
            """INSERT INTO agent_memory_audit
            (audit_id, proposal_id, owner_user_uuid, conversation_id, event_type,
             decision, reason_code, memory_key, fact_type, safe_fact, source_hmac,
             proposal_hmac, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                str(uuid4()), proposal_id, owner_user_uuid, conversation_id,
                event_type, decision, reason_code,
                proposal.key if proposal else None,
                proposal.fact_type if proposal else None,
                proposal.fact if proposal else None,
                source_hmac, proposal_hmac, _timestamp(),
            ),
        )

    def cleanup(self, owner_user_uuid: str | None = None) -> dict[str, int]:
        """Expire pending approvals and facts; approved facts are capped at 20 per user."""
        owner = _uuid(owner_user_uuid,
                      "owner_user_uuid") if owner_user_uuid else None
        now = _timestamp()
        removed = {"facts": 0, "pending": 0}
        with self._transaction() as connection:
            sql = "SELECT * FROM agent_memory_pending WHERE expires_at <= ?"
            params: tuple = (now,)
            if owner:
                sql += " AND owner_user_uuid = ?"
                params = (now, owner)
            expired_pending = connection.execute(sql, params).fetchall()
            for pending in expired_pending:
                source_hmac = self._digest("pending-expired")
                self._insert_audit(
                    connection,
                    proposal_id=pending["proposal_id"],
                    owner_user_uuid=pending["owner_user_uuid"],
                    conversation_id=pending["conversation_id"],
                    event_type="resolved",
                    decision="reject",
                    reason_code="pending_expired",
                    source_hmac=source_hmac,
                    proposal_hmac=self._digest(pending["fact"]),
                )
            connection.execute(sql.replace("SELECT *", "DELETE"), params)
            removed["pending"] = len(expired_pending)

            fact_sql = "DELETE FROM agent_memory_facts WHERE expires_at <= ?"
            fact_params: tuple = (now,)
            if owner:
                fact_sql += " AND owner_user_uuid = ?"
                fact_params = (now, owner)
            cursor = connection.execute(fact_sql, fact_params)
            removed["facts"] += cursor.rowcount

            owners_sql = "SELECT DISTINCT owner_user_uuid FROM agent_memory_facts"
            owners_params: tuple = ()
            if owner:
                owners_sql += " WHERE owner_user_uuid = ?"
                owners_params = (owner,)
            owners = [row[0]
                      for row in connection.execute(owners_sql, owners_params)]
            for current_owner in owners:
                overflow = connection.execute(
                    """SELECT memory_key FROM agent_memory_facts
                    WHERE owner_user_uuid = ? ORDER BY updated_at DESC, memory_key
                    LIMIT -1 OFFSET ?""",
                    (current_owner, MEMORY_MAX_ENTRIES),
                ).fetchall()
                if overflow:
                    connection.executemany(
                        "DELETE FROM agent_memory_facts WHERE owner_user_uuid = ? AND memory_key = ?",
                        [(current_owner, row[0]) for row in overflow],
                    )
                    removed["facts"] += len(overflow)
        return removed

    def read(self, owner_user_uuid: str) -> list[dict[str, str]]:
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        self.cleanup(owner)
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT memory_key, fact_type, fact, updated_at, expires_at
                FROM agent_memory_facts WHERE owner_user_uuid = ?
                ORDER BY updated_at DESC, memory_key LIMIT ?""",
                (owner, MEMORY_MAX_ENTRIES),
            ).fetchall()
        return [dict(row) for row in rows]

    def pending(self, owner_user_uuid: str, conversation_id: str) -> dict | None:
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        conversation = _uuid(conversation_id, "conversation_id")
        self.cleanup(owner)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM agent_memory_pending WHERE owner_user_uuid = ? AND conversation_id = ?",
                (owner, conversation),
            ).fetchone()
        return dict(row) if row else None

    def pending_for_owner(self, owner_user_uuid: str) -> dict | None:
        """Return the owner's sole unresolved proposal, regardless of client thread."""
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        self.cleanup(owner)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM agent_memory_pending WHERE owner_user_uuid = ? ORDER BY created_at LIMIT 1",
                (owner,),
            ).fetchone()
        return dict(row) if row else None

    def propose(
        self,
        owner_user_uuid: str,
        conversation_id: str,
        source_message: str,
        proposal_data: dict,
    ) -> tuple[dict | None, str | None]:
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        conversation = _uuid(conversation_id, "conversation_id")
        proposal, rejection = validate_proposal(source_message, proposal_data)
        source_hmac = self._digest(source_message)
        if proposal is None:
            self.record_blocked(
                owner, conversation, source_message, proposal_data, rejection or "invalid_proposal"
            )
            return None, rejection
        proposal_id = str(uuid4())
        now = _utc_now()
        proposal_hmac = self._digest(proposal.model_dump_json())
        with self._transaction() as connection:
            exists = connection.execute(
                "SELECT 1 FROM agent_memory_pending WHERE owner_user_uuid = ?",
                (owner,),
            ).fetchone()
            if exists:
                return None, "proposal_already_pending"
            connection.execute(
                """INSERT INTO agent_memory_pending
                (proposal_id, owner_user_uuid, conversation_id, memory_key, fact_type,
                 fact, reason, source_hmac, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    proposal_id, owner, conversation, proposal.key, proposal.fact_type,
                    proposal.fact, proposal.reason, source_hmac, _timestamp(
                        now),
                    _timestamp(now + timedelta(hours=PENDING_TTL_HOURS)),
                ),
            )
            self._insert_audit(
                connection,
                proposal_id=proposal_id,
                owner_user_uuid=owner,
                conversation_id=conversation,
                event_type="proposed",
                decision="pending",
                reason_code="awaiting_explicit_confirmation",
                source_hmac=source_hmac,
                proposal_hmac=proposal_hmac,
                proposal=proposal,
            )
        return {**proposal.model_dump(), "proposal_id": proposal_id}, None

    def record_blocked(
        self,
        owner_user_uuid: str,
        conversation_id: str,
        source_message: str,
        candidate: object,
        reason_code: str,
    ) -> None:
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        conversation = _uuid(conversation_id, "conversation_id")
        proposal_id = str(uuid4())
        self._append_audit(
            proposal_id=proposal_id,
            owner_user_uuid=owner,
            conversation_id=conversation,
            event_type="blocked",
            decision="rejected",
            reason_code=reason_code,
            source_hmac=self._digest(source_message),
            proposal_hmac=self._digest(repr(candidate)),
        )

    def _append_audit(self, **fields) -> None:
        with self._transaction() as connection:
            self._insert_audit(connection, **fields)

    def resolve_pending(
        self,
        owner_user_uuid: str,
        conversation_id: str,
        source_message: str,
        decision: MemoryDecision,
    ) -> dict | None:
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        conversation = _uuid(conversation_id, "conversation_id")
        self.cleanup(owner)
        with self._transaction() as connection:
            row = connection.execute(
                "SELECT * FROM agent_memory_pending WHERE owner_user_uuid = ? AND conversation_id = ?",
                (owner, conversation),
            ).fetchone()
            if row is None:
                return None
            pending = dict(row)
            try:
                proposal = MemoryProposal(
                    key=pending["memory_key"],
                    fact_type=pending["fact_type"],
                    fact=decision.edited_fact if decision.action == "edit" else pending["fact"],
                    reason=pending["reason"],
                )
            except ValidationError:
                proposal = MemoryProposal(
                    key=pending["memory_key"],
                    fact_type=pending["fact_type"],
                    fact=pending["fact"],
                    reason=pending["reason"],
                )
                resolution = "reject"
                reason_code = "invalid_memory_edit"
            else:
                resolution = "reject"
                reason_code = "ambiguous_or_topic_change"
            if reason_code == "invalid_memory_edit":
                pass
            elif decision.action in {"approve", "edit"}:
                if contains_patient_data(proposal.fact):
                    resolution = "reject"
                    reason_code = "possible_patient_data_in_edit"
                else:
                    self._write_fact(connection, owner, proposal)
                    resolution = decision.action
                    reason_code = "explicit_user_confirmation"
            elif decision.action == "reject":
                reason_code = "explicit_user_rejection"
            source_hmac = self._digest(source_message)
            self._insert_audit(
                connection,
                proposal_id=pending["proposal_id"],
                owner_user_uuid=owner,
                conversation_id=conversation,
                event_type="resolved",
                decision=resolution,
                reason_code=reason_code,
                source_hmac=source_hmac,
                proposal_hmac=self._digest(proposal.model_dump_json()),
                proposal=proposal if reason_code != "possible_patient_data_in_edit" else None,
            )
            connection.execute(
                "DELETE FROM agent_memory_pending WHERE proposal_id = ?",
                (pending["proposal_id"],),
            )
            if resolution in {"approve", "edit"}:
                self._consolidate_user(connection, owner)
            return {
                "proposal_id": pending["proposal_id"],
                "decision": resolution,
                "reason_code": reason_code,
                "memory_key": proposal.key if resolution in {"approve", "edit"} else None,
                "continuation": decision.continuation,
            }

    def _write_fact(
        self,
        connection: sqlite3.Connection,
        owner_user_uuid: str,
        proposal: MemoryProposal,
    ) -> None:
        now = _utc_now()
        connection.execute(
            """INSERT INTO agent_memory_facts
            (owner_user_uuid, memory_key, fact_type, fact, created_at, updated_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(owner_user_uuid, memory_key) DO UPDATE SET
                fact_type = excluded.fact_type,
                fact = excluded.fact,
                updated_at = excluded.updated_at,
                expires_at = excluded.expires_at""",
            (
                owner_user_uuid, proposal.key, proposal.fact_type, proposal.fact,
                _timestamp(now), _timestamp(now),
                _timestamp(now + timedelta(days=MEMORY_TTL_DAYS)),
            ),
        )

    def _consolidate_user(self, connection: sqlite3.Connection, owner: str) -> None:
        overflow = connection.execute(
            """SELECT memory_key FROM agent_memory_facts WHERE owner_user_uuid = ?
            ORDER BY updated_at DESC, memory_key LIMIT -1 OFFSET ?""",
            (owner, MEMORY_MAX_ENTRIES),
        ).fetchall()
        if overflow:
            connection.executemany(
                "DELETE FROM agent_memory_facts WHERE owner_user_uuid = ? AND memory_key = ?",
                [(owner, row[0]) for row in overflow],
            )

    def audit(self, owner_user_uuid: str, limit: int = 100) -> list[dict]:
        owner = _uuid(owner_user_uuid, "owner_user_uuid")
        bounded_limit = max(1, min(limit, 200))
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT proposal_id, conversation_id, event_type, decision,
                reason_code, memory_key, fact_type, safe_fact, source_hmac,
                proposal_hmac, created_at FROM agent_memory_audit
                WHERE owner_user_uuid = ? ORDER BY created_at DESC LIMIT ?""",
                (owner, bounded_limit),
            ).fetchall()
        return [dict(row) for row in rows]
