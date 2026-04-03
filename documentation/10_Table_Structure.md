# 10. Table Structure

## 10.1 Database Overview

The Smart Study Planner uses MongoDB with five collections supporting user authentication, subject management, schedule generation, session tracking, and reminder delivery.

### Collection Relationships

| Collection | Primary Key | References |
|------------|-------------|------------|
| users | _id | - |
| subjects | _id | user_id → users._id |
| schedules | _id | user_id → users._id |
| sessions | _id | user_id, schedule_id, subject_id |
| reminders | _id | user_id, session_id |

---

## 10.2 users

Stores user authentication credentials and preferences.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| _id | ObjectId | Auto | Unique identifier |
| email | String | Yes | Login email (unique) |
| password_hash | String | Yes | bcrypt hashed password |
| name | String | Yes | Display name |
| preferences | Object | No | User settings |
| created_at | DateTime | Auto | Registration timestamp |

### Indexes

| Index | Fields | Purpose |
|-------|--------|---------|
| email_unique | email (unique) | Fast login lookup |

### Sample Document

```json
{
    "_id": "ObjectId('507f1f77bcf86cd799439011')",
    "email": "student@example.com",
    "password_hash": "$2b$12$LQv3c1yqBWVHxkd0...",
    "name": "Test Student",
    "preferences": {
        "study_start_hour": 8,
        "study_end_hour": 22,
        "max_sessions_per_day": 4
    },
    "created_at": "2026-01-15T10:30:00Z"
}
```

---

## 10.3 subjects

Stores academic subjects with priorities and scheduling metadata.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| _id | ObjectId | Auto | Unique identifier |
| user_id | String | Yes | Owner user reference |
| name | String | Yes | Subject name |
| priority | String | Yes | critical/high/medium/low |
| exam_date | DateTime | No | Upcoming exam date |
| weekly_hours_goal | Number | Yes | Target hours per week |
| total_hours_studied | Number | Auto | Cumulative study time |
| color | String | No | Display color (hex) |
| created_at | DateTime | Auto | Creation timestamp |

### Indexes

| Index | Fields | Purpose |
|-------|--------|---------|
| user_subject | user_id, name | Unique subject per user |
| user_priority | user_id, priority | Priority filtering |
| exam_date | exam_date | Upcoming exams query |

### Priority Enum Values

| Value | Description |
|-------|-------------|
| critical | Exam within 3 days |
| high | Important, frequent study needed |
| medium | Regular study pace |
| low | Flexible scheduling |

### Sample Document

```json
{
    "_id": "ObjectId('507f1f77bcf86cd799439012')",
    "user_id": "507f1f77bcf86cd799439011",
    "name": "Calculus",
    "priority": "high",
    "exam_date": "2026-02-01T10:00:00Z",
    "weekly_hours_goal": 8,
    "total_hours_studied": 12.5,
    "color": "#FF6B6B",
    "created_at": "2026-01-10T08:00:00Z"
}
```

---

## 10.4 schedules

Stores weekly schedule containers linking to sessions.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| _id | ObjectId | Auto | Unique identifier |
| user_id | String | Yes | Owner user reference |
| week_start | DateTime | Yes | Week beginning date |
| week_end | DateTime | Yes | Week ending date |
| session_ids | Array | Auto | Linked session references |
| total_hours | Number | Auto | Sum of session durations |
| generated_by_agent | Boolean | Yes | AI-generated flag |
| agent_reasoning | String | No | Generation explanation |
| created_at | DateTime | Auto | Creation timestamp |

### Indexes

| Index | Fields | Purpose |
|-------|--------|---------|
| user_week | user_id, week_start | Weekly schedule lookup |
| created | created_at | Recent schedules |

### Sample Document

```json
{
    "_id": "ObjectId('507f1f77bcf86cd799439013')",
    "user_id": "507f1f77bcf86cd799439011",
    "week_start": "2026-01-13T00:00:00Z",
    "week_end": "2026-01-19T23:59:59Z",
    "session_ids": ["507f1f77bcf86cd799439014", "507f1f77bcf86cd799439015"],
    "total_hours": 15.5,
    "generated_by_agent": true,
    "agent_reasoning": "Prioritized Calculus due to exam on Feb 1",
    "created_at": "2026-01-13T07:00:00Z"
}
```

---

## 10.5 sessions

Stores individual study session records.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| _id | ObjectId | Auto | Unique identifier |
| user_id | String | Yes | Owner user reference |
| schedule_id | String | Yes | Parent schedule reference |
| subject_id | String | Yes | Subject reference |
| subject_name | String | Yes | Denormalized subject name |
| title | String | No | Session title |
| start_time | DateTime | Yes | Session start |
| end_time | DateTime | Yes | Session end |
| status | String | Yes | scheduled/completed/missed/cancelled/rescheduled |
| missed_count | Number | Auto | Times this session was missed |
| completed_at | DateTime | No | Completion timestamp |
| created_at | DateTime | Auto | Creation timestamp |

### Indexes

| Index | Fields | Purpose |
|-------|--------|---------|
| user_time | user_id, start_time | Time-based queries |
| user_status | user_id, status | Status filtering |
| schedule | schedule_id | Schedule sessions lookup |

### Status Enum Values

| Value | Description |
|-------|-------------|
| scheduled | Upcoming session |
| completed | User marked complete |
| missed | Past end time without completion |
| cancelled | User cancelled |
| rescheduled | Moved from missed status |

### Sample Document

```json
{
    "_id": "ObjectId('507f1f77bcf86cd799439014')",
    "user_id": "507f1f77bcf86cd799439011",
    "schedule_id": "507f1f77bcf86cd799439013",
    "subject_id": "507f1f77bcf86cd799439012",
    "subject_name": "Calculus",
    "title": "Calculus Study Session",
    "start_time": "2026-01-15T09:00:00Z",
    "end_time": "2026-01-15T10:30:00Z",
    "status": "completed",
    "missed_count": 0,
    "completed_at": "2026-01-15T10:25:00Z",
    "created_at": "2026-01-13T07:00:00Z"
}
```

---

## 10.6 reminders

Stores notification records for session and deadline alerts.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| _id | ObjectId | Auto | Unique identifier |
| user_id | String | Yes | Owner user reference |
| session_id | String | No | Related session (if applicable) |
| type | String | Yes | Reminder category |
| title | String | Yes | Short notification title |
| message | String | Yes | Full notification text |
| scheduled_for | DateTime | Yes | Delivery time |
| status | String | Yes | pending/sent/dismissed |
| sent_at | DateTime | No | Actual delivery time |
| created_at | DateTime | Auto | Creation timestamp |

### Indexes

| Index | Fields | Purpose |
|-------|--------|---------|
| user_pending | user_id, status, scheduled_for | Pending reminders |
| delivery | scheduled_for, status | Delivery queue |

### Type Enum Values

| Value | Description |
|-------|-------------|
| upcoming | Session starting soon |
| start | Session start time |
| deadline | Exam approaching |
| motivation | Encouragement message |
| reschedule | Missed session moved |

### Sample Document

```json
{
    "_id": "ObjectId('507f1f77bcf86cd799439016')",
    "user_id": "507f1f77bcf86cd799439011",
    "session_id": "507f1f77bcf86cd799439014",
    "type": "upcoming",
    "title": "Calculus in 1 hour",
    "message": "Your Calculus session starts at 9:00 AM. Get ready!",
    "scheduled_for": "2026-01-15T08:00:00Z",
    "status": "sent",
    "sent_at": "2026-01-15T08:00:05Z",
    "created_at": "2026-01-14T20:00:00Z"
}
```

---

## 10.7 Database Initialization

### Connection Setup

```python
from motor.motor_asyncio import AsyncIOMotorClient

client = AsyncIOMotorClient(MONGODB_URI)
db = client[MONGODB_DATABASE]

# Collection accessors
users = db["users"]
subjects = db["subjects"]
schedules = db["schedules"]
sessions = db["sessions"]
reminders = db["reminders"]
```

### Index Creation

```python
# Create indexes on startup
await users.create_index("email", unique=True)
await subjects.create_index([("user_id", 1), ("name", 1)], unique=True)
await sessions.create_index([("user_id", 1), ("start_time", 1)])
await reminders.create_index([("user_id", 1), ("status", 1), ("scheduled_for", 1)])
```

### Default Test User

| Field | Value |
|-------|-------|
| Email | student@example.com |
| Password | password123 |
| Name | Test Student |
