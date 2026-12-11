from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Index, Text, event, inspect, select, text
from sqlalchemy.orm import Session as OrmSession
from sqlmodel import Field, SQLModel

from app.models.system_setting import SystemSetting

DEFAULT_DASHBOARD_LAYOUT = json.dumps(
    [
        {"id": "documentation", "visible": True},
        {"id": "consumption_comparison", "visible": True},
        {"id": "maintenance", "visible": True},
        {"id": "quality", "visible": True},
        {"id": "network", "visible": True},
    ],
    separators=(",", ":"),
)


class DashboardSetting(SQLModel, table=True):
    __tablename__ = "dashboard_settings"

    id: int = Field(default=1, primary_key=True)
    layout_json: str = Field(default=DEFAULT_DASHBOARD_LAYOUT, sa_type=Text)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ServiceWorkload(SQLModel, table=True):
    __tablename__ = "service_workloads"
    __table_args__ = (
        CheckConstraint(
            "network_mode IN ('bridge', 'host', 'macvlan', 'docker_network')",
            name="ck_service_workloads_network_mode",
        ),
        CheckConstraint(
            "status IN ('running', 'stopped', 'planned', 'unknown')",
            name="ck_service_workloads_status",
        ),
        Index(
            "uq_service_workloads_active_host_name",
            "host_asset_id",
            "name",
            unique=True,
            sqlite_where=text("deleted_at IS NULL"),
        ),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    host_asset_id: UUID = Field(foreign_key="assets.id", index=True)
    name: str = Field(index=True, max_length=200)
    image: str | None = Field(default=None, max_length=500)
    image_tag: str | None = Field(default=None, max_length=200)
    compose_project: str | None = Field(default=None, index=True, max_length=200)
    network_mode: str = Field(default="bridge", index=True, max_length=30)
    macvlan_address: str | None = Field(default=None, max_length=64)
    ports_json: str = Field(default="[]", sa_type=Text)
    urls_json: str = Field(default="{}", sa_type=Text)
    reverse_proxy: str | None = Field(default=None, max_length=500)
    dependencies_json: str = Field(default="[]", sa_type=Text)
    status: str = Field(default="unknown", index=True, max_length=20)
    docker_container_id: str | None = Field(default=None, index=True, max_length=128)
    docker_status_text: str | None = Field(default=None, max_length=500)
    docker_networks_json: str = Field(default="[]", sa_type=Text)
    docker_mounts_json: str = Field(default="[]", sa_type=Text)
    docker_last_seen_at: datetime | None = Field(default=None, index=True)
    notes: str | None = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    deleted_at: datetime | None = Field(default=None, index=True)


class DockerSyncSetting(SQLModel, table=True):
    __tablename__ = "docker_sync_settings"
    __table_args__ = (
        CheckConstraint(
            "refresh_interval_seconds IN (0, 30, 60, 300, 900, 1800)",
            name="ck_docker_sync_settings_interval",
        ),
    )

    id: int = Field(default=1, primary_key=True)
    enabled: bool = False
    socket_path: str = Field(default="/var/run/docker.sock", max_length=500)
    host_asset_id: UUID | None = Field(default=None, foreign_key="assets.id", index=True)
    refresh_interval_seconds: int = Field(default=300)
    last_attempt_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DockerHost(SQLModel, table=True):
    __tablename__ = "docker_hosts"
    __table_args__ = (
        CheckConstraint(
            "connection_type IN ('socket', 'ssh')",
            name="ck_docker_hosts_connection_type",
        ),
        CheckConstraint(
            "refresh_interval_seconds IN (0, 30, 60, 300, 900, 1800)",
            name="ck_docker_hosts_interval",
        ),
        Index("uq_docker_hosts_asset", "host_asset_id", unique=True),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    name: str = Field(max_length=200)
    enabled: bool = False
    connection_type: str = Field(default="ssh", max_length=20)
    host_asset_id: UUID = Field(foreign_key="assets.id", index=True)
    socket_path: str | None = Field(default=None, max_length=500)
    ssh_host: str | None = Field(default=None, max_length=255)
    ssh_port: int = Field(default=22, ge=1, le=65535)
    ssh_user: str | None = Field(default=None, max_length=100)
    ssh_host_key: str | None = Field(default=None, sa_type=Text)
    refresh_interval_seconds: int = Field(default=300)
    last_attempt_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditEvent(SQLModel, table=True):
    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_events_object", "object_type", "object_id"),
        Index("ix_audit_events_created", "created_at"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    object_type: str = Field(index=True, max_length=100)
    object_id: str = Field(index=True, max_length=100)
    action: str = Field(index=True, max_length=30)
    actor: str | None = Field(default=None, index=True, max_length=100)
    source: str | None = Field(default=None, index=True, max_length=30)
    change_json: str = Field(sa_type=Text)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC), index=True)


class GuidedSetupDraft(SQLModel, table=True):
    __tablename__ = "guided_setup_drafts"
    __table_args__ = (
        CheckConstraint(
            "current_step >= 1 AND current_step <= 11",
            name="ck_guided_setup_drafts_step",
        ),
        CheckConstraint(
            "status IN ('draft', 'applied')",
            name="ck_guided_setup_drafts_status",
        ),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    name: str = Field(max_length=200)
    current_step: int = Field(default=1, ge=1, le=11)
    data_json: str = Field(default="{}", sa_type=Text)
    status: str = Field(default="draft", index=True, max_length=20)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


@event.listens_for(AuditEvent, "before_update")
@event.listens_for(AuditEvent, "before_delete")
def keep_audit_event_immutable(*_args: object) -> None:
    raise ValueError("Audit-Ereignisse sind unveränderlich")


_SENSITIVE_FIELDS = {
    "secret",
    "password",
    "token",
    "api_key",
    "base_url",
    "browser_url",
    "account",
    "username",
    "authorization",
    "cookie",
    "private_key",
    "content",
}

# Runtime refresh timestamps and Docker discovery metadata change frequently and
# would otherwise flood the immutable audit history on every automatic sync.
_AUDIT_IGNORED_FIELDS = {"created_at", "updated_at"}
_DOCKER_SETTING_RUNTIME_FIELDS = {"last_attempt_at", "last_success_at", "last_error"}


def _is_sensitive_key(key: str) -> bool:
    normalized = key.casefold()
    compact = normalized.replace("_", "").replace("-", "")
    return normalized in _SENSITIVE_FIELDS or any(
        marker in compact
        for marker in ("secret", "password", "token", "apikey", "privatekey", "credential")
    )


def _safe_change(value: object, key: str = "") -> object:
    if _is_sensitive_key(key):
        return "[redacted]"
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, bytes | bytearray | memoryview):
        return "[binary omitted]"
    if isinstance(value, dict):
        return {
            str(child_key): _safe_change(child_value, str(child_key))
            for child_key, child_value in value.items()
        }
    if isinstance(value, list | tuple | set):
        return [_safe_change(item) for item in value]
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith(("{", "[")):
            try:
                parsed = json.loads(value)
            except (TypeError, ValueError):
                pass
            else:
                return _safe_change(parsed)
        # Credentials embedded in URLs should not be copied to immutable history.
        if "://" in value and ("@" in value or "?" in value):
            return "[redacted]"
        return value if len(value) <= 500 else f"{value[:497]}..."
    rendered = str(value)
    return rendered if len(rendered) <= 500 else f"{rendered[:497]}..."


def sanitized_audit_change(change_json: str) -> dict[str, object]:
    """Protect legacy audit responses and exports without rewriting stored history."""
    try:
        raw = json.loads(change_json)
    except (TypeError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    result = {key: _safe_change(value, key) for key, value in raw.items()}
    secret_flag = raw.get("is_secret")
    setting_key = raw.get("key")
    if isinstance(setting_key, dict):
        setting_key = setting_key.get("to") or setting_key.get("from")
    if "value" in result and (
        secret_flag == "[redacted]"
        or secret_flag is True
        or isinstance(secret_flag, dict) and any(secret_flag.values())
        or isinstance(setting_key, str) and _is_sensitive_key(setting_key)
    ):
        result["value"] = "[redacted]"
    return result


@event.listens_for(OrmSession, "before_flush")
def record_audit_events(
    session: OrmSession,
    _flush_context: object,
    _instances: object,
) -> None:
    """Capture immutable, redacted ORM history when the audit table exists."""

    bind = session.get_bind()
    if bind is None:
        return
    connection = session.connection()
    if not inspect(connection).has_table("audit_events"):
        return
    candidates = list(session.new) + list(session.dirty) + list(session.deleted)
    for record in candidates:
        if isinstance(record, AuditEvent) or not isinstance(record, SQLModel):
            continue
        state = inspect(record)
        if not state.mapper.persist_selectable.name:
            continue
        changed: dict[str, object] = {}
        is_new = record in session.new
        is_deleted = record in session.deleted
        action = "create" if is_new else "update"
        if is_deleted:
            action = "delete"
        table_name = state.mapper.persist_selectable.name
        if table_name in {"asset_code_counters", "push_deliveries"}:
            # Internal sequence allocation and transient delivery retries are not user CRUD.
            continue
        # Use the actual mapped identity for string and composite keys too.
        identity = state.identity or tuple(
            getattr(record, key.key, None) for key in state.mapper.primary_key
        )
        record_id = ":".join(str(value) for value in identity if value is not None)
        if is_new and table_name == "work_item_events":
            action = {
                "completed": "complete",
                "cancelled": "cancel",
                "reopened": "reopen",
            }.get(str(getattr(record, "event_type", "")), action)

        for column_attribute in state.mapper.column_attrs:
            key = column_attribute.key
            attribute = state.attrs[key]
            if not is_new and not is_deleted and not attribute.history.has_changes():
                continue
            if key in _AUDIT_IGNORED_FIELDS:
                continue
            if isinstance(record, DockerSyncSetting) and key in _DOCKER_SETTING_RUNTIME_FIELDS:
                continue
            if isinstance(record, ServiceWorkload) and key.startswith("docker_"):
                continue
            if isinstance(record, SystemSetting) and key == "value" and (
                record.is_secret or _is_sensitive_key(record.key)
                or any(state.attrs.is_secret.history.deleted)
            ):
                changed[key] = "[redacted]"
                continue
            if _is_sensitive_key(key):
                changed[key] = "[redacted]"
                continue
            if is_new:
                old = None
                new = getattr(record, key, None)
            elif is_deleted:
                old = getattr(record, key, None)
                new = None
            else:
                if attribute.history.deleted:
                    old = attribute.history.deleted[0]
                elif state.identity is not None:
                    # SQLAlchemy may not retain a previous value when assigning to an
                    # expired field. Fetch it from the same transaction before flush.
                    column = column_attribute.columns[0]
                    criteria = [
                        pk == value
                        for pk, value in zip(state.mapper.primary_key, state.identity, strict=True)
                    ]
                    old = connection.execute(select(column).where(*criteria)).scalar_one_or_none()
                else:
                    old = None
                new = attribute.history.added[0] if attribute.history.added else None
            changed[key] = {
                "from": _safe_change(old, key),
                "to": _safe_change(new, key),
            }
            if key == "deleted_at" and not is_new and not is_deleted:
                if old is None and new is not None:
                    action = "archive"
                elif old is not None and new is None:
                    action = "restore"
        if not changed and action == "update":
            continue
        session.add(
            AuditEvent(
                object_type=table_name,
                object_id=(record_id or "pending")[:100],
                action=action,
                actor=str(session.info.get("audit_actor") or "System")[:100],
                source=str(session.info.get("audit_source") or "system")[:30],
                change_json=json.dumps(changed, ensure_ascii=False, default=str),
            )
        )
