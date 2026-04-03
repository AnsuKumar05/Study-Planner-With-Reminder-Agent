# 2. Modules Description

## 2.1 Frontend Dashboard Module

The frontend delivers a responsive single-page dashboard through static HTML, CSS, and JavaScript served by FastAPI. The interface provides real-time visibility into study schedules, reminders, and compliance metrics.

### Dashboard Components

| Component | Function |
|-----------|----------|
| Schedule View | Weekly calendar showing sessions with subject colors |
| Upcoming Sessions | List of next 5 scheduled sessions with times |
| Reminders Panel | Pending notifications awaiting acknowledgment |
| Metrics Cards | Compliance rate, current streak, weekly hours |
| Chat Interface | Natural language interaction with agents |

The JavaScript module manages API calls for session status updates (complete/missed), reminder acknowledgment, and chat message submission. Sessions display with subject-specific colors for visual organization.

## 2.2 API Backend Module

The FastAPI backend provides RESTful endpoints organized into nine route modules:

### Route Structure

| Router | Prefix | Function |
|--------|--------|----------|
| `auth` | `/api/auth` | User registration, login, profile |
| `subjects` | `/api/subjects` | Subject CRUD operations |
| `schedules` | `/api/schedules` | Schedule generation and retrieval |
| `sessions` | `/api/sessions` | Session listing and status updates |
| `reminders` | `/api/reminders` | Reminder generation and listing |
| `metrics` | `/api/metrics` | Compliance and weekly statistics |
| `chat` | `/api/chat` | Agent interaction endpoint |
| `analytics` | `/api/analytics` | Pattern analysis data |
| `notifications` | `/api/notifications` | Notification delivery |

The application uses CORS middleware for cross-origin requests and mounts the static directory for frontend serving.

## 2.3 Authentication Module

JWT-based authentication secures user-specific endpoints:

- **Registration**: Email/password validation, bcrypt hashing
- **Login**: Credential verification, token generation
- **Token Validation**: Bearer token extraction, expiration checking
- **User Context**: Request-scoped user ID extraction for database queries

Tokens contain user ID and expiration timestamp, signed with a configurable secret key.

## 2.4 Scheduler Agent Module

The Scheduler Agent generates and modifies study schedules using 17 registered tools. Located in `agents/scheduler_agent.py`:

### Agent Configuration

```python
scheduler_agent = Agent(
    model=settings.agent_model,
    name="scheduler_agent",
    description="Generates and modifies study schedules using natural language commands",
    instruction=SCHEDULER_INSTRUCTION,
    tools=[
        # Query tools (6)
        FunctionTool(get_user_subjects),
        FunctionTool(get_upcoming_exams),
        FunctionTool(get_existing_sessions),
        FunctionTool(get_sessions_for_date),
        FunctionTool(get_user_compliance_stats),
        FunctionTool(find_session_by_subject_and_date),
        # Creation tools (4)
        FunctionTool(create_subject),
        FunctionTool(create_study_session),
        FunctionTool(create_schedule),
        FunctionTool(add_quick_session),
        # Modification tools (4)
        FunctionTool(move_session),
        FunctionTool(cancel_session),
        FunctionTool(extend_session),
        FunctionTool(swap_sessions),
        # Adaptive tools (3)
        FunctionTool(get_user_patterns),
        FunctionTool(get_optimal_study_times),
        FunctionTool(suggest_schedule_optimization),
    ],
    generate_content_config=GenerateContentConfig(
        temperature=0.4,
        top_p=0.9,
    ),
)
```

The instruction prompt guides the agent through schedule generation workflows, modification handling, and recommendation logic.

## 2.5 Reminder Agent Module

The Reminder Agent maintains student engagement through context-aware notifications:

### Agent Configuration

```python
reminder_agent = Agent(
    model=settings.agent_model,
    name="reminder_agent",
    description="Provides context-aware reminders and handles rescheduling",
    instruction=REMINDER_INSTRUCTION,
    tools=[
        FunctionTool(get_upcoming_sessions_for_reminders),
        FunctionTool(get_upcoming_exams),
        FunctionTool(get_user_compliance_stats),
        FunctionTool(get_missed_sessions),
        FunctionTool(create_reminder),
        FunctionTool(reschedule_session),
        FunctionTool(get_existing_sessions),
        FunctionTool(get_sessions_for_date),
    ],
    generate_content_config=GenerateContentConfig(
        temperature=0.6,
        top_p=0.9,
    ),
)
```

Higher temperature (0.6) enables more varied, conversational reminder messages.

## 2.6 Agent Tools Module

Located in `agents/tools.py`, this module provides shared functions for both agents:

### Query Tools

| Tool | Function |
|------|----------|
| get_user_subjects | List all subjects with priorities and exam dates |
| get_upcoming_exams | Filter subjects by exam date within N days |
| get_existing_sessions | Retrieve sessions in a date range |
| get_sessions_for_date | Get all sessions for a specific date |
| get_user_compliance_stats | Calculate completion rates and streaks |
| find_session_by_subject_and_date | Locate specific session for modification |

### Creation Tools

| Tool | Function |
|------|----------|
| create_subject | Add new subject with priority and exam date |
| create_schedule | Create weekly schedule container |
| create_study_session | Add session to schedule |
| add_quick_session | One-step session creation with defaults |

### Modification Tools

| Tool | Function |
|------|----------|
| move_session | Change session start time |
| cancel_session | Mark session as cancelled with reason |
| extend_session | Add minutes to session duration |
| swap_sessions | Exchange times of two sessions |

### Reminder Tools

| Tool | Function |
|------|----------|
| get_upcoming_sessions_for_reminders | Find sessions needing notifications |
| get_missed_sessions | Identify sessions past due without completion |
| create_reminder | Generate notification record |
| reschedule_session | Move missed session to new time |

## 2.7 Pattern Service Module

Located in `app/services/pattern_service.py`, this module analyzes study behavior:

### Productivity Analysis

Calculates completion rates by:
- Hour of day (0-23)
- Day of week (0-6)
- Subject

### Optimal Time Identification

Ranks time slots by historical completion rate to recommend scheduling windows.

### Optimization Suggestions

Compares current schedule against productivity patterns to suggest improvements.

## 2.8 Reminder Service Module

Located in `app/services/reminder_service.py`:

### Reminder Generation

Creates appropriate reminders based on:
- Session start time proximity
- Exam deadline approach
- Compliance rate thresholds
- Streak maintenance

### Message Personalization

Varies message content based on context to avoid repetitive notifications.

## 2.9 Notification Service Module

Located in `app/services/notification_service.py`:

### Delivery Management

Tracks reminder delivery status and timing for analytics.

### Channel Routing

Prepares notifications for delivery (currently browser-based, extensible to push/email).

## 2.10 Database Module

The database layer uses PyMongo with async support:

### Connection Management

`app/database.py` configures:
- Async MongoDB client with connection pooling
- Database selection based on configuration
- Collection accessors for each document type

### Collections

| Collection | Documents |
|------------|-----------|
| users | Authentication and preferences |
| subjects | Subject metadata and goals |
| schedules | Weekly timetable containers |
| sessions | Individual study blocks |
| reminders | Notification records |
