from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.knowledge import KnowledgeTargetType


class WorkItemType(StrEnum):
    TASK = "task"
    MAINTENANCE = "maintenance"


class WorkStatus(StrEnum):
    OPEN = "open"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class WorkPriority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class RecurrenceMode(StrEnum):
    NONE = "none"
    INTERVAL = "interval"
    CALENDAR = "calendar"


class RecurrenceUnit(StrEnum):
    DAYS = "days"
    WEEKS = "weeks"
    MONTHS = "months"
    YEARS = "years"


class RecurrenceBasis(StrEnum):
    COMPLETION = "completion"
    SCHEDULED = "scheduled"


class WorkActivityKind(StrEnum):
    GENERAL = "general"
    MAINTENANCE = "maintenance"
    INSPECTION = "inspection"
    REPAIR = "repair"
    MEASUREMENT = "measurement"
    VACCINATION = "vaccination"
    APPOINTMENT = "appointment"
    OFFICIAL_INSPECTION = "official_inspection"
    CHIMNEY_SWEEP = "chimney_sweep"
    SERVICE = "service"
    OTHER = "other"


class WorkSubjectType(StrEnum):
    DEVICE = "device"
    ANIMAL = "animal"
    VEHICLE = "vehicle"
    BUILDING = "building"
    ROOM = "room"
    INSTALLATION = "installation"
    GENERAL = "general"
    OTHER = "other"


class WorkSubjectWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    subject_type: WorkSubjectType = WorkSubjectType.GENERAL
    description: str | None = Field(default=None, max_length=20000)
    profile: dict[str, str | int | float | bool | None] = Field(default_factory=dict)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Der Name darf nicht leer sein")
        return normalized

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value.strip()


class WorkSubjectRead(WorkSubjectWrite):
    id: UUID
    created_at: datetime
    updated_at: datetime
    activity_count: int = Field(default=0, ge=0)


class WorkItemWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_type: WorkItemType
    activity_kind: WorkActivityKind = WorkActivityKind.GENERAL
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=20000)
    target_type: KnowledgeTargetType | None = None
    target_id: UUID | None = None
    subject_id: UUID | None = None
    due_at: datetime | None = None
    recurrence_days: int | None = Field(default=None, ge=1, le=3650)
    recurrence_mode: RecurrenceMode = RecurrenceMode.NONE
    recurrence_interval: int | None = Field(default=None, ge=1, le=3650)
    recurrence_unit: RecurrenceUnit | None = None
    recurrence_basis: RecurrenceBasis = RecurrenceBasis.COMPLETION
    calendar_months: int | None = None
    calendar_day: int | None = Field(default=None, ge=1, le=31)
    calendar_month: int | None = Field(default=None, ge=1, le=12)
    calendar_last_day: bool = False
    priority: WorkPriority = WorkPriority.NORMAL

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Der Titel darf nicht leer sein")
        return normalized

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value.strip()

    @model_validator(mode="after")
    def validate_target_and_recurrence(self) -> "WorkItemWrite":
        if (self.target_type is None) != (self.target_id is None):
            raise ValueError("Zieltyp und Ziel-ID müssen gemeinsam angegeben werden")
        if self.subject_id is not None and self.target_id is not None:
            raise ValueError(
                "Ein Eintrag kann entweder einem Bezugsobjekt oder einem bestehenden Objekt "
                "zugeordnet werden"
            )
        # Accept the 1.12.0 wire format and materialize the semantic interval fields.
        # New clients send recurrence_interval/unit; old clients may still send only
        # recurrence_days or calendar_months.
        if self.recurrence_interval is None and self.recurrence_unit is None:
            if self.recurrence_days is not None and self.calendar_months is not None:
                raise ValueError("Intervall- und Kalenderwiederholung dürfen nicht gemischt werden")
            if self.recurrence_days:
                self.recurrence_interval = self.recurrence_days
                self.recurrence_unit = RecurrenceUnit.DAYS
            elif self.calendar_months is not None:
                if not 1 <= self.calendar_months <= 120:
                    raise ValueError("Das Monatsintervall muss zwischen 1 und 120 liegen")
                if self.calendar_months % 12 == 0:
                    self.recurrence_interval = self.calendar_months // 12
                    self.recurrence_unit = RecurrenceUnit.YEARS
                else:
                    self.recurrence_interval = self.calendar_months
                    self.recurrence_unit = RecurrenceUnit.MONTHS
            elif self.recurrence_mode != RecurrenceMode.NONE:
                raise ValueError("Wiederholung benötigt Anzahl und Einheit")
        elif self.recurrence_interval is None or self.recurrence_unit is None:
            raise ValueError("Wiederholung benötigt Anzahl und Einheit")

        if self.recurrence_interval is not None and self.recurrence_unit is not None:
            every = self.recurrence_interval
            if self.recurrence_unit == RecurrenceUnit.DAYS:
                if every > 3650:
                    raise ValueError("Das Wiederholungsintervall darf höchstens 3650 Tage betragen")
                self.recurrence_mode = RecurrenceMode.INTERVAL
                self.recurrence_days = every
            elif self.recurrence_unit == RecurrenceUnit.WEEKS:
                if every * 7 > 3650:
                    raise ValueError("Wiederholungsintervall: höchstens 521 Wochen")
                self.recurrence_mode = RecurrenceMode.INTERVAL
                self.recurrence_days = every * 7
            elif self.recurrence_unit == RecurrenceUnit.MONTHS:
                if every > 120:
                    raise ValueError("Wiederholungsintervall: höchstens 120 Monate")
                self.recurrence_mode = RecurrenceMode.CALENDAR
                self.recurrence_days = None
                self.calendar_months = every
            else:
                if every * 12 > 120:
                    raise ValueError("Das Wiederholungsintervall darf höchstens 10 Jahre betragen")
                self.recurrence_mode = RecurrenceMode.CALENDAR
                self.recurrence_days = None
                self.calendar_months = every * 12

            if self.recurrence_mode == RecurrenceMode.INTERVAL:
                self.calendar_months = None
                self.calendar_day = None
                self.calendar_month = None
                self.calendar_last_day = False
            else:
                # Retain a valid legacy representation for older 1.12.0 consumers.
                if self.calendar_last_day:
                    self.calendar_day = None
                else:
                    self.calendar_day = self.calendar_day or 1
        else:
            self.recurrence_mode = RecurrenceMode.NONE
            self.recurrence_days = None
            self.recurrence_interval = None
            self.recurrence_unit = None
            self.calendar_months = None
            self.calendar_day = None
            self.calendar_month = None
            self.calendar_last_day = False
            self.recurrence_basis = RecurrenceBasis.COMPLETION
        return self


class WorkItemRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    item_type: WorkItemType
    activity_kind: WorkActivityKind = WorkActivityKind.GENERAL
    title: str
    description: str | None
    target_type: KnowledgeTargetType | None
    target_id: UUID | None
    subject_id: UUID | None
    subject_name: str | None
    subject_type: WorkSubjectType | None
    target_label: str | None
    target_route: str | None
    automation_key: str | None = None
    generated: bool = False
    due_at: datetime | None
    recurrence_days: int | None
    recurrence_mode: RecurrenceMode
    recurrence_interval: int | None
    recurrence_unit: RecurrenceUnit | None
    recurrence_basis: RecurrenceBasis
    calendar_months: int | None
    calendar_day: int | None
    calendar_month: int | None
    calendar_last_day: bool
    priority: WorkPriority
    status: WorkStatus
    overdue: bool
    due_status: str | None
    days_remaining: int | None
    completed_at: datetime | None
    history_count: int = Field(default=0, ge=0)
    last_performed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class WorkEventAttachmentRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    event_id: UUID
    file_name: str
    content_type: str
    size_bytes: int = Field(ge=0)
    created_at: datetime


class WorkPaperlessLinkRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    event_id: UUID
    document_id: int
    title: str
    created_date: str | None
    original_file_name: str | None
    source_url: str | None = None
    created_at: datetime


class WorkSubjectTimelineEntryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    entry_type: str
    work_item_id: UUID
    title: str
    item_type: WorkItemType
    activity_kind: WorkActivityKind
    at: datetime
    note: str | None = None
    cost_amount: float | None = None
    cost_currency: str | None = None
    reading_value: float | None = None
    reading_unit: str | None = None
    status: WorkStatus | None = None
    paperless_links: list[WorkPaperlessLinkRead] = Field(default_factory=list)


class WorkSubjectTimelineRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: WorkSubjectRead
    entries: list[WorkSubjectTimelineEntryRead]


class WorkItemEventRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    work_item_id: UUID
    event_type: str
    note: str | None
    due_at_before: datetime | None
    due_at_after: datetime | None
    occurred_at: datetime
    cost_amount: float | None
    cost_currency: str | None
    reading_value: float | None
    reading_unit: str | None
    interval_days: int | None = None
    attachments: list[WorkEventAttachmentRead] = Field(default_factory=list)
    paperless_links: list[WorkPaperlessLinkRead] = Field(default_factory=list)
    created_at: datetime


class WorkCompletionWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = Field(default=None, max_length=2000)
    occurred_at: datetime | None = None
    cost_amount: float | None = Field(default=None, ge=0, le=1_000_000_000)
    cost_currency: str | None = Field(default="EUR", min_length=3, max_length=3)
    reading_value: float | None = None
    reading_unit: str | None = Field(default=None, max_length=30)

    @field_validator("note", "reading_unit")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value.strip()

    @field_validator("cost_currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value.strip().upper()


class WorkHistoryEntryWrite(WorkCompletionWrite):
    occurred_at: datetime


class WorkHistoryStatsRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: int = Field(ge=0)
    last_performed_at: datetime | None
    previous_performed_at: datetime | None
    last_interval_days: int | None
    average_interval_days: float | None
    shortest_interval_days: int | None
    longest_interval_days: int | None


class WorkHistoryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    stats: WorkHistoryStatsRead
    entries: list[WorkItemEventRead]


class WorkSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    open_total: int = Field(ge=0)
    overdue: int = Field(ge=0)
    due_next_7_days: int = Field(ge=0)
    due_next_3_days: int = Field(ge=0)
    due_today: int = Field(ge=0)
    completed_total: int = Field(ge=0)
