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
