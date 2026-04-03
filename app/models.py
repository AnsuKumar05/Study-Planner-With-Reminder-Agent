"""Pydantic models for request/response schemas."""
from datetime import datetime
from typing import Optional, List
from enum import Enum
from pydantic import BaseModel, Field, EmailStr


# ============== Enums ==============

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SessionStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    MISSED = "missed"
    RESCHEDULED = "rescheduled"


class ReminderType(str, Enum):
    UPCOMING = "upcoming"
    START = "start"
    DEADLINE = "deadline"
    MOTIVATION = "motivation"
    RESCHEDULE = "reschedule"


class ReminderStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    DISMISSED = "dismissed"


# ============== Auth Models ==============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ============== Subject Models ==============

class SubjectCreate(BaseModel):
    name: str
    priority: Priority = Priority.MEDIUM
    exam_date: Optional[datetime] = None
    weekly_hours_goal: float = Field(default=4.0, ge=0.5, le=40)
    color: Optional[str] = None


class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    priority: Optional[Priority] = None
    exam_date: Optional[datetime] = None
    weekly_hours_goal: Optional[float] = None
    color: Optional[str] = None


class SubjectResponse(BaseModel):
    id: str
    user_id: str
    name: str
    priority: Priority
    exam_date: Optional[datetime]
    weekly_hours_goal: float
    color: Optional[str]
    total_hours_studied: float = 0
    created_at: datetime


# ============== Schedule Models ==============

class ScheduleGenerateRequest(BaseModel):
    start_date: datetime
    end_date: datetime
    preferred_hours_per_day: float = Field(default=4.0, ge=1, le=12)
    preferred_start_hour: int = Field(default=9, ge=5, le=20)
    preferred_end_hour: int = Field(default=21, ge=10, le=23)


class SessionInSchedule(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    start_time: datetime
    end_time: datetime
    status: SessionStatus
    duration_hours: float


class ScheduleResponse(BaseModel):
    id: str
    user_id: str
    week_start: datetime
    week_end: datetime
    sessions: List[SessionInSchedule]
    total_hours: float
    generated_by_agent: bool = True
    agent_reasoning: Optional[str] = None
    created_at: datetime


# ============== Session Models ==============

class SessionCreate(BaseModel):
    subject_id: str
    start_time: datetime
    end_time: datetime
    title: Optional[str] = None


class SessionUpdate(BaseModel):
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: Optional[SessionStatus] = None


class SessionResponse(BaseModel):
    id: str
    schedule_id: str
    subject_id: str
    subject_name: Optional[str] = None
    start_time: datetime
    end_time: datetime
    status: SessionStatus
    missed_count: int = 0
    completed_at: Optional[datetime] = None
    created_at: datetime


# ============== Reminder Models ==============

class ReminderResponse(BaseModel):
    id: str
    user_id: str
    session_id: Optional[str]
    type: ReminderType
    title: str
    message: str
    scheduled_for: datetime
    sent_at: Optional[datetime]
    status: ReminderStatus


# ============== Metrics Models ==============

class ComplianceMetrics(BaseModel):
    user_id: str
    period: str  # "week" or "month"
    total_sessions: int
    completed_sessions: int
    missed_sessions: int
    rescheduled_sessions: int
    compliance_rate: float  # 0.0 to 1.0
    total_hours_planned: float
    total_hours_studied: float
    streak_days: int


class WeeklyMetrics(BaseModel):
    week_start: datetime
    compliance_rate: float
    missed_sessions: int
    rescheduled_count: int
    hours_studied: float


# ============== Chat Models ==============

class ChatRequest(BaseModel):
    message: str
    agent: Optional[str] = None  # Auto-detected if not provided


class ChatResponse(BaseModel):
    agent: str
    response: str
    duration_ms: Optional[int] = None
