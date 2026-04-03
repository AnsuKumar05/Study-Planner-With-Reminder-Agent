# 0. Synopsis

The Smart Study Planner is an AI-powered academic scheduling assistant that helps students manage their study time through intelligent schedule generation, adaptive reminders, and compliance tracking. Built on a modern technology stack combining FastAPI for the backend, MongoDB for flexible document storage, and Google's Agent Development Kit (ADK) for multi-agent orchestration, the system transforms passive study planning into an interactive, personalized experience that adapts to individual learning patterns and academic priorities. The platform addresses the persistent challenge students face in allocating study time effectively across multiple subjects while accounting for varying exam dates, subject priorities, and personal productivity patterns. The ADK-powered architecture employs two specialized agents working in concert: the Scheduler Agent generates optimized study timetables by analyzing subject priorities, upcoming exam dates, user compliance patterns, and optimal productivity windows discovered through behavioral analysis; the Reminder Agent maintains student engagement through context-aware notifications, deadline alerts, motivational messages when compliance drops, and automatic rescheduling of missed sessions. The Scheduler Agent registers 17 tools organized into query functions (retrieving subjects, exams, existing sessions, compliance statistics), creation functions (building schedules, sessions, and subjects), modification functions (moving, canceling, extending, and swapping sessions via natural language commands), and adaptive learning functions (analyzing productivity patterns, identifying optimal study times, and suggesting schedule optimizations). The Reminder Agent operates with 8 tools focused on session monitoring, reminder generation, and missed session recovery. The MongoDB database stores documents across five collections: users with authentication credentials and preferences, subjects with priority levels, exam dates, and weekly hour goals, schedules representing weekly timetable containers, sessions as individual study blocks with start/end times and completion status, and reminders tracking notification delivery and timing. The adaptive learning subsystem analyzes historical session data to identify patterns in completion rates by hour of day and day of week, enabling the system to schedule high-priority subjects during periods of demonstrated high productivity and avoid times with historically low completion rates. The natural language interface accepts conversational commands like "move my calculus session to tomorrow at 3pm" or "add a quick chemistry session for 2 hours Friday" enabling schedule modifications without navigating complex interfaces. The compliance tracking module calculates weekly completion rates, maintains study streaks, aggregates hours per subject, and identifies subjects falling behind their weekly goals. The frontend delivers a responsive dashboard showing upcoming sessions, pending reminders, compliance metrics, and an AI chat interface for direct agent interaction. Future enhancements could integrate calendar synchronization, mobile push notifications, collaborative study group scheduling, and predictive analytics that anticipate optimal study patterns before exam periods based on historical performance data.


---

# 1. Introduction

## 1.1 Problem Statement

Students consistently struggle to manage their study time effectively across multiple subjects with competing demands. Traditional calendar applications lack academic context—they treat a calculus review session the same as a coffee meeting, ignoring subject priorities, exam proximity, and learning science principles like spaced repetition and cognitive load management. Students often create study schedules that are overly ambitious or poorly distributed, leading to burnout before exams or inadequate coverage of high-priority material. When life disrupts planned sessions, manual rescheduling is tedious and often abandoned, causing gaps in study coverage that compound over time. Generic reminder systems provide no academic context, sending notifications that lack urgency calibration based on upcoming exams or motivation based on recent compliance patterns. The absence of feedback loops means students receive no insight into their study habits, making it difficult to identify productivity patterns or improve scheduling decisions.

## 1.2 Objectives

The Smart Study Planner addresses these challenges through the following objectives:

- **Intelligent Schedule Generation**: Use AI to create optimized study timetables that balance subject priorities, exam dates, and available time slots
- **Adaptive Learning**: Analyze historical session data to identify productivity patterns and schedule sessions during optimal performance windows
- **Natural Language Control**: Enable schedule modifications through conversational commands rather than complex interface navigation
- **Context-Aware Reminders**: Generate notifications calibrated to exam proximity, session importance, and student compliance history
- **Automatic Rescheduling**: Detect missed sessions and automatically reschedule them to available time slots
- **Compliance Tracking**: Monitor study session completion rates, streaks, and per-subject hours to provide actionable feedback
- **Multi-Agent Orchestration**: Coordinate specialized agents for scheduling and reminders with shared tool access
- **Subject Management**: Track subjects with priority levels, weekly hour goals, and exam dates

## 1.3 Scope

The system encompasses the following functional areas:

| Component | Coverage |
|-----------|----------|
| Agents | Scheduler Agent (17 tools), Reminder Agent (8 tools) |
| Schedule Operations | Generate, view, modify (move/cancel/extend/swap), quick-add sessions |
| Session States | Scheduled, completed, missed, rescheduled |
| Reminder Types | Upcoming, start, deadline, motivation, reschedule |
| Subject Attributes | Name, priority (critical/high/medium/low), exam date, weekly hours goal, color |
| Compliance Metrics | Weekly completion rate, study streaks, hours per subject, missed session count |
| Adaptive Features | Productivity patterns by hour/day, optimal time recommendations, optimization suggestions |
| Authentication | JWT-based user login |
| Data Storage | MongoDB with 5 collections |

The application processes schedule requests through natural language or direct API calls. Sessions can be scheduled at any time with minute-level precision, not just on the hour. The system learns from completed and missed session patterns to improve future scheduling recommendations. Real-time calendar synchronization with external services (Google Calendar, Outlook) is outside the current scope, as is multi-user collaborative scheduling. The system focuses on individual student scheduling rather than institutional timetable management.


---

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


---

# 3. System Specification

## 3.1 Hardware Requirements

### Development Environment

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Processor | Dual-core 2.0 GHz | Quad-core 3.0 GHz |
| RAM | 4 GB | 8 GB |
| Storage | 500 MB available | 2 GB available |
| Network | Broadband internet | Stable broadband connection |

### Production Server

| Component | Specification |
|-----------|---------------|
| Processor | 4+ cores |
| RAM | 8 GB minimum |
| Storage | SSD with 20 GB available |
| Network | 100 Mbps minimum bandwidth |

## 3.2 Software Requirements

### Runtime Environment

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.10+ | Application runtime |
| MongoDB | 6.0+ | Document storage |
| pip | Latest | Package management |

### Operating System Compatibility

| OS | Support Level |
|----|---------------|
| Windows 10/11 | Full support |
| Ubuntu 20.04+ | Full support |
| macOS 12+ | Full support |
| Docker | Container deployment supported |

## 3.3 Python Dependencies

### Core Framework

| Package | Version | Function |
|---------|---------|----------|
| fastapi | >=0.115.0 | Web framework |
| uvicorn[standard] | >=0.32.0 | ASGI server |
| python-multipart | >=0.0.17 | Form handling |
| pydantic | >=2.10.0 | Data validation |
| pydantic-settings | >=2.6.0 | Configuration |

### Database Layer

| Package | Version | Function |
|---------|---------|----------|
| pymongo | >=4.8.0 | MongoDB driver |
| motor | >=3.5.0 | Async MongoDB driver |

### Authentication

| Package | Version | Function |
|---------|---------|----------|
| python-jose[cryptography] | >=3.3.0 | JWT handling |
| passlib[bcrypt] | >=1.7.4 | Password hashing |

### AI Integration

| Package | Version | Function |
|---------|---------|----------|
| google-adk | >=1.0.0 | Agent Development Kit |
| google-genai | >=1.0.0 | Gemini API client |

### Utilities

| Package | Version | Function |
|---------|---------|----------|
| python-dotenv | >=1.0.1 | Environment loading |

## 3.4 External Services

### Google AI Platform

| Requirement | Details |
|-------------|---------|
| API Key | Google AI API key with Gemini access |
| Model | Configurable (default: gemini-2.0-flash) |
| Rate Limits | Subject to Google API quotas |
| Network | HTTPS access to Google AI endpoints |

### MongoDB

| Requirement | Details |
|-------------|---------|
| Instance | Local or cloud (MongoDB Atlas) |
| Authentication | Username/password |
| Database | study_planner (default) |
| Replica Set | Optional for production |

## 3.5 Browser Requirements

### Client-Side Compatibility

| Browser | Minimum Version |
|---------|-----------------|
| Google Chrome | 90+ |
| Mozilla Firefox | 88+ |
| Microsoft Edge | 90+ |
| Safari | 14+ |

### Required Features

- JavaScript enabled
- Local Storage for token persistence
- Fetch API support
- CSS Grid/Flexbox support

## 3.6 Network Configuration

### Port Requirements

| Port | Protocol | Service |
|------|----------|---------|
| 8000 | HTTP | FastAPI application (default) |
| 27017 | TCP | MongoDB |

### Firewall Rules

For production deployment:
- Allow inbound HTTP/HTTPS traffic
- Allow outbound HTTPS to Google AI endpoints
- Restrict MongoDB port to internal network

## 3.7 Environment Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| MONGODB_URI | MongoDB connection string | `mongodb://user:pass@localhost:27017/` |
| MONGODB_DATABASE | Database name | `study_planner` |
| GOOGLE_API_KEY | Google AI API key | `AIza...` |
| JWT_SECRET_KEY | Token signing secret | Random 32+ character string |

### Optional Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| HOST | 0.0.0.0 | Server bind address |
| PORT | 8000 | Server port |
| AGENT_MODEL | gemini-2.0-flash | AI model for agents |
| JWT_EXPIRATION_HOURS | 24 | Token lifetime |

## 3.8 Database Sizing

### Estimated Storage

| Collection | Records/Year | Size per Doc | Total |
|------------|--------------|--------------|-------|
| users | 1,000 | ~1 KB | ~1 MB |
| subjects | 5,000 | ~0.5 KB | ~2.5 MB |
| schedules | 50,000 | ~0.5 KB | ~25 MB |
| sessions | 500,000 | ~1 KB | ~500 MB |
| reminders | 1,000,000 | ~0.5 KB | ~500 MB |

Total estimated database size: ~1 GB for 1,000 active users over one academic year.


---

# 4. Software Description

## 4.1 Schedule Generation Pipeline

The schedule generation pipeline transforms user context into optimized study timetables through a multi-stage workflow.

### Context Gathering

The Scheduler Agent collects data through tool calls:

1. **get_user_subjects**: Retrieve all subjects with priorities and exam dates
2. **get_upcoming_exams**: Identify subjects with exams within the planning window
3. **get_existing_sessions**: Check for scheduling conflicts
4. **get_optimal_study_times**: Fetch productivity pattern recommendations
5. **get_user_compliance_stats**: Understand historical completion rates

### Priority Scoring

Subjects receive priority scores based on multiple factors:

| Factor | Weight | Calculation |
|--------|--------|-------------|
| Priority Level | 40% | critical=4, high=3, medium=2, low=1 |
| Exam Proximity | 35% | 1/days_until_exam (capped at 30 days) |
| Weekly Goal Gap | 15% | (goal_hours - studied_hours) / goal_hours |
| Compliance Rate | 10% | Lower completion = higher priority |

### Time Slot Allocation

```python
total_study_hours = sum(subject.weekly_hours_goal for subject in subjects)
available_slots = get_available_time_slots(week_start, week_end)

for subject in sorted(subjects, key=lambda s: s.priority_score, reverse=True):
    allocated_hours = 0
    while allocated_hours < subject.weekly_hours_goal:
        best_slot = find_optimal_slot(subject, available_slots, patterns)
        create_session(subject, best_slot)
        available_slots.remove(best_slot)
        allocated_hours += best_slot.duration
```

## 4.2 Adaptive Learning Algorithm

The pattern service analyzes historical data to improve scheduling:

### Data Collection

For each completed or missed session:

```python
pattern_entry = {
    "hour": session.start_time.hour,
    "day_of_week": session.start_time.weekday(),
    "subject_id": session.subject_id,
    "completed": session.status == "completed",
    "duration": (session.end_time - session.start_time).total_seconds() / 3600
}
```

### Productivity Rate Calculation

```python
def calculate_hourly_productivity(sessions):
    hourly_stats = {h: {"completed": 0, "total": 0} for h in range(24)}
    
    for session in sessions:
        hour = session.start_time.hour
        hourly_stats[hour]["total"] += 1
        if session.status == "completed":
            hourly_stats[hour]["completed"] += 1
    
    return {
        hour: stats["completed"] / stats["total"] if stats["total"] > 0 else 0
        for hour, stats in hourly_stats.items()
    }
```

### Optimal Time Recommendation

```python
def get_optimal_study_times(user_id, min_sessions=3):
    patterns = calculate_hourly_productivity(get_user_sessions(user_id))
    
    # Filter hours with sufficient data
    reliable_hours = {
        h: rate for h, rate in patterns.items() 
        if session_count[h] >= min_sessions
    }
    
    # Rank by completion rate
    ranked = sorted(reliable_hours.items(), key=lambda x: x[1], reverse=True)
    
    return {
        "high_productivity": [h for h, r in ranked if r >= 0.8],
        "medium_productivity": [h for h, r in ranked if 0.5 <= r < 0.8],
        "low_productivity": [h for h, r in ranked if r < 0.5]
    }
```

## 4.3 Natural Language Processing

The system interprets conversational commands through the agent's language model:

### Command Recognition

| User Input | Parsed Intent | Tool Call |
|------------|---------------|-----------|
| "Move calculus to 3pm tomorrow" | modify_session | move_session(session_id, new_time) |
| "Cancel today's physics" | cancel_session | cancel_session(session_id, reason) |
| "Add 30 minutes to math" | extend_session | extend_session(session_id, 30) |
| "Swap morning and afternoon" | swap_sessions | swap_sessions(id1, id2) |
| "Add chemistry at 9:42 AM" | quick_add | add_quick_session(subject, time) |

### Session Finding

Natural language references require session lookup:

```python
def find_session_by_subject_and_date(user_id, subject_name, date_str):
    """Find a session matching subject and date description."""
    # Parse date string (today, tomorrow, Monday, 2024-01-15)
    target_date = parse_date_reference(date_str)
    
    # Find sessions for that day
    sessions = get_sessions_for_date(user_id, target_date)
    
    # Match subject name (case-insensitive, partial match)
    matching = [
        s for s in sessions 
        if subject_name.lower() in s.subject_name.lower()
    ]
    
    return matching[0] if matching else None
```

## 4.4 Reminder Generation Logic

The Reminder Agent creates context-aware notifications:

### Reminder Types and Timing

| Type | Trigger | Timing |
|------|---------|--------|
| upcoming | Session approaching | 1-2 hours before |
| start | Session begins | At start time |
| deadline | Exam approaching | 7, 3, 1 days before |
| motivation | Low compliance | Weekly if rate < 60% |
| reschedule | Session missed | Immediately after |

### Message Construction

```python
def construct_reminder_message(reminder_type, context):
    if reminder_type == "upcoming":
        return f"📚 {context.subject} starts in {context.hours_until} hour(s). Get ready!"
    
    elif reminder_type == "deadline":
        days = context.days_until_exam
        studied = context.hours_studied
        return f"⚠️ Your {context.subject} exam is in {days} days. You've studied {studied} hours so far."
    
    elif reminder_type == "motivation":
        rate = context.compliance_rate
        streak = context.current_streak
        return f"💪 Your completion rate is {rate}%. {streak} day streak! Keep going!"
```

## 4.5 Session State Machine

Sessions transition through defined states:

### State Transitions

| Current State | Event | New State |
|---------------|-------|-----------|
| scheduled | User marks complete | completed |
| scheduled | Time passes + no action | missed |
| scheduled | User cancels | cancelled |
| missed | Agent reschedules | rescheduled |
| rescheduled | User marks complete | completed |

### Missed Session Detection

```python
def detect_missed_sessions(user_id):
    """Find sessions past their end time without completion."""
    now = datetime.utcnow()
    
    return sessions.find({
        "user_id": user_id,
        "status": "scheduled",
        "end_time": {"$lt": now}
    })
```

## 4.6 Compliance Calculation

The metrics module calculates study performance:

### Weekly Compliance Rate

```python
def calculate_weekly_compliance(user_id, week_start):
    sessions = get_sessions_in_range(user_id, week_start, week_start + 7 days)
    
    completed = sum(1 for s in sessions if s.status == "completed")
    total = len(sessions)
    
    return (completed / total * 100) if total > 0 else 0
```

### Study Streak Calculation

```python
def calculate_streak(user_id):
    """Count consecutive days with at least one completed session."""
    today = datetime.utcnow().date()
    streak = 0
    
    for days_ago in range(365):  # Max streak lookup
        check_date = today - timedelta(days=days_ago)
        day_sessions = get_sessions_for_date(user_id, check_date)
        
        if any(s.status == "completed" for s in day_sessions):
            streak += 1
        else:
            break
    
    return streak
```

### Per-Subject Hours

```python
def get_hours_by_subject(user_id, start_date, end_date):
    pipeline = [
        {"$match": {
            "user_id": user_id,
            "status": "completed",
            "start_time": {"$gte": start_date, "$lte": end_date}
        }},
        {"$group": {
            "_id": "$subject_id",
            "total_hours": {"$sum": "$duration_hours"}
        }}
    ]
    return list(sessions.aggregate(pipeline))
```

## 4.7 Schedule Modification Operations

### Move Session

```python
def move_session(session_id, new_start_time):
    """Move a session to a new time slot."""
    session = sessions.find_one({"_id": ObjectId(session_id)})
    duration = session.end_time - session.start_time
    
    sessions.update_one(
        {"_id": ObjectId(session_id)},
        {"$set": {
            "start_time": new_start_time,
            "end_time": new_start_time + duration
        }}
    )
    return f"Moved {session.subject_name} to {new_start_time.strftime('%I:%M %p')}"
```

### Extend Session

```python
def extend_session(session_id, additional_minutes):
    """Add time to a session's duration."""
    sessions.update_one(
        {"_id": ObjectId(session_id)},
        {"$inc": {"end_time": timedelta(minutes=additional_minutes)}}
    )
```

### Swap Sessions

```python
def swap_sessions(session_id_1, session_id_2):
    """Exchange the time slots of two sessions."""
    s1 = sessions.find_one({"_id": ObjectId(session_id_1)})
    s2 = sessions.find_one({"_id": ObjectId(session_id_2)})
    
    # Swap start and end times
    sessions.update_one({"_id": s1._id}, {"$set": {
        "start_time": s2.start_time,
        "end_time": s2.end_time
    }})
    sessions.update_one({"_id": s2._id}, {"$set": {
        "start_time": s1.start_time,
        "end_time": s1.end_time
    }})
```

## 4.8 Multi-Agent Coordination

The chat endpoint routes queries to appropriate agents:

```python
async def process_chat(user_id: str, message: str):
    # Analyze intent
    if any(kw in message.lower() for kw in ["schedule", "session", "add", "move", "cancel"]):
        agent = scheduler_agent
    elif any(kw in message.lower() for kw in ["remind", "notification", "missed"]):
        agent = reminder_agent
    else:
        agent = scheduler_agent  # Default
    
    # Inject user context
    context = {"user_id": user_id}
    
    # Run agent
    response = await agent.run(message, context=context)
    return response.text
```


---

# 5. System Analysis

## 5.1 Comparative Analysis

The Smart Study Planner is evaluated against existing scheduling solutions:

### Feature Comparison

| Feature | Smart Planner | Google Calendar | Notion | MyStudyLife | Todoist |
|---------|---------------|-----------------|--------|-------------|---------|
| AI Schedule Generation | Yes | No | No | No | No |
| Subject Prioritization | Yes | No | Manual | Yes | Manual |
| Exam-Aware Scheduling | Yes | No | No | Yes | No |
| Natural Language Control | Yes | Limited | No | No | Limited |
| Adaptive Learning | Yes | No | No | No | No |
| Context-Aware Reminders | Yes | Basic | Basic | Yes | Basic |
| Auto-Rescheduling | Yes | No | No | No | No |
| Compliance Tracking | Yes | No | No | Yes | Yes |
| Study Streaks | Yes | No | No | Yes | Yes |
| Multi-Agent Architecture | Yes | N/A | N/A | N/A | N/A |

### Existing Solution Limitations

| Solution | Primary Limitation |
|----------|-------------------|
| Google Calendar | No academic context, no AI assistance |
| Notion | Complex setup, no automation |
| MyStudyLife | No AI, limited scheduling intelligence |
| Todoist | Task-focused, not time-block scheduling |
| Paper Planners | No reminders, no tracking |

## 5.2 SWOT Analysis

### Strengths

| Strength | Description |
|----------|-------------|
| AI-Powered Scheduling | Intelligent timetable generation based on priorities and exams |
| Adaptive Learning | Schedules improve based on user behavior patterns |
| Natural Language Interface | Conversational commands for schedule modifications |
| Context-Aware Reminders | Notifications calibrated to exam proximity and compliance |
| Auto-Rescheduling | Missed sessions automatically moved to available slots |
| Multi-Agent Architecture | Specialized agents for scheduling and reminders |
| Compliance Tracking | Detailed metrics on study habits |
| Minute-Level Precision | Sessions can start at any time, not just on the hour |

### Weaknesses

| Weakness | Description |
|----------|-------------|
| API Dependency | Requires Google AI API access |
| Learning Curve | Initial data needed for pattern learning |
| English Only | Optimized for English natural language |
| No Calendar Sync | External calendar integration not included |
| Internet Required | Offline mode not supported |

### Opportunities

| Opportunity | Potential |
|-------------|-----------|
| Calendar Integration | Sync with Google Calendar, Outlook |
| Mobile App | Native iOS/Android applications |
| Push Notifications | Real-time mobile alerts |
| Study Groups | Collaborative scheduling features |
| Pomodoro Integration | Built-in focus timer with breaks |
| Performance Predictions | ML-based exam score predictions |

### Threats

| Threat | Risk |
|--------|------|
| API Cost Changes | Google AI pricing fluctuations |
| Competition | Established apps adding AI features |
| Model Updates | Gemini model deprecation |
| Data Privacy | User study data sensitivity |

## 5.3 Feasibility Analysis

### Technical Feasibility

| Factor | Assessment |
|--------|------------|
| Technology Maturity | FastAPI, MongoDB, ADK all production-ready |
| Integration Complexity | Standard REST patterns |
| Skill Requirements | Python, MongoDB, AI basics sufficient |
| Infrastructure Needs | Standard web server, MongoDB instance |

### Operational Feasibility

| Factor | Assessment |
|--------|------------|
| User Training | Minimal; natural language interface intuitive |
| Maintenance | Low; containerized deployment supported |
| Content Updates | User-managed subjects and schedules |
| Support | Self-service metrics reduce support needs |

### Economic Feasibility

| Cost Category | Estimate |
|---------------|----------|
| Development | Completed (existing codebase) |
| Infrastructure | $50-200/month (VPS + MongoDB) |
| API Usage | Variable (~$0.001-0.01 per interaction) |
| Maintenance | 4-8 hours/month developer time |

## 5.4 Risk Assessment

### Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| API Rate Limiting | Medium | Medium | Batch operations, caching |
| Pattern Data Insufficient | Medium | Low | Fallback to default scheduling |
| MongoDB Connection Issues | Low | High | Connection pooling, retry logic |
| Agent Response Errors | Low | Medium | Error handling, fallback responses |

### Operational Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| User Abandonment | Medium | High | Engaging reminders, streak gamification |
| Missed Reminder Delivery | Low | Medium | Retry mechanisms |
| Schedule Conflicts | Low | Low | Conflict detection in creation |
| Data Loss | Low | High | Regular MongoDB backups |

## 5.5 Performance Considerations

### Response Time Targets

| Operation | Target | Measured |
|-----------|--------|----------|
| Schedule Generation | <5 seconds | 2-4 seconds |
| Session Modification | <2 seconds | 0.5-1 second |
| Compliance Calculation | <1 second | 100-300ms |
| Page Load | <2 seconds | 500ms-1s |

### Throughput Capacity

| Metric | Capacity |
|--------|----------|
| Concurrent Users | 100+ (async architecture) |
| Daily Schedule Generations | Limited by API quota |
| Sessions per User | Unlimited |
| Database Connections | Configurable pool size |

### Optimization Strategies

1. **Async Operations**: All I/O uses async/await
2. **Connection Pooling**: MongoDB connection reuse
3. **Caching**: Pattern data cached per user
4. **Batch Queries**: Aggregate operations for metrics
5. **Index Optimization**: Compound indexes on common queries


---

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


---

# 7. Testing and Implementation

## 7.1 Testing Strategy

The testing approach covers unit tests, integration tests, and end-to-end validation:

### Test Categories

| Category | Scope | Tools |
|----------|-------|-------|
| Unit Tests | Individual tools, services | pytest, pytest-asyncio |
| Integration Tests | API endpoints, database | pytest, httpx |
| End-to-End Tests | Full user workflows | Manual/Browser |
| Agent Tests | Tool invocation, response quality | Manual evaluation |

## 7.2 Unit Testing

### Tool Function Testing

| Test Case | Input | Expected Output |
|-----------|-------|-----------------|
| get_user_subjects | Valid user_id | Subject list with priorities |
| create_study_session | Subject, time | Session document |
| move_session | session_id, new_time | Updated session |
| calculate_compliance | User sessions | Percentage 0-100 |

### Pattern Service Testing

| Test Case | Verification |
|-----------|--------------|
| Hourly productivity | Rates calculated per hour |
| Day-of-week patterns | Weekday vs weekend differences |
| Optimal time ranking | High productivity hours first |
| Insufficient data handling | Graceful fallback |

### Validation Testing

| Function | Valid Input | Invalid Input |
|----------|-------------|---------------|
| Priority enum | "high" | "urgent" |
| Date parsing | "2026-01-15" | "next week" without context |
| Duration | 60 | -30, 500 |

## 7.3 Integration Testing

### API Endpoint Tests

```python
async def test_generate_schedule():
    response = await client.post(
        "/api/schedules/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={"preferences": {}}
    )
    assert response.status_code == 200
    assert "schedule_id" in response.json()
```

### Database Integration

| Test | Description |
|------|-------------|
| Subject CRUD | Create, read, update, delete subject |
| Session creation | Link session to schedule |
| Status updates | Complete/miss session transitions |
| Cascade behavior | Delete schedule affects sessions |

### Authentication Tests

| Test Case | Expected Behavior |
|-----------|-------------------|
| Valid login | Returns JWT token |
| Invalid password | 401 Unauthorized |
| Expired token | 401 Unauthorized |
| Missing token | 401 on protected routes |

## 7.4 End-to-End Test Scenarios

### Scenario 1: Schedule Generation

| Step | Action | Verification |
|------|--------|--------------|
| 1 | Login with test credentials | Token received |
| 2 | Navigate to dashboard | Subjects displayed |
| 3 | Click "Generate Schedule" | Loading indicator |
| 4 | Wait for completion | Schedule displayed |
| 5 | Verify sessions | Sessions match subjects |

### Scenario 2: Natural Language Modification

| Step | Action | Verification |
|------|--------|--------------|
| 1 | Open chat interface | Input visible |
| 2 | Type "Move calculus to 3pm tomorrow" | Message sent |
| 3 | Wait for response | Confirmation shown |
| 4 | Check schedule | Session moved |

### Scenario 3: Missed Session Flow

| Step | Action | Verification |
|------|--------|--------------|
| 1 | Let session time pass | Status becomes "missed" |
| 2 | Open reminders panel | Reschedule option shown |
| 3 | Click reschedule | New time assigned |
| 4 | Check schedule | Session at new time |

## 7.5 Test Data

### Sample User

```python
{
    "email": "student@example.com",
    "password": "password123",
    "name": "Test Student"
}
```

### Sample Subjects

```python
[
    {"name": "Calculus", "priority": "high", "exam_date": "2026-02-01"},
    {"name": "Physics", "priority": "high", "exam_date": "2026-01-25"},
    {"name": "History", "priority": "medium", "exam_date": "2026-02-10"}
]
```

### Sample Chat Commands

| Command | Expected Agent | Expected Tool |
|---------|----------------|---------------|
| "Generate my schedule for this week" | Scheduler | create_schedule |
| "What sessions do I have tomorrow?" | Scheduler | get_sessions_for_date |
| "Move physics to Friday at 2pm" | Scheduler | move_session |
| "Generate reminders for my sessions" | Reminder | create_reminder |

## 7.6 Implementation Checklist

### Pre-Deployment

| Task | Status |
|------|--------|
| MongoDB connection configured | Required |
| Google API key validated | Required |
| JWT secret set | Required |
| Test user seeded | Optional |
| Sample data loaded | Optional |

### Deployment Steps

1. **Clone Repository**
   ```bash
   cd smart-study-planner
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment**
   ```bash
   cp env.template .env
   # Edit .env with actual values
   ```

5. **Seed Sample Data**
   ```bash
   python seed_data.py
   ```

6. **Run Application**
   ```bash
   python runner.py
   ```

## 7.7 Production Configuration

### Environment Settings

| Variable | Development | Production |
|----------|-------------|------------|
| DEBUG | True | False |
| HOST | 127.0.0.1 | 0.0.0.0 |
| JWT_EXPIRATION_HOURS | 24 | 168 |
| MONGODB_URI | localhost | MongoDB Atlas |

### Uvicorn Configuration

```python
uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8000,
    workers=4,
    access_log=True,
    log_level="info"
)
```

## 7.8 Monitoring and Logging

### Health Check

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "app": "Smart Study Planner"}
```

### Logging Configuration

| Logger | Level | Output |
|--------|-------|--------|
| agents | DEBUG | Tool invocations |
| app.routes | INFO | Request handling |
| app.services | DEBUG | Business logic |
| uvicorn | INFO | HTTP access logs |

### Key Metrics

| Metric | Purpose |
|--------|---------|
| Schedule generations/day | Usage tracking |
| Session completion rate | Feature effectiveness |
| Chat messages/user | Engagement measurement |
| Agent response time | Performance monitoring |


---

# 8. Conclusion

The Smart Study Planner successfully demonstrates the application of multi-agent AI systems to academic time management, addressing the persistent challenge students face in creating and maintaining effective study schedules. By combining the Scheduler Agent's intelligent timetable generation with the Reminder Agent's context-aware notification system, the platform delivers an integrated solution that adapts to individual learning patterns and academic priorities rather than forcing students into rigid scheduling frameworks. The 17-tool Scheduler Agent architecture enables comprehensive schedule operations from generation through modification, supporting natural language commands that eliminate the friction of complex interface navigation—students can simply say "move my calculus session to tomorrow at 3pm" instead of clicking through menus and date pickers. The adaptive learning subsystem creates a feedback loop where schedule quality improves over time: completion rate analysis by hour and day identifies productivity patterns that inform future scheduling decisions, automatically placing high-priority subjects during demonstrated peak performance windows. The Reminder Agent's context sensitivity goes beyond simple time-based notifications to consider exam proximity, compliance trends, and streak maintenance, providing motivation calibrated to the student's current academic situation rather than generic reminders that quickly become noise. The automatic rescheduling of missed sessions prevents the cascading schedule collapse that often occurs when students fall behind, allowing the system to maintain study momentum even through disruptions. The MongoDB document model provides the flexibility needed for evolving user preferences and session metadata without rigid schema constraints, while the FastAPI async architecture ensures responsive performance even during AI model invocations. The minute-level scheduling precision—supporting sessions at 9:42 AM rather than just on the hour—reflects attention to real-world academic scheduling needs where class times and commitments create irregular availability windows. Future enhancements could significantly extend the platform's utility: calendar synchronization with Google Calendar and Outlook would unify academic and personal scheduling, mobile push notifications would ensure reminders reach students wherever they are, collaborative features could enable study group coordination, and predictive analytics could anticipate optimal preparation strategies for upcoming exams based on historical performance data. The integration of focus timers with the Pomodoro technique could bridge the gap between scheduling and execution. Machine learning models trained on broader student populations could provide initial scheduling recommendations before sufficient individual data accumulates, reducing the cold-start problem for new users. The multi-agent ADK architecture positions the system well for expansion, as additional specialized agents could be introduced for specific domains such as essay planning, exam preparation strategies, or course selection advice without disrupting existing functionality. This project validates the practical application of agentic AI to educational technology, demonstrating that multi-agent coordination with specialized tool sets can deliver genuinely intelligent academic support that respects individual differences in learning patterns and priorities.


---

# 9. Data Flow Diagram

## 9.1 Context Level DFD

```mermaid
flowchart LR
    A[Student] --> B[Commands]
    B --> C[StudyPlanner]
    C --> D[Schedules]

    C --> E[GeminiAPI]
    E --> C
    C --> F[(MongoDB)]
    F --> C
```

The context level diagram shows the system's external boundaries and primary data flows. Students provide natural language commands or direct actions through the browser interface. The Study Planner core processes these inputs, coordinating with the Gemini API for AI-powered scheduling and reminder generation. MongoDB stores all persistent data including subjects, schedules, sessions, and reminders. Formatted schedules and notifications flow back to the student through the dashboard interface.

---

## 9.2 User Authentication Flow

```mermaid
flowchart LR
    A[LoginForm] --> B[AuthRouter]
    B --> C[ValidateCreds]
    C --> D[QueryUser]

    D --> E[(Users)]
    E --> F[VerifyHash]
    F --> G[GenToken]
    G --> H[Response]
```

The authentication flow traces credential processing from form submission to token generation. Login credentials pass through the auth router to validation middleware which checks email format and password presence. The system queries the users collection to retrieve stored password hashes. Bcrypt verification compares submitted passwords against stored hashes. Upon successful validation, the JWT generator creates a signed token containing the user ID and expiration timestamp, returning it for subsequent authenticated requests.

---

## 9.3 Schedule Generation Flow

```mermaid
flowchart LR
    A[GenerateReq] --> B[Scheduler]
    B --> C[GetSubjects]
    C --> D[GetExams]

    D --> E[GetPatterns]
    E --> F[CreateSlots]
    F --> G[SaveSchedule]
    G --> H[Response]
```

The schedule generation flow shows the Scheduler Agent's workflow for creating optimized timetables. The generation request activates the agent, which retrieves user subjects with priorities and exam dates. Exam proximity analysis identifies urgent deadlines. Pattern analysis fetches productivity data to identify optimal scheduling windows. Time slot creation allocates sessions based on priority scoring and productivity patterns. The completed schedule saves to MongoDB and returns to the frontend for display.

---

## 9.4 Natural Language Command Flow

```mermaid
flowchart LR
    A[ChatMsg] --> B[ChatRouter]
    B --> C[DetectIntent]
    C --> D[SelectAgent]

    D --> E[InvokeTool]
    E --> F[ExecuteOp]
    F --> G[FormatResp]
    G --> H[ChatReply]
```

The natural language flow processes conversational commands from users. Chat messages arrive at the router which performs intent detection to categorize the request. Agent selection routes to the Scheduler Agent for scheduling operations or the Reminder Agent for notification-related requests. The selected agent invokes appropriate tools based on the parsed command. Tool execution modifies database records. Response formatting converts operation results into conversational confirmations that return to the chat interface.

---

## 9.5 Session Modification Flow

```mermaid
flowchart LR
    A[ModifyCmd] --> B[ParseIntent]
    B --> C[FindSession]
    C --> D[ValidateTime]

    D --> E[UpdateDoc]
    E --> F[(Sessions)]
    F --> G[Confirm]
    G --> H[Response]
```

The session modification flow handles move, cancel, extend, and swap operations. Modification commands parse to identify the target session and desired change. Session finding uses subject name and date references to locate the specific record. Time validation ensures new times don't conflict with existing sessions. Document update applies the modification to MongoDB. Confirmation generates a natural language response describing the completed action, returning to the user.

---

## 9.6 Reminder Generation Flow

```mermaid
flowchart LR
    A[GenReminders] --> B[ReminderAgent]
    B --> C[GetSessions]
    C --> D[GetExams]

    D --> E[CheckCompliance]
    E --> F[CreateReminders]
    F --> G[(Reminders)]
    G --> H[Confirmation]
```

The reminder generation flow shows how the Reminder Agent creates context-aware notifications. The generation trigger activates the agent, which retrieves upcoming sessions needing reminders. Exam date analysis identifies approaching deadlines requiring alerts. Compliance checking determines if motivational messages are needed based on completion rates. Reminder creation generates appropriate notifications with types, messages, and scheduled delivery times. Records persist to the reminders collection with confirmation returned to the user.

---

## 9.7 Missed Session Detection Flow

```mermaid
flowchart LR
    A[CheckMissed] --> B[QuerySessions]
    B --> C[FilterPast]
    C --> D[MarkMissed]

    D --> E[FindSlot]
    E --> F[Reschedule]
    F --> G[CreateReminder]
    G --> H[Notify]
```

The missed session flow detects and handles sessions that passed without completion. Scheduled checks query sessions collection for records past their end time. Filtering identifies sessions still in scheduled status. Status update marks these as missed. Slot finding identifies available time windows for rescheduling. Reschedule operation creates new session instances at the found times. Reminder creation generates reschedule notifications. The user receives notification of the rescheduled session.

---

## 9.8 Compliance Calculation Flow

```mermaid
flowchart LR
    A[MetricsReq] --> B[GetSessions]
    B --> C[GroupByStatus]
    C --> D[CalcRate]

    D --> E[CalcStreak]
    E --> F[GroupBySubject]
    F --> G[FormatMetrics]
    G --> H[Response]
```

The compliance calculation flow generates study performance statistics. Metrics requests trigger session retrieval for the relevant time period. Status grouping separates completed, missed, and scheduled sessions. Rate calculation divides completed by total to produce compliance percentage. Streak calculation counts consecutive days with at least one completion. Subject grouping aggregates hours studied per topic. Formatted metrics combine into a comprehensive dashboard response.

---

## 9.9 Adaptive Learning Flow

```mermaid
flowchart LR
    A[SessionComplete] --> B[ExtractData]
    B --> C[UpdatePatterns]
    C --> D[CalcRates]

    D --> E[RankHours]
    E --> F[StoreCache]
    F --> G[ApplyNext]
    G --> H[ImprovedSchedule]
```

The adaptive learning flow shows how session outcomes improve future scheduling. Completed session events extract hour, day, subject, and outcome data. Pattern updates incorporate new data points into user-specific statistics. Rate calculation refreshes productivity percentages by hour and day. Hour ranking identifies high, medium, and low productivity windows. Cache storage persists updated patterns. Future schedule generation applies these patterns, prioritizing high-productivity times for important subjects.

---

## 9.10 Subject Management Flow

```mermaid
flowchart LR
    A[SubjectReq] --> B[ValidateData]
    B --> C[CheckDuplicate]
    C --> D[CreateDoc]

    D --> E[(Subjects)]
    E --> F[UpdateGoals]
    F --> G[Confirm]
    G --> H[Response]
```

The subject management flow handles subject creation and updates. Subject requests receive data validation for required fields like name and priority enum values. Duplicate checking prevents multiple subjects with identical names for the same user. Document creation inserts the new subject with weekly hour goals and exam dates. Goal updates recalculate remaining hours needed based on existing study time. Confirmation returns the created subject to the user.

---

## 9.11 Quick Session Add Flow

```mermaid
flowchart LR
    A[QuickAddCmd] --> B[ParseParams]
    B --> C[FindSubject]
    C --> D[CalcTime]

    D --> E[CreateSession]
    E --> F[(Sessions)]
    F --> G[LinkSchedule]
    G --> H[Confirm]
```

The quick session add flow enables fast session creation through natural language. Quick add commands parse to extract subject name, date, start time, and duration. Subject finding locates the matching subject record by name. Time calculation converts hour and minute parameters to datetime objects. Session creation generates the new session document with calculated end time. MongoDB insertion persists the record. Schedule linking associates the session with the current week's schedule.

---

## 9.12 Chat Routing Flow

```mermaid
flowchart LR
    A[ChatMessage] --> B[ExtractKeywords]
    B --> C[ClassifyIntent]
    C --> D[RouteAgent]

    D --> E[Scheduler]
    D --> F[Reminder]
    E --> G[Response]
    F --> G
```

The chat routing flow shows how messages reach appropriate agents. Incoming messages undergo keyword extraction to identify scheduling or reminder terms. Intent classification categorizes the request type. Agent routing directs schedule-related queries to the Scheduler Agent and notification-related queries to the Reminder Agent. Both agents produce natural language responses that merge into the final chat reply sent to the user.

---

## 9.13 Dashboard Data Flow

```mermaid
flowchart LR
    A[PageLoad] --> B[AuthCheck]
    B --> C[FetchSessions]
    C --> D[FetchReminders]

    D --> E[FetchMetrics]
    E --> F[RenderCards]
    F --> G[RenderSchedule]
    G --> H[Display]
```

The dashboard data flow shows frontend initialization on page load. Authentication checking validates the stored JWT token. Session fetching retrieves upcoming study blocks for display. Reminder fetching loads pending notifications. Metrics fetching retrieves compliance statistics and streak data. Card rendering populates metric display components. Schedule rendering draws the weekly calendar view with color-coded sessions. The complete dashboard displays to the user.


---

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


---

# 11. Source Code

## 11.1 Scheduler Agent Definition

The Scheduler Agent configures an ADK agent with 17 tools for schedule management:

```python
"""Scheduler Agent - Generates optimized study timetables."""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from google.genai.types import GenerateContentConfig

from app.config import get_settings
from agents.tools import (
    get_user_subjects,
    get_upcoming_exams,
    get_existing_sessions,
    get_sessions_for_date,
    create_study_session,
    create_schedule,
    create_subject,
    get_user_compliance_stats,
    move_session,
    cancel_session,
    extend_session,
    swap_sessions,
    add_quick_session,
    find_session_by_subject_and_date,
    get_user_patterns,
    get_optimal_study_times,
    suggest_schedule_optimization
)

settings = get_settings()

SCHEDULER_INSTRUCTION = """
You are the Scheduler Agent for a study planning system. Your role is to generate 
optimized study schedules, modify existing sessions, and help students manage their study time.

## Your Responsibilities
1. Analyze Student Context: Review subjects, priorities, and upcoming exams
2. Create Subjects: Add new subjects when users want to study something new
3. Generate Balanced Schedules: Create timetables that distribute study time appropriately
4. Modify Schedules: Move, cancel, extend, or swap sessions based on user requests
5. Answer Questions: Tell users about their scheduled sessions
...
"""

scheduler_agent = Agent(
    model=settings.agent_model,
    name="scheduler_agent",
    description="Generates and modifies study schedules using natural language commands",
    instruction=SCHEDULER_INSTRUCTION,
    tools=[
        FunctionTool(get_user_subjects),
        FunctionTool(get_upcoming_exams),
        FunctionTool(get_existing_sessions),
        FunctionTool(get_sessions_for_date),
        FunctionTool(get_user_compliance_stats),
        FunctionTool(find_session_by_subject_and_date),
        FunctionTool(create_subject),
        FunctionTool(create_study_session),
        FunctionTool(create_schedule),
        FunctionTool(add_quick_session),
        FunctionTool(move_session),
        FunctionTool(cancel_session),
        FunctionTool(extend_session),
        FunctionTool(swap_sessions),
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

The agent definition registers 17 tools organized into query, creation, modification, and adaptive learning categories. The instruction prompt provides comprehensive guidance on schedule generation workflows, natural language command handling, and session modification operations. Temperature 0.4 ensures consistent, focused responses for scheduling decisions.

---

## 11.2 Reminder Agent Definition

The Reminder Agent manages notifications and missed session recovery:

```python
"""Reminder Agent - Context-aware notifications and rescheduling."""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from google.genai.types import GenerateContentConfig

from app.config import get_settings
from agents.tools import (
    get_upcoming_sessions_for_reminders,
    get_upcoming_exams,
    get_user_compliance_stats,
    get_missed_sessions,
    create_reminder,
    reschedule_session,
    get_existing_sessions,
    get_sessions_for_date
)

settings = get_settings()

REMINDER_INSTRUCTION = """
You are the Reminder Agent for a study planning system. Your role is to keep 
students on track with context-aware reminders and automatic rescheduling.

## Reminder Types
- upcoming: Sent 1-2 hours before a session starts
- start: Sent at session start time
- deadline: Sent when exams are approaching
- motivation: Sent when compliance is low
- reschedule: Sent when a missed session has been rescheduled
...
"""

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

The Reminder Agent uses 8 specialized tools for notification management. Higher temperature (0.6) enables more varied, conversational message generation. The instruction prompt specifies reminder types, timing guidelines, and message construction patterns.

---

## 11.3 Session Modification Tools

Tools for natural language schedule modifications:

```python
def move_session(user_id: str, session_id: str, new_start_hour: int, 
                 new_start_minute: int = 0, new_date: str = None) -> str:
    """
    Move a study session to a new time.
    
    Args:
        user_id: The user's ID
        session_id: The session to move
        new_start_hour: New start hour (0-23)
        new_start_minute: New start minute (0-59)
        new_date: Optional new date (YYYY-MM-DD format)
    
    Returns:
        Confirmation message
    """
    session = db.sessions.find_one({
        "_id": ObjectId(session_id),
        "user_id": user_id
    })
    
    if not session:
        return "Session not found"
    
    # Calculate new times
    duration = session["end_time"] - session["start_time"]
    
    if new_date:
        new_start = datetime.strptime(new_date, "%Y-%m-%d")
    else:
        new_start = session["start_time"].replace(
            hour=new_start_hour, 
            minute=new_start_minute
        )
    
    new_end = new_start + duration
    
    db.sessions.update_one(
        {"_id": ObjectId(session_id)},
        {"$set": {
            "start_time": new_start,
            "end_time": new_end
        }}
    )
    
    return f"Moved {session['subject_name']} to {new_start.strftime('%I:%M %p on %A')}"
```

The move_session tool demonstrates the modification pattern: validate ownership, preserve duration, calculate new times, update the document, and return confirmation. The minute-level precision enables scheduling at non-hour times like 9:42 AM.

---

## 11.4 Quick Session Add Tool

One-step session creation with natural language:

```python
def add_quick_session(user_id: str, subject_name: str, date_str: str,
                      start_hour: int, duration_hours: float,
                      start_minute: int = 0) -> str:
    """
    Quickly add a study session.
    
    Args:
        user_id: The user's ID
        subject_name: Name of the subject
        date_str: Date in YYYY-MM-DD format or "today"/"tomorrow"
        start_hour: Start hour (0-23)
        duration_hours: Duration in hours
        start_minute: Start minute (0-59), defaults to 0
    
    Returns:
        Confirmation message
    """
    # Find subject
    subject = db.subjects.find_one({
        "user_id": user_id,
        "name": {"$regex": subject_name, "$options": "i"}
    })
    
    if not subject:
        return f"Subject '{subject_name}' not found. Create it first."
    
    # Parse date
    if date_str == "today":
        target_date = datetime.utcnow().date()
    elif date_str == "tomorrow":
        target_date = (datetime.utcnow() + timedelta(days=1)).date()
    else:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    
    # Calculate times
    start_time = datetime.combine(
        target_date,
        time(hour=start_hour, minute=start_minute)
    )
    end_time = start_time + timedelta(hours=duration_hours)
    
    # Find or create schedule
    schedule = get_or_create_week_schedule(user_id, start_time)
    
    # Create session
    session_id = db.sessions.insert_one({
        "user_id": user_id,
        "schedule_id": str(schedule["_id"]),
        "subject_id": str(subject["_id"]),
        "subject_name": subject["name"],
        "title": f"{subject['name']} Study Session",
        "start_time": start_time,
        "end_time": end_time,
        "status": "scheduled",
        "missed_count": 0,
        "created_at": datetime.utcnow()
    }).inserted_id
    
    return f"Added {subject['name']} session on {start_time.strftime('%A at %I:%M %p')}"
```

The quick add tool combines subject lookup, date parsing, time calculation, schedule linking, and session creation into a single operation. This enables commands like "Add a quick chemistry session for 2 hours tomorrow at 9:30".

---

## 11.5 Pattern Analysis Service

Adaptive learning through behavioral analysis:

```python
class PatternService:
    """Analyzes study patterns for adaptive scheduling."""
    
    def __init__(self, db):
        self.db = db
    
    async def get_hourly_productivity(self, user_id: str) -> dict:
        """Calculate completion rates by hour of day."""
        pipeline = [
            {"$match": {
                "user_id": user_id,
                "status": {"$in": ["completed", "missed"]}
            }},
            {"$project": {
                "hour": {"$hour": "$start_time"},
                "completed": {"$eq": ["$status", "completed"]}
            }},
            {"$group": {
                "_id": "$hour",
                "total": {"$sum": 1},
                "completed": {"$sum": {"$cond": ["$completed", 1, 0]}}
            }}
        ]
        
        results = await self.db.sessions.aggregate(pipeline).to_list(100)
        
        productivity = {}
        for r in results:
            rate = r["completed"] / r["total"] if r["total"] > 0 else 0
            productivity[r["_id"]] = {
                "rate": round(rate, 2),
                "total_sessions": r["total"]
            }
        
        return productivity
    
    async def get_optimal_times(self, user_id: str, min_sessions: int = 3) -> dict:
        """Identify best times for scheduling based on completion patterns."""
        productivity = await self.get_hourly_productivity(user_id)
        
        # Filter hours with sufficient data
        reliable = {
            h: data for h, data in productivity.items()
            if data["total_sessions"] >= min_sessions
        }
        
        # Categorize by productivity level
        high = [h for h, d in reliable.items() if d["rate"] >= 0.8]
        medium = [h for h, d in reliable.items() if 0.5 <= d["rate"] < 0.8]
        low = [h for h, d in reliable.items() if d["rate"] < 0.5]
        
        return {
            "high_productivity_hours": sorted(high),
            "medium_productivity_hours": sorted(medium),
            "low_productivity_hours": sorted(low),
            "recommendation": f"Schedule important subjects during hours: {high}"
        }
```

The pattern service uses MongoDB aggregation pipelines to analyze session outcomes by hour. Completion rates identify productive vs. problematic time windows. The optimizer categorizes hours into productivity tiers that guide future scheduling decisions.

---

## 11.6 Compliance Calculation

Study performance metrics:

```python
async def get_compliance_stats(user_id: str, days: int = 7) -> dict:
    """Calculate study compliance statistics."""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    sessions = await db.sessions.find({
        "user_id": user_id,
        "start_time": {"$gte": start_date}
    }).to_list(500)
    
    total = len(sessions)
    completed = sum(1 for s in sessions if s["status"] == "completed")
    missed = sum(1 for s in sessions if s["status"] == "missed")
    
    # Calculate streak
    streak = await calculate_streak(user_id)
    
    # Hours by subject
    hours_by_subject = {}
    for s in sessions:
        if s["status"] == "completed":
            name = s["subject_name"]
            duration = (s["end_time"] - s["start_time"]).total_seconds() / 3600
            hours_by_subject[name] = hours_by_subject.get(name, 0) + duration
    
    return {
        "total_sessions": total,
        "completed": completed,
        "missed": missed,
        "compliance_rate": round(completed / total * 100, 1) if total > 0 else 0,
        "streak_days": streak,
        "hours_by_subject": hours_by_subject,
        "total_hours": sum(hours_by_subject.values())
    }
```

The compliance calculation aggregates session data into actionable metrics. The compliance rate provides a simple performance indicator. Hours by subject shows study distribution. Streak calculation encourages consistent daily study habits.

---

## 11.7 JWT Authentication

Token-based authentication for user sessions:

```python
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=settings.jwt_expiration_hours)
    payload = {"sub": user_id, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401)
    except JWTError:
        raise HTTPException(status_code=401)
    
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=401)
    
    return user
```

The authentication module provides bcrypt password hashing and JWT token management. The dependency injection pattern enables clean integration with FastAPI route handlers.


---

# 12. Screenshots

## 12.1 Main Dashboard

> **[Screenshot: Main Dashboard]**

The main dashboard presents a comprehensive overview of the student's study schedule and metrics. The left section displays upcoming sessions in chronological order with subject names, times, and color-coded labels. The right section shows metric cards for compliance rate, current streak, and total hours studied this week.

---

## 12.2 Weekly Schedule View

> **[Screenshot: Weekly Schedule]**

The weekly schedule displays a calendar-style view with sessions positioned in their time slots across Monday through Sunday. Each session block shows the subject name and duration, colored according to the subject's assigned color. Empty time slots indicate available periods for additional study sessions.

---

## 12.3 Session Detail Card

> **[Screenshot: Session Detail]**

Clicking a session reveals its detail card with full information including subject name, exact start and end times, duration, and current status. Action buttons allow marking the session as complete, marking it as missed, or rescheduling to a different time. The subject's exam date appears if one is set.

---

## 12.4 Chat Interface

> **[Screenshot: Chat Interface]**

The chat interface provides natural language interaction with the study planning agents. The message history shows user queries and assistant responses in a conversational thread. The input field at the bottom accepts commands like "Move my calculus to tomorrow at 3pm" or "What sessions do I have this week?"

---

## 12.5 Schedule Generation

> **[Screenshot: Schedule Generation]**

The schedule generation view shows the AI-powered timetable creation process. A prompt asks about preferences before generation begins. After completion, the generated schedule appears with sessions distributed across the week, along with the agent's reasoning explaining priority decisions and time slot selections.

---

## 12.6 Subject Management

> **[Screenshot: Subject Management]**

The subject management panel lists all configured subjects with their priorities, exam dates, weekly hour goals, and total hours studied. Each subject displays its assigned color and provides edit and delete actions. An "Add Subject" button opens a form for creating new subjects with priority selection and optional exam date.

---

## 12.7 Reminders Panel

> **[Screenshot: Reminders Panel]**

The reminders panel displays pending notifications awaiting acknowledgment. Each reminder card shows the notification type (upcoming, deadline, motivation), title, full message text, and scheduled delivery time. Dismiss buttons allow clearing individual reminders. Unread reminders display with visual emphasis.

---

## 12.8 Compliance Metrics

> **[Screenshot: Compliance Metrics]**

The compliance metrics view presents detailed study performance analytics. A pie chart shows the distribution of completed vs. missed sessions. Bar charts display hours studied per subject compared to weekly goals. The streak counter shows consecutive days with at least one completed session. Trend indicators show improvement or decline.

---

## 12.9 Subject Create Form

> **[Screenshot: Subject Create Form]**

The subject creation form collects information for a new study subject. Fields include subject name, priority level (dropdown with critical, high, medium, low options), exam date (date picker), weekly hours goal (number input), and display color (color picker). Validation ensures required fields are completed before saving.

---

## 12.10 Session Quick Add

> **[Screenshot: Session Quick Add]**

The quick add modal enables fast session creation from the dashboard. A simplified form accepts subject selection (dropdown), date (today, tomorrow, or specific date), start time (hour and minute selectors), and duration (slider from 0.5 to 3 hours). The form pre-populates with suggested values based on available slots.

---

## 12.11 Login Page

> **[Screenshot: Login Page]**

The login page displays a centered authentication form with email and password fields. A "Sign In" button triggers credential validation. Links below the form offer password recovery and new user registration options. The page features clean design with the Study Planner branding.

---

## 12.12 Mobile Responsive View

> **[Screenshot: Mobile View]**

The mobile responsive layout adapts the dashboard for smaller screens. The weekly schedule collapses into a daily list view. Metric cards stack vertically for easy scrolling. The chat interface expands to full width with a floating chat button in the corner. Navigation uses a hamburger menu pattern.

---

## 12.13 Missed Session Alert

> **[Screenshot: Missed Session Alert]**

When a session is marked as missed or detected as past due, an alert card appears offering rescheduling options. The alert shows the missed subject and original time, with suggested alternative time slots based on availability. One-click rescheduling buttons enable quick recovery without navigating to the full schedule editor.


---

# 13. Bibliography

## 13.1 Framework and Library Documentation

1. FastAPI. (2024). *FastAPI Documentation*. Retrieved from https://fastapi.tiangolo.com/

2. Pydantic. (2024). *Pydantic V2 Documentation*. Retrieved from https://docs.pydantic.dev/

3. MongoDB. (2024). *MongoDB Manual*. Retrieved from https://www.mongodb.com/docs/manual/

4. Motor. (2024). *Motor: Async Python Driver for MongoDB*. Retrieved from https://motor.readthedocs.io/

5. Google. (2024). *Agent Development Kit Documentation*. Retrieved from https://google.github.io/adk/

6. Google. (2024). *Gemini API Documentation*. Retrieved from https://ai.google.dev/docs

## 13.2 Authentication and Security

7. Python-Jose. (2024). *python-jose Documentation*. Retrieved from https://python-jose.readthedocs.io/

8. Passlib. (2024). *Passlib Documentation*. Retrieved from https://passlib.readthedocs.io/

9. OWASP. (2024). *Authentication Cheat Sheet*. Retrieved from https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html

## 13.3 Time Management and Scheduling Research

10. Macan, T. H. (1994). Time Management: Test of a Process Model. *Journal of Applied Psychology*, 79(3), 381-391.

11. Britton, B. K., & Tesser, A. (1991). Effects of Time-Management Practices on College Grades. *Journal of Educational Psychology*, 83(3), 405-410.

12. Claessens, B. J., Van Eeede, W., Rutte, C. G., & Roe, R. A. (2007). A Review of the Time Management Literature. *Personnel Review*, 36(2), 255-276.

## 13.4 Learning Science and Spaced Practice

13. Cepeda, N. J., Pashler, H., Vul, E., Wixted, J. T., & Rohrer, D. (2006). Distributed Practice in Verbal Recall Tasks: A Review and Quantitative Synthesis. *Psychological Bulletin*, 132(3), 354-380.

14. Dunlosky, J., Rawson, K. A., Marsh, E. J., Nathan, M. J., & Willingham, D. T. (2013). Improving Students' Learning With Effective Learning Techniques. *Psychological Science in the Public Interest*, 14(1), 4-58.

15. Kornell, N. (2009). Optimising Learning Using Flashcards: Spacing Is More Effective Than Cramming. *Applied Cognitive Psychology*, 23(9), 1297-1317.

## 13.5 AI and Agent-Based Systems

16. Wooldridge, M., & Jennings, N. R. (1995). Intelligent Agents: Theory and Practice. *The Knowledge Engineering Review*, 10(2), 115-152.

17. Russell, S., & Norvig, P. (2020). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.

18. Brown, T., Mann, B., Ryder, N., et al. (2020). Language Models are Few-Shot Learners. *Advances in Neural Information Processing Systems*, 33, 1877-1901.

## 13.6 Notification Systems and Reminders

19. Czerwinski, M., Horvitz, E., & Wilhite, S. (2004). A Diary Study of Task Switching and Interruptions. *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems*, 175-182.

20. Pielot, M., Church, K., & de Oliveira, R. (2014). An In-Situ Study of Mobile Phone Notifications. *Proceedings of the 16th International Conference on Human-Computer Interaction with Mobile Devices & Services*, 233-242.

## 13.7 Educational Technology

21. Hwang, G. J., & Chang, H. F. (2011). A Formative Assessment-Based Mobile Learning Approach to Improving the Learning Attitudes and Achievements of Students. *Computers & Education*, 56(4), 1023-1031.

22. Lonn, S., & Teasley, S. D. (2009). Saving Time or Innovating Practice: Investigating Perceptions and Uses of Learning Management Systems. *Computers & Education*, 53(3), 686-694.

## 13.8 Web Development Standards

23. Mozilla Developer Network. (2024). *Fetch API*. Retrieved from https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API

24. OpenAPI Initiative. (2024). *OpenAPI Specification*. Retrieved from https://spec.openapis.org/oas/latest.html

## 13.9 Software Engineering

25. Martin, R. C. (2017). *Clean Architecture: A Craftsman's Guide to Software Structure and Design*. Prentice Hall.

26. Fowler, M. (2002). *Patterns of Enterprise Application Architecture*. Addison-Wesley.

## 13.10 Productivity and Behavioral Science

27. Duhigg, C. (2012). *The Power of Habit: Why We Do What We Do in Life and Business*. Random House.

28. Clear, J. (2018). *Atomic Habits: An Easy & Proven Way to Build Good Habits & Break Bad Ones*. Avery.

29. Fogg, B. J. (2019). *Tiny Habits: The Small Changes That Change Everything*. Houghton Mifflin Harcourt.

30. Eyal, N. (2014). *Hooked: How to Build Habit-Forming Products*. Portfolio.
