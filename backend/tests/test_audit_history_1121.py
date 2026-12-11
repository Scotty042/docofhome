import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from app import models  # noqa: F401
from app.models.integration_setting import IntegrationSetting
from app.models.release import AuditEvent
from app.models.time_tracking import WorkInterval
from app.models.work import WorkItem
from app.schemas.work import WorkCompletionWrite, WorkHistoryEntryWrite, WorkItemWrite
from app.services.release import PortabilityService
from app.services.work import WorkService


@pytest.fixture
def audit_session(tmp_path: Path):
    engine = create_engine(f"sqlite:///{tmp_path / 'audit.sqlite3'}")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.info["audit_actor"] = "Testbenutzer"
        session.info["audit_source"] = "api"
        yield session
    engine.dispose()


def test_work_actions_are_persisted_with_actor_source_and_delete_snapshot(
    audit_session: Session,
) -> None:
    service = WorkService(audit_session)
    item = service.create(WorkItemWrite(item_type="maintenance", title="Entwurmung"))
    service.complete(
        item.id,
        WorkCompletionWrite(occurred_at=datetime(2026, 12, 11, 12, tzinfo=UTC)),
    )
    history = service.add_history(
        item.id,
        WorkHistoryEntryWrite(occurred_at=datetime(2026, 9, 11, 12, tzinfo=UTC)),
    )
    service.delete_history(item.id, history.id)
    service.delete(item.id)

    events = PortabilityService(audit_session).audit_events(limit=100)
    assert {event.action for event in events} >= {"create", "complete", "delete", "archive"}
    assert all(event.actor == "Testbenutzer" for event in events)
    assert all(event.source == "api" for event in events)

    deleted_history = next(
        event
        for event in events
        if event.object_type == "work_item_events"
        and event.object_id == str(history.id)
        and event.action == "delete"
    )
    assert deleted_history.change["work_item_id"]["from"] == str(item.id)
    assert deleted_history.change["work_item_id"]["to"] is None

    filtered = PortabilityService(audit_session).audit_events(
        object_type="work_items", action="archive", actor="Testbenutzer", source="api"
    )
    assert len(filtered) == 1
    assert filtered[0].object_label == "Entwurmung"


def test_audit_redacts_credentials_and_is_immutable(audit_session: Session) -> None:
    audit_session.add(
        IntegrationSetting(
            kind="paperless",
            enabled=True,
            base_url="https://internal.example.test",
            account="operator",
            secret="super-secret-token",
        )
    )
    audit_session.commit()

    event = audit_session.exec(
        select(AuditEvent).where(AuditEvent.object_type == "integration_settings")
    ).one()
    serialized = event.change_json
    assert "super-secret-token" not in serialized
    assert "internal.example.test" not in serialized
    assert "operator" not in serialized
    assert "[redacted]" in serialized
    assert json.loads(serialized)["secret"] == "[redacted]"

    event.action = "tampered"
    audit_session.add(event)
    with pytest.raises(ValueError, match="unveränderlich"):
        audit_session.commit()
    audit_session.rollback()


def test_unfiltered_history_handles_string_uuid_and_integer_primary_keys(
    audit_session: Session,
) -> None:
    from app.models.release import DashboardSetting

    row = WorkInterval(ticket="T-100", customer="Kunde", started_at=100, running=False)
    audit_session.add(row)
    audit_session.add(DashboardSetting())
    audit_session.commit()
    item = WorkService(audit_session).create(WorkItemWrite(item_type="task", title="Wartung"))
    events = PortabilityService(audit_session).audit_events(limit=100)
    assert any(event.object_id == row.id for event in events)
    assert any(event.object_id == str(item.id) for event in events)
    assert any(event.object_type == "dashboard_settings" for event in events)


def test_api_returns_mixed_history_and_filters_after_time_tracking(audit_session: Session) -> None:
    from fastapi.testclient import TestClient

    from app.db.session import get_session
    from app.main import app

    def sessions():
        with Session(audit_session.get_bind()) as session:
            session.info["audit_actor"] = "Testbenutzer"
            session.info["audit_source"] = "api"
            yield session

    app.dependency_overrides[get_session] = sessions
    try:
        client = TestClient(app)
        started = client.post("/api/v1/time-tracking/start", json={
            "ticket": "Testticket", "customer": "Kunde",
        })
        assert started.status_code == 201
        row = started.json()
        assert client.post(f"/api/v1/time-tracking/{row['id']}/end").status_code == 200
        item = client.post("/api/v1/work-items", json={
            "title": "Entwurmung", "item_type": "task",
        }).json()
        assert client.post(f"/api/v1/work-items/{item['id']}/complete", json={}).status_code == 200
        response = client.get("/api/v1/audit-events")
        assert response.status_code == 200
        events = response.json()
        assert any(
            event["object_id"] == row["id"] and event["action"] == "update" for event in events
        )
        assert any(
            event["action"] == "complete" and event["object_label"] == "Entwurmung"
            for event in events
        )
        filtered = client.get("/api/v1/audit-events", params={
            "q": "entwurmung", "source": "api", "action": "complete", "limit": 1,
        }).json()
        assert len(filtered) == 1 and filtered[0]["actor"] == "Testbenutzer"
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_legacy_secrets_redacted_at_read_and_export_without_mutation(
    audit_session: Session,
) -> None:
    payload = json.dumps({"profile_json": {"to": '{"apiKey":"legacy-secret"}'}})
    event = AuditEvent(
        object_type="work_subjects", object_id="pending", action="update", change_json=payload
    )
    audit_session.add(event)
    audit_session.commit()
    service = PortabilityService(audit_session)
    assert not service.audit_events(query="legacy-secret")
    assert "legacy-secret" not in json.dumps(service.export_payload())
    assert "legacy-secret" in audit_session.get(AuditEvent, event.id).change_json


def test_audit_preserves_old_value_on_expired_attributes_and_rollback(
    audit_session: Session,
) -> None:
    record = WorkItem(item_type="task", title="Vorher")
    audit_session.add(record)
    audit_session.commit()
    identity = record.id
    audit_session.expire(record)
    record.title = "Nachher"
    audit_session.commit()
    service = PortabilityService(audit_session)
    events = service.audit_events(
        object_type="work_items", object_id=str(identity), action="update"
    )
    assert events[0].change["title"] == {"from": "Vorher", "to": "Nachher"}
    record.title = "Zurückgerollt"
    audit_session.flush()
    audit_session.rollback()
    assert len(service.audit_events(
        object_type="work_items", object_id=str(identity), action="update"
    )) == 1
