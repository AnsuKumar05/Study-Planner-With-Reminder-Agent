# 6. System Design

## 6.1 System Architecture

The Smart Study Planner follows a layered architecture with AI agent orchestration at its core.

```mermaid
flowchart LR
    A[Browser] --> B[StaticFiles]
    B --> C[FastAPI]
    C --> D[Routes]

    E[ChatService] --> F[ADKAgents]
    F --> G[GeminiAPI]
    E --> H[(MongoDB)]
```

The architecture diagram illustrates the request flow from browser to backend. The browser loads static HTML/CSS/JavaScript files served by FastAPI, then makes API calls to route handlers. Chat requests delegate to the ChatService which selects and invokes the appropriate ADK agent. Agents communicate with Gemini for natural language understanding while MongoDB stores users, subjects, schedules, sessions, and reminders. This separation ensures AI orchestration remains decoupled from web handling concerns.

## 6.2 Multi-Agent Architecture

The system employs two specialized ADK agents with distinct responsibilities:

```mermaid
flowchart LR
    A[ChatRouter] --> B[IntentDetect]
    B --> C[SchedulerAgent]
    B --> D[ReminderAgent]

    C --> E[17 Tools]
    D --> F[8 Tools]
    E --> G[(MongoDB)]
    F --> G
```

The multi-agent architecture shows query routing based on intent detection. The chat router analyzes incoming messages for scheduling-related keywords (schedule, add, move, cancel) or reminder-related keywords (remind, missed, notification). The Scheduler Agent handles timetable creation and modification with 17 specialized tools. The Reminder Agent manages notifications and missed session recovery with 8 tools. Both agents share database access through their respective tool sets, enabling coordinated operation.

## 6.3 Scheduler Agent Tool Organization

```mermaid
flowchart LR
    A[SchedulerAgent] --> B[QueryTools]
    B --> C[CreateTools]
    C --> D[ModifyTools]

    D --> E[AdaptiveTools]
    E --> F[get_patterns]
    F --> G[optimal_times]
    G --> H[suggestions]
```

The Scheduler Agent organizes its 17 tools into four functional groups. Query tools retrieve subjects, exams, sessions, and compliance statistics. Creation tools generate schedules, sessions, and subjects. Modification tools enable moving, canceling, extending, and swapping sessions through natural language commands. Adaptive tools analyze productivity patterns, identify optimal study times, and generate optimization suggestions. This layered organization enables complex scheduling workflows through tool composition.

## 6.4 Database Collection Structure

```mermaid
erDiagram
    users {
        ObjectId _id PK
        string email
        string password_hash
        object preferences
    }
    subjects {
        ObjectId _id PK
        string user_id FK
        string name
        string priority
        datetime exam_date
    }
    schedules {
        ObjectId _id PK
        string user_id FK
        datetime week_start
        array session_ids
    }
    sessions {
        ObjectId _id PK
        string user_id FK
        string schedule_id FK
        string subject_id FK
        datetime start_time
        string status
    }
    reminders {
        ObjectId _id PK
        string user_id FK
        string session_id FK
        string type
        datetime scheduled_for
    }
    users ||--o{ subjects : owns
    users ||--o{ schedules : creates
    schedules ||--o{ sessions : contains
    users ||--o{ reminders : receives
```

The collection structure diagram depicts five MongoDB collections supporting the study planning workflow. Users store authentication and preferences. Subjects track academic topics with priorities, exam dates, and weekly hour goals. Schedules represent weekly containers linking to their constituent sessions. Sessions store individual study blocks with start/end times, subject references, and completion status. Reminders track notifications with type, timing, and delivery status. Document references use string IDs for cross-collection relationships.

## 6.5 Session Lifecycle Flow

```mermaid
flowchart LR
    A[Create] --> B[Scheduled]
    B --> C[Completed]
    B --> D[Missed]

    D --> E[Rescheduled]
    E --> C
    B --> F[Cancelled]
```

The session lifecycle shows all possible state transitions. Sessions are created in the scheduled state. Users can mark sessions as completed, or if unattended past their end time, they transition to missed. The Reminder Agent can reschedule missed sessions, moving them to new time slots. Users may also cancel scheduled sessions. Rescheduled sessions follow the same lifecycle, potentially completing or being missed again. This state machine enables comprehensive tracking of study session outcomes.

## 6.6 API Endpoint Design

### Authentication Endpoints

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| POST | `/api/auth/register` | email, password, name | User object |
| POST | `/api/auth/login` | email, password | JWT token |
| GET | `/api/auth/me` | - | Current user |

### Subject Endpoints

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| GET | `/api/subjects` | - | Subject list |
| POST | `/api/subjects` | name, priority, exam_date | Created subject |
| PATCH | `/api/subjects/{id}` | Updated fields | Updated subject |
| DELETE | `/api/subjects/{id}` | - | Success message |

### Schedule Endpoints

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| POST | `/api/schedules/generate` | preferences | Generated schedule |
| GET | `/api/schedules/current` | - | Current week schedule |
| GET | `/api/schedules` | - | Recent schedules |

### Session Endpoints

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| GET | `/api/sessions` | date_range | Session list |
| GET | `/api/sessions/upcoming` | - | Next 5 sessions |
| POST | `/api/sessions/{id}/complete` | - | Updated session |
| POST | `/api/sessions/{id}/missed` | - | Updated session |

### Chat Endpoint

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| POST | `/api/chat` | message | Agent response |

## 6.7 Adaptive Learning Flow

```mermaid
flowchart LR
    A[CompletedSessions] --> B[ExtractPatterns]
    B --> C[CalcRates]
    C --> D[RankHours]

    D --> E[StorePatterns]
    E --> F[QueryOptimal]
    F --> G[ApplySchedule]
    G --> H[ImprovedTimetable]
```

The adaptive learning flow shows how historical data improves scheduling. Completed session records feed into pattern extraction, which calculates completion rates by hour and day. Hour ranking identifies high, medium, and low productivity windows. Patterns store in user-specific cache. When generating schedules, the agent queries optimal times and applies recommendations, prioritizing high-priority subjects during peak productivity hours. This creates a feedback loop where schedules improve based on demonstrated user behavior.

## 6.8 Security Design

### Authentication Security

| Mechanism | Implementation |
|-----------|----------------|
| Password Storage | bcrypt hash with salt |
| Token Signing | HS256 algorithm with secret key |
| Token Expiration | Configurable (default 24 hours) |
| Token Validation | Signature + expiration check |

### Input Validation

| Input Type | Validation |
|------------|------------|
| Chat Message | Length limit |
| Date/Time | ISO format parsing |
| Priority | Enum whitelist |
| Session Duration | Range 15-240 minutes |

### Authorization

| Resource | Access Control |
|----------|----------------|
| Subjects | User-owned only |
| Sessions | User-owned only |
| Schedules | User-owned only |
| Reminders | User-owned only |
