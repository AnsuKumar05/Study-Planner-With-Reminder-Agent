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
