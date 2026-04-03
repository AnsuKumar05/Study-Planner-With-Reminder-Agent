"""Shared tools for ADK agents."""
import asyncio
# import nest_asyncio removed
from datetime import datetime, timedelta, timezone
from typing import Optional

# Apply nest_asyncio to allow nested event loops
# nest_asyncio applied removed


def run_async(coro):
    """Run an async coroutine from sync context safely."""
    loop = asyncio.get_event_loop()
    # Explicitly create an asyncio Task so any nested timeout/DB logic
    # executes inside a valid asyncio.current_task() context!
    if getattr(coro, 'cr_code', None) is not None or asyncio.iscoroutine(coro):
        task = loop.create_task(coro)
        return loop.run_until_complete(task)
    return loop.run_until_complete(coro)


# ============== Subject Tools ==============

async def get_user_subjects(user_id: str) -> dict:
    """
    Get all subjects for a user with their priorities and exam dates.
    
    Args:
        user_id: The user ID to get subjects for
        
    Returns:
        Dict with list of subjects and summary
    """
    async def _get():
        from app.database import get_subjects_collection
        
        subjects = []
        col = get_subjects_collection()
        async for doc in col.find({"user_id": user_id}):
            subjects.append({
                "id": str(doc["_id"]),
                "name": doc["name"],
                "priority": doc["priority"],
                "exam_date": doc.get("exam_date").isoformat() if doc.get("exam_date") else None,
                "weekly_hours_goal": doc.get("weekly_hours_goal", 4),
                "total_hours_studied": doc.get("total_hours_studied", 0)
            })
        
        # Sort by priority and exam proximity
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        subjects.sort(key=lambda x: (
            priority_order.get(x["priority"], 2),
            x["exam_date"] or "9999"
        ))
        
        return {
            "subjects": subjects,
            "count": len(subjects),
            "has_exams": any(s["exam_date"] for s in subjects)
        }
    
    return await _get()


async def create_subject(
    user_id: str,
    name: str,
    priority: str = "medium",
    weekly_hours_goal: float = 4.0,
    exam_date: Optional[str] = None
) -> dict:
    """
    Create a new subject for a user.
    
    Args:
        user_id: The user ID
        name: Name of the subject (e.g., "Calculus", "Physics", "Integrals")
        priority: Priority level - one of "critical", "high", "medium", "low". Default is "medium".
        weekly_hours_goal: Target hours per week to study this subject. Default is 4.0.
        exam_date: Optional exam date in YYYY-MM-DD format (e.g., "2026-02-15")
        
    Returns:
        Confirmation with subject details, or error if subject already exists
    """
    async def _create():
        from app.database import get_subjects_collection
        
        col = get_subjects_collection()
        
        # Check for duplicate name
        existing = await col.find_one({
            "user_id": user_id,
            "name": {"$regex": f"^{name}$", "$options": "i"}
        })
        if existing:
            return {
                "success": False,
                "error": f"Subject '{name}' already exists. You can schedule sessions for it directly."
            }
        
        # Validate priority
        valid_priorities = ["critical", "high", "medium", "low"]
        if priority.lower() not in valid_priorities:
            actual_priority = "medium"
        else:
            actual_priority = priority.lower()
        
        # Generate a color based on name
        colors = [
            "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7",
            "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#85C1E9"
        ]
        color = colors[hash(name) % len(colors)]
        
        # Parse exam date if provided
        parsed_exam_date = None
        if exam_date:
            try:
                parsed_exam_date = datetime.fromisoformat(f"{exam_date}T00:00:00")
            except ValueError:
                pass  # Ignore invalid dates
        
        doc = {
            "user_id": user_id,
            "name": name,
            "priority": actual_priority,
            "exam_date": parsed_exam_date,
            "weekly_hours_goal": weekly_hours_goal,
            "color": color,
            "total_hours_studied": 0,
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        result = await col.insert_one(doc)
        
        return {
            "success": True,
            "subject_id": str(result.inserted_id),
            "name": name,
            "priority": actual_priority,
            "weekly_hours_goal": weekly_hours_goal,
            "exam_date": exam_date,
            "message": f"Subject '{name}' created successfully! You can now schedule sessions for it."
        }
    
    return await _create()


async def get_upcoming_exams(user_id: str, days_ahead: int) -> dict:
    """
    Get exams coming up within specified days.
    
    Args:
        user_id: The user ID
        days_ahead: Number of days to look ahead
        
    Returns:
        Dict with upcoming exams
    """
    async def _get():
        from app.database import get_subjects_collection
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        deadline = now + timedelta(days=days_ahead)
        
        exams = []
        col = get_subjects_collection()
        async for doc in col.find({
            "user_id": user_id,
            "exam_date": {"$gte": now, "$lte": deadline}
        }).sort([("exam_date", 1)]):
            days_until = (doc["exam_date"] - now).days
            exams.append({
                "subject_id": str(doc["_id"]),
                "subject_name": doc["name"],
                "exam_date": doc["exam_date"].isoformat(),
                "days_until": days_until,
                "priority": doc["priority"],
                "urgency": "critical" if days_until <= 3 else "high" if days_until <= 7 else "medium"
            })
        
        return {
            "exams": exams,
            "count": len(exams),
            "has_urgent": any(e["urgency"] == "critical" for e in exams)
        }
    
    return await _get()


# ============== Session Tools ==============

async def get_existing_sessions(user_id: str, start_date: str, end_date: str) -> dict:
    """
    Get existing sessions in date range to avoid conflicts.
    
    Args:
        user_id: The user ID
        start_date: Start date in ISO format (e.g., "2024-01-17T00:00:00")
        end_date: End date in ISO format (e.g., "2024-01-17T23:59:59")
        
    Returns:
        Dict with existing sessions including subject names
    """
    async def _get():
        from app.database import get_sessions_collection
        
        start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        sessions = []
        col = get_sessions_collection()
        async for doc in col.find({
            "user_id": user_id,
            "start_time": {"$gte": start, "$lte": end}
        }).sort([("start_time", 1)]):
            duration = (doc["end_time"] - doc["start_time"]).total_seconds() / 3600
            sessions.append({
                "id": str(doc["_id"]),
                "subject_id": doc["subject_id"],
                "subject_name": doc.get("subject_name", "Unknown"),
                "title": doc.get("title", ""),
                "start_time": doc["start_time"].isoformat(),
                "end_time": doc["end_time"].isoformat(),
                "duration_hours": round(duration, 2),
                "status": doc.get("status", "scheduled")
            })
        
        return {"sessions": sessions, "count": len(sessions)}
    
    return await _get()


async def get_sessions_for_date(user_id: str, date: str) -> dict:
    """
    Get all sessions scheduled for a specific date.
    
    Args:
        user_id: The user ID
        date: Date in ISO format (YYYY-MM-DD) or datetime (e.g., "2024-01-17" or "2024-01-17T00:00:00")
        
    Returns:
        Dict with sessions for that date, including subject names and times
    """
    async def _get():
        from app.database import get_sessions_collection
        
        # Parse date - handle both YYYY-MM-DD and full ISO format
        if 'T' in date:
            date_obj = datetime.fromisoformat(date.replace('Z', '+00:00'))
        else:
            date_obj = datetime.fromisoformat(f"{date}T00:00:00")
        
        # Get start and end of the day
        start_of_day = date_obj.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = date_obj.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        sessions = []
        col = get_sessions_collection()
        async for doc in col.find({
            "user_id": user_id,
            "start_time": {"$gte": start_of_day, "$lte": end_of_day}
        }).sort([("start_time", 1)]):
            duration = (doc["end_time"] - doc["start_time"]).total_seconds() / 3600
            sessions.append({
                "id": str(doc["_id"]),
                "subject_id": doc["subject_id"],
                "subject_name": doc.get("subject_name", "Unknown"),
                "title": doc.get("title", ""),
                "start_time": doc["start_time"].isoformat(),
                "end_time": doc["end_time"].isoformat(),
                "start_time_readable": doc["start_time"].strftime("%I:%M %p"),
                "end_time_readable": doc["end_time"].strftime("%I:%M %p"),
                "duration_hours": round(duration, 2),
                "status": doc.get("status", "scheduled")
            })
        
        return {
            "date": date,
            "sessions": sessions,
            "count": len(sessions),
            "total_hours": round(sum(s["duration_hours"] for s in sessions), 2)
        }
    
    return await _get()


async def create_study_session(
    user_id: str,
    schedule_id: str,
    subject_id: str,
    subject_name: str,
    start_time: str,
    end_time: str,
    title: str
) -> dict:
    """
    Create a single study session.
    
    Args:
        user_id: The user ID
        schedule_id: The schedule this session belongs to
        subject_id: Subject ID for this session
        subject_name: Name of the subject
        start_time: Start time in ISO format
        end_time: End time in ISO format
        title: Session title
        
    Returns:
        Confirmation with session ID
    """
    async def _create():
        from app.database import get_sessions_collection
        
        start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
        
        doc = {
            "user_id": user_id,
            "schedule_id": schedule_id,
            "subject_id": subject_id,
            "subject_name": subject_name,
            "start_time": start,
            "end_time": end,
            "title": title,
            "status": "scheduled",
            "missed_count": 0,
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        col = get_sessions_collection()
        result = await col.insert_one(doc)
        
        return {
            "success": True,
            "session_id": str(result.inserted_id),
            "subject": subject_name,
            "time": f"{start.strftime('%Y-%m-%d %H:%M')} - {end.strftime('%H:%M')}"
        }
    
    return await _create()


async def create_schedule(user_id: str, start_date: str, end_date: str, reasoning: str) -> dict:
    """
    Create a new schedule record.
    
    Args:
        user_id: The user ID
        start_date: Week start date in ISO format
        end_date: Week end date in ISO format
        reasoning: AI reasoning for schedule decisions
        
    Returns:
        The schedule ID
    """
    async def _create():
        from app.database import get_schedules_collection
        
        start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        doc = {
            "user_id": user_id,
            "week_start": start,
            "week_end": end,
            "session_ids": [],
            "total_hours": 0,
            "generated_by_agent": True,
            "agent_reasoning": reasoning,
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        col = get_schedules_collection()
        result = await col.insert_one(doc)
        
        return {
            "schedule_id": str(result.inserted_id),
            "week": f"{start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}"
        }
    
    return await _create()


# ============== Metrics Tools ==============

async def get_user_compliance_stats(user_id: str) -> dict:
    """
    Get compliance statistics for the user.
    
    Args:
        user_id: The user ID
        
    Returns:
        Compliance metrics
    """
    async def _get():
        from app.database import get_sessions_collection
        
        # Get last 2 weeks of sessions
        two_weeks_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=14)
        
        stats = {
            "total": 0,
            "completed": 0,
            "missed": 0,
            "rescheduled": 0
        }
        
        col = get_sessions_collection()
        async for doc in col.find({
            "user_id": user_id,
            "start_time": {"$gte": two_weeks_ago}
        }):
            stats["total"] += 1
            status = doc.get("status", "scheduled")
            if status == "completed":
                stats["completed"] += 1
            elif status == "missed":
                stats["missed"] += 1
            elif status == "rescheduled":
                stats["rescheduled"] += 1
        
        compliance_rate = stats["completed"] / stats["total"] if stats["total"] > 0 else 0
        
        return {
            "compliance_rate": round(compliance_rate, 2),
            "total_sessions": stats["total"],
            "completed": stats["completed"],
            "missed": stats["missed"],
            "rescheduled": stats["rescheduled"],
            "needs_motivation": compliance_rate < 0.6
        }
    
    return await _get()


# ============== Reminder Tools ==============

async def get_upcoming_sessions_for_reminders(user_id: str, hours_ahead: int) -> dict:
    """
    Get sessions coming up within specified hours for reminder generation.
    
    Args:
        user_id: The user ID
        hours_ahead: Number of hours to look ahead
        
    Returns:
        Dict with upcoming sessions
    """
    async def _get():
        from app.database import get_sessions_collection
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        deadline = now + timedelta(hours=hours_ahead)
        
        sessions = []
        col = get_sessions_collection()
        async for doc in col.find({
            "user_id": user_id,
            "start_time": {"$gte": now, "$lte": deadline},
            "status": "scheduled"
        }).sort([("start_time", 1)]):
            time_until = (doc["start_time"] - now).total_seconds() / 3600
            sessions.append({
                "session_id": str(doc["_id"]),
                "subject_name": doc.get("subject_name", "Study Session"),
                "title": doc.get("title", ""),
                "start_time": doc["start_time"].isoformat(),
                "hours_until": round(time_until, 1)
            })
        
        return {
            "sessions": sessions,
            "count": len(sessions)
        }
    
    return await _get()


async def create_reminder(
    user_id: str,
    session_id: str,
    reminder_type: str,
    title: str,
    message: str,
    scheduled_for: str
) -> dict:
    """
    Create a reminder for a session.
    
    Args:
        user_id: The user ID
        session_id: The session this reminder is for (can be empty for general reminders)
        reminder_type: Type of reminder (upcoming, start, deadline, motivation, reschedule)
        title: Reminder title
        message: Reminder message
        scheduled_for: When to send the reminder in ISO format
        
    Returns:
        Confirmation with reminder ID
    """
    async def _create():
        from app.database import get_reminders_collection
        
        scheduled = datetime.fromisoformat(scheduled_for.replace('Z', '+00:00'))
        
        doc = {
            "user_id": user_id,
            "session_id": session_id if session_id else None,
            "type": reminder_type,
            "title": title,
            "message": message,
            "scheduled_for": scheduled,
            "sent_at": None,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        col = get_reminders_collection()
        result = await col.insert_one(doc)
        
        return {
            "success": True,
            "reminder_id": str(result.inserted_id),
            "type": reminder_type,
            "scheduled_for": scheduled.isoformat()
        }
    
    return await _create()


async def get_missed_sessions(user_id: str) -> dict:
    """
    Get sessions that were missed and need rescheduling.
    
    Args:
        user_id: The user ID
        
    Returns:
        Dict with missed sessions
    """
    async def _get():
        from app.database import get_sessions_collection
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        missed = []
        col = get_sessions_collection()
        async for doc in col.find({
            "user_id": user_id,
            "status": "missed"
        }).sort([("start_time", -1)]).limit(10):
            missed.append({
                "session_id": str(doc["_id"]),
                "subject_id": doc["subject_id"],
                "subject_name": doc.get("subject_name", "Unknown"),
                "original_time": doc["start_time"].isoformat(),
                "missed_count": doc.get("missed_count", 1)
            })
        
        return {
            "missed_sessions": missed,
            "count": len(missed),
            "needs_rescheduling": len(missed) > 0
        }
    
    return await _get()


async def reschedule_session(
    session_id: str,
    new_start_time: str,
    new_end_time: str
) -> dict:
    """
    Reschedule a missed session to a new time.
    
    Args:
        session_id: The session to reschedule
        new_start_time: New start time in ISO format
        new_end_time: New end time in ISO format
        
    Returns:
        Confirmation of rescheduling
    """
    async def _reschedule():
        from app.database import get_sessions_collection
        from bson import ObjectId
        
        new_start = datetime.fromisoformat(new_start_time.replace('Z', '+00:00'))
        new_end = datetime.fromisoformat(new_end_time.replace('Z', '+00:00'))
        
        col = get_sessions_collection()
        result = await col.update_one(
            {"_id": ObjectId(session_id)},
            {
                "$set": {
                    "start_time": new_start,
                    "end_time": new_end,
                    "status": "rescheduled",
                    "rescheduled_at": datetime.now(timezone.utc).replace(tzinfo=None)
                }
            }
        )
        
        return {
            "success": result.modified_count > 0,
            "session_id": session_id,
            "new_time": f"{new_start.strftime('%Y-%m-%d %H:%M')} - {new_end.strftime('%H:%M')}"
        }
    
    return await _reschedule()


# ============== NLP Schedule Control Tools ==============

async def move_session(session_id: str, new_start_time: str) -> dict:
    """
    Move a session to a new time, keeping the same duration.
    
    Args:
        session_id: The session ID to move
        new_start_time: New start time in ISO format (e.g., "2024-01-17T15:00:00")
        
    Returns:
        Confirmation with old and new times
    """
    async def _move():
        from app.database import get_sessions_collection
        from bson import ObjectId
        
        col = get_sessions_collection()
        session = await col.find_one({"_id": ObjectId(session_id)})
        
        if not session:
            return {"success": False, "error": "Session not found"}
        
        # Calculate original duration
        original_duration = session["end_time"] - session["start_time"]
        original_start = session["start_time"]
        
        # Parse new start time
        new_start = datetime.fromisoformat(new_start_time.replace('Z', '+00:00'))
        new_end = new_start + original_duration
        
        result = await col.update_one(
            {"_id": ObjectId(session_id)},
            {
                "$set": {
                    "start_time": new_start,
                    "end_time": new_end,
                    "status": "scheduled",
                    "moved_at": datetime.now(timezone.utc).replace(tzinfo=None)
                }
            }
        )
        
        return {
            "success": result.modified_count > 0,
            "session_id": session_id,
            "subject_name": session.get("subject_name", "Unknown"),
            "old_time": original_start.strftime('%Y-%m-%d %I:%M %p'),
            "new_time": f"{new_start.strftime('%Y-%m-%d %I:%M %p')} - {new_end.strftime('%I:%M %p')}",
            "duration_hours": round(original_duration.total_seconds() / 3600, 2)
        }
    
    return await _move()


async def cancel_session(session_id: str, reason: str) -> dict:
    """
    Cancel a scheduled session.
    
    Args:
        session_id: The session ID to cancel
        reason: Reason for cancellation
        
    Returns:
        Confirmation of cancellation
    """
    async def _cancel():
        from app.database import get_sessions_collection
        from bson import ObjectId
        
        col = get_sessions_collection()
        session = await col.find_one({"_id": ObjectId(session_id)})
        
        if not session:
            return {"success": False, "error": "Session not found"}
        
        result = await col.update_one(
            {"_id": ObjectId(session_id)},
            {
                "$set": {
                    "status": "cancelled",
                    "cancellation_reason": reason,
                    "cancelled_at": datetime.now(timezone.utc).replace(tzinfo=None)
                }
            }
        )
        
        return {
            "success": result.modified_count > 0,
            "session_id": session_id,
            "subject_name": session.get("subject_name", "Unknown"),
            "cancelled_time": session["start_time"].strftime('%Y-%m-%d %I:%M %p'),
            "reason": reason
        }
    
    return await _cancel()


async def extend_session(session_id: str, additional_minutes: int) -> dict:
    """
    Extend a session by adding more time.
    
    Args:
        session_id: The session ID to extend
        additional_minutes: Minutes to add to the session
        
    Returns:
        Confirmation with new end time
    """
    async def _extend():
        from app.database import get_sessions_collection
        from bson import ObjectId
        
        col = get_sessions_collection()
        session = await col.find_one({"_id": ObjectId(session_id)})
        
        if not session:
            return {"success": False, "error": "Session not found"}
        
        original_end = session["end_time"]
        new_end = original_end + timedelta(minutes=additional_minutes)
        new_duration = (new_end - session["start_time"]).total_seconds() / 3600
        
        result = await col.update_one(
            {"_id": ObjectId(session_id)},
            {
                "$set": {
                    "end_time": new_end,
                    "extended_at": datetime.now(timezone.utc).replace(tzinfo=None)
                }
            }
        )
        
        return {
            "success": result.modified_count > 0,
            "session_id": session_id,
            "subject_name": session.get("subject_name", "Unknown"),
            "old_end_time": original_end.strftime('%I:%M %p'),
            "new_end_time": new_end.strftime('%I:%M %p'),
            "new_duration_hours": round(new_duration, 2),
            "added_minutes": additional_minutes
        }
    
    return await _extend()


async def swap_sessions(session_id_1: str, session_id_2: str) -> dict:
    """
    Swap the times of two sessions.
    
    Args:
        session_id_1: First session ID
        session_id_2: Second session ID
        
    Returns:
        Confirmation with swapped times
    """
    async def _swap():
        from app.database import get_sessions_collection
        from bson import ObjectId
        
        col = get_sessions_collection()
        
        session1 = await col.find_one({"_id": ObjectId(session_id_1)})
        session2 = await col.find_one({"_id": ObjectId(session_id_2)})
        
        if not session1 or not session2:
            return {"success": False, "error": "One or both sessions not found"}
        
        # Store original times
        time1_start, time1_end = session1["start_time"], session1["end_time"]
        time2_start, time2_end = session2["start_time"], session2["end_time"]
        
        # Swap times
        await col.update_one(
            {"_id": ObjectId(session_id_1)},
            {"$set": {"start_time": time2_start, "end_time": time2_end, "swapped_at": datetime.now(timezone.utc).replace(tzinfo=None)}}
        )
        await col.update_one(
            {"_id": ObjectId(session_id_2)},
            {"$set": {"start_time": time1_start, "end_time": time1_end, "swapped_at": datetime.now(timezone.utc).replace(tzinfo=None)}}
        )
        
        return {
            "success": True,
            "session_1": {
                "id": session_id_1,
                "subject": session1.get("subject_name", "Unknown"),
                "old_time": time1_start.strftime('%Y-%m-%d %I:%M %p'),
                "new_time": time2_start.strftime('%Y-%m-%d %I:%M %p')
            },
            "session_2": {
                "id": session_id_2,
                "subject": session2.get("subject_name", "Unknown"),
                "old_time": time2_start.strftime('%Y-%m-%d %I:%M %p'),
                "new_time": time1_start.strftime('%Y-%m-%d %I:%M %p')
            }
        }
    
    return await _swap()


async def add_quick_session(
    user_id: str,
    subject_name: str,
    date: str,
    start_hour: int,
    duration_hours: float,
    start_minute: int = 0
) -> dict:
    """
    Add a quick study session without full schedule generation.
    
    Args:
        user_id: The user ID
        subject_name: Name of the subject to study
        date: Date for the session in YYYY-MM-DD format
        start_hour: Hour to start (24-hour format, e.g., 14 for 2pm)
        duration_hours: Duration in hours (e.g., 1.5 for 1 hour 30 minutes)
        start_minute: Minute to start (0-59, default 0). Use this to schedule at non-hour times like 9:30 AM (minute=30)
        
    Returns:
        Confirmation with session details
    """
    async def _add():
        from app.database import get_sessions_collection, get_subjects_collection, get_schedules_collection
        
        # Find the subject
        subjects_col = get_subjects_collection()
        subject = await subjects_col.find_one({
            "user_id": user_id,
            "name": {"$regex": f"^{subject_name}$", "$options": "i"}
        })
        
        if not subject:
            # Try partial match
            subject = await subjects_col.find_one({
                "user_id": user_id,
                "name": {"$regex": subject_name, "$options": "i"}
            })
        
        if not subject:
            return {"success": False, "error": f"Subject '{subject_name}' not found. Please add it first."}
        
        # Parse date and time - now supports minutes
        date_obj = datetime.fromisoformat(f"{date}T00:00:00")
        start_time = date_obj.replace(hour=start_hour, minute=start_minute, second=0)
        end_time = start_time + timedelta(hours=duration_hours)
        
        # Find or create a schedule for this date range
        schedules_col = get_schedules_collection()
        schedule = await schedules_col.find_one({
            "user_id": user_id,
            "week_start": {"$lte": start_time},
            "week_end": {"$gte": start_time}
        })
        
        schedule_id = str(schedule["_id"]) if schedule else "quick_session"
        
        # Create the session
        sessions_col = get_sessions_collection()
        doc = {
            "user_id": user_id,
            "schedule_id": schedule_id,
            "subject_id": str(subject["_id"]),
            "subject_name": subject["name"],
            "start_time": start_time,
            "end_time": end_time,
            "title": f"{subject['name']} Study Session",
            "status": "scheduled",
            "missed_count": 0,
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None),
            "quick_add": True
        }
        
        result = await sessions_col.insert_one(doc)
        
        return {
            "success": True,
            "session_id": str(result.inserted_id),
            "subject_name": subject["name"],
            "date": date,
            "time": f"{start_time.strftime('%I:%M %p')} - {end_time.strftime('%I:%M %p')}",
            "duration_hours": duration_hours
        }
    
    return await _add()


async def find_session_by_subject_and_date(user_id: str, subject_name: str, date: str) -> dict:
    """
    Find a session by subject name and date. Useful for NLP commands like "move my calculus session".
    
    Args:
        user_id: The user ID
        subject_name: Name or partial name of the subject
        date: Date in YYYY-MM-DD format
        
    Returns:
        Matching session(s) with IDs
    """
    async def _find():
        from app.database import get_sessions_collection
        
        # Parse date
        date_obj = datetime.fromisoformat(f"{date}T00:00:00")
        start_of_day = date_obj.replace(hour=0, minute=0, second=0)
        end_of_day = date_obj.replace(hour=23, minute=59, second=59)
        
        col = get_sessions_collection()
        sessions = []
        
        async for doc in col.find({
            "user_id": user_id,
            "subject_name": {"$regex": subject_name, "$options": "i"},
            "start_time": {"$gte": start_of_day, "$lte": end_of_day},
            "status": {"$nin": ["cancelled"]}
        }).sort([("start_time", 1)]):
            sessions.append({
                "session_id": str(doc["_id"]),
                "subject_name": doc.get("subject_name", "Unknown"),
                "title": doc.get("title", ""),
                "start_time": doc["start_time"].isoformat(),
                "start_time_readable": doc["start_time"].strftime('%I:%M %p'),
                "end_time": doc["end_time"].isoformat(),
                "end_time_readable": doc["end_time"].strftime('%I:%M %p'),
                "status": doc.get("status", "scheduled")
            })
        
        return {
            "sessions": sessions,
            "count": len(sessions),
            "found": len(sessions) > 0
        }
    
    return await _find()


# ============== Tutoring Tools ==============

async def get_subject_topics(user_id: str, subject_id: str) -> dict:
    """
    Get topics for a subject. If no topics exist, suggest creating some.
    
    Args:
        user_id: The user ID
        subject_id: The subject ID to get topics for
        
    Returns:
        Dict with topics for the subject
    """
    async def _get():
        from app.database import get_topics_collection, get_subjects_collection
        
        # Get subject info first
        subjects_col = get_subjects_collection()
        from bson import ObjectId
        subject = await subjects_col.find_one({"_id": ObjectId(subject_id)})
        
        if not subject:
            return {"error": "Subject not found", "topics": [], "count": 0}
        
        topics_col = get_topics_collection()
        topics = []
        
        async for doc in topics_col.find({"subject_id": subject_id}).sort([("difficulty", 1)]):
            topics.append({
                "id": str(doc["_id"]),
                "name": doc["name"],
                "description": doc.get("description", ""),
                "difficulty": doc.get("difficulty", 3),
                "estimated_hours": doc.get("estimated_hours", 1),
                "mastery_level": doc.get("mastery_level", 0)  # 0-100%
            })
        
        return {
            "subject_name": subject["name"],
            "subject_id": subject_id,
            "topics": topics,
            "count": len(topics),
            "has_topics": len(topics) > 0
        }
    
    return await _get()


async def save_practice_result(
    user_id: str,
    subject_id: str,
    topic_name: str,
    question_type: str,
    question: str,
    user_answer: str,
    correct: bool,
    feedback: str,
    difficulty: int
) -> dict:
    """
    Save a practice problem result.
    
    Args:
        user_id: The user ID
        subject_id: The subject ID
        topic_name: Name of the topic practiced
        question_type: Type of question (multiple_choice, short_answer, problem)
        question: The question text
        user_answer: What the user answered
        correct: Whether the answer was correct
        feedback: Feedback given to the user
        difficulty: Difficulty level 1-5
        
    Returns:
        Confirmation of saved result
    """
    async def _save():
        from app.database import get_practice_results_collection
        
        doc = {
            "user_id": user_id,
            "subject_id": subject_id,
            "topic_name": topic_name,
            "question_type": question_type,
            "question": question,
            "user_answer": user_answer,
            "correct": correct,
            "feedback": feedback,
            "difficulty": difficulty,
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        col = get_practice_results_collection()
        result = await col.insert_one(doc)
        
        return {
            "success": True,
            "result_id": str(result.inserted_id),
            "correct": correct,
            "topic": topic_name
        }
    
    return await _save()


async def get_practice_history(user_id: str, subject_id: Optional[str] = None, limit: int = 20) -> dict:
    """
    Get practice problem history for a user.
    
    Args:
        user_id: The user ID
        subject_id: Optional subject ID to filter by
        limit: Maximum number of results to return
        
    Returns:
        Dict with practice history and statistics
    """
    async def _get():
        from app.database import get_practice_results_collection
        
        query = {"user_id": user_id}
        if subject_id:
            query["subject_id"] = subject_id
        
        col = get_practice_results_collection()
        results = []
        total_correct = 0
        total_attempts = 0
        topic_stats = {}
        
        async for doc in col.find(query).sort([("created_at", -1)]).limit(limit):
            total_attempts += 1
            if doc["correct"]:
                total_correct += 1
            
            topic = doc["topic_name"]
            if topic not in topic_stats:
                topic_stats[topic] = {"correct": 0, "total": 0}
            topic_stats[topic]["total"] += 1
            if doc["correct"]:
                topic_stats[topic]["correct"] += 1
            
            results.append({
                "id": str(doc["_id"]),
                "topic": topic,
                "question_type": doc["question_type"],
                "correct": doc["correct"],
                "difficulty": doc["difficulty"],
                "date": doc["created_at"].isoformat()
            })
        
        # Calculate topic accuracies
        topic_accuracies = {}
        for topic, stats in topic_stats.items():
            topic_accuracies[topic] = round(stats["correct"] / stats["total"] * 100, 1) if stats["total"] > 0 else 0
        
        return {
            "results": results,
            "count": len(results),
            "total_attempts": total_attempts,
            "total_correct": total_correct,
            "overall_accuracy": round(total_correct / total_attempts * 100, 1) if total_attempts > 0 else 0,
            "topic_accuracies": topic_accuracies,
            "weak_topics": [t for t, acc in topic_accuracies.items() if acc < 60]
        }
    
    return await _get()


# ============== Analytics Tools ==============

async def calculate_exam_readiness(user_id: str, subject_id: str) -> dict:
    """
    Calculate exam readiness score for a subject.
    
    Args:
        user_id: The user ID
        subject_id: The subject ID to calculate readiness for
        
    Returns:
        Dict with readiness score and factors
    """
    async def _calculate():
        from app.database import get_subjects_collection, get_sessions_collection, get_practice_results_collection
        from bson import ObjectId
        
        subjects_col = get_subjects_collection()
        subject = await subjects_col.find_one({"_id": ObjectId(subject_id)})
        
        if not subject:
            return {"error": "Subject not found", "readiness_score": 0}
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        exam_date = subject.get("exam_date")
        
        # Factor 1: Study hours completed vs goal
        weekly_goal = subject.get("weekly_hours_goal", 4)
        total_studied = subject.get("total_hours_studied", 0)
        study_hours_factor = min(total_studied / max(weekly_goal * 2, 1), 1.0) * 30  # 30% weight
        
        # Factor 2: Days until exam (more time = less urgent, but more preparation possible)
        if exam_date:
            days_until = (exam_date - now).days
            if days_until <= 0:
                time_factor = 0  # Exam passed
            elif days_until <= 3:
                time_factor = 10  # Very urgent, less time to prepare
            elif days_until <= 7:
                time_factor = 15
            else:
                time_factor = 20  # Good amount of time
        else:
            time_factor = 15  # No exam date
        
        # Factor 3: Session completion rate
        sessions_col = get_sessions_collection()
        two_weeks_ago = now - timedelta(days=14)
        completed = 0
        total = 0
        
        async for session in sessions_col.find({
            "user_id": user_id,
            "subject_id": subject_id,
            "start_time": {"$gte": two_weeks_ago}
        }):
            total += 1
            if session.get("status") == "completed":
                completed += 1
        
        completion_rate = completed / total if total > 0 else 0.5
        completion_factor = completion_rate * 25  # 25% weight
        
        # Factor 4: Practice problem accuracy
        practice_col = get_practice_results_collection()
        practice_correct = 0
        practice_total = 0
        
        async for result in practice_col.find({
            "user_id": user_id,
            "subject_id": subject_id
        }).sort([("created_at", -1)]).limit(20):
            practice_total += 1
            if result["correct"]:
                practice_correct += 1
        
        practice_accuracy = practice_correct / practice_total if practice_total > 0 else 0.5
        practice_factor = practice_accuracy * 25  # 25% weight
        
        # Calculate total readiness score
        readiness_score = round(study_hours_factor + time_factor + completion_factor + practice_factor, 1)
        
        return {
            "subject_name": subject["name"],
            "subject_id": subject_id,
            "readiness_score": readiness_score,
            "readiness_level": "ready" if readiness_score >= 70 else "preparing" if readiness_score >= 50 else "needs_work",
            "factors": {
                "study_hours": {
                    "score": round(study_hours_factor, 1),
                    "total_hours": round(total_studied, 1),
                    "weekly_goal": weekly_goal
                },
                "time_until_exam": {
                    "score": time_factor,
                    "days": (exam_date - now).days if exam_date else None,
                    "exam_date": exam_date.isoformat() if exam_date else None
                },
                "session_completion": {
                    "score": round(completion_factor, 1),
                    "rate": round(completion_rate * 100, 1),
                    "completed": completed,
                    "total": total
                },
                "practice_accuracy": {
                    "score": round(practice_factor, 1),
                    "accuracy": round(practice_accuracy * 100, 1),
                    "attempts": practice_total
                }
            },
            "recommendations": await _get_readiness_recommendations(readiness_score, study_hours_factor, completion_factor, practice_factor)
        }
    
    return await _calculate()


async def _get_readiness_recommendations(score, study_factor, completion_factor, practice_factor):
    """Generate recommendations based on readiness factors."""
    recommendations = []
    
    if study_factor < 15:
        recommendations.append("Increase study time - aim for at least 2 hours more per week")
    if completion_factor < 12:
        recommendations.append("Focus on completing scheduled sessions - your completion rate is low")
    if practice_factor < 12:
        recommendations.append("Do more practice problems to reinforce understanding")
    if score >= 70:
        recommendations.append("You're well prepared! Focus on review and weak areas")
    elif score >= 50:
        recommendations.append("Keep up the good work - a bit more practice will help")
    else:
        recommendations.append("Consider scheduling extra study sessions before the exam")
    
    return recommendations


async def identify_weak_areas(user_id: str) -> dict:
    """
    Identify subjects and topics that need more attention.
    
    Args:
        user_id: The user ID
        
    Returns:
        Dict with weak areas and recommendations
    """
    async def _identify():
        from app.database import get_subjects_collection, get_sessions_collection, get_practice_results_collection
        
        subjects_col = get_subjects_collection()
        sessions_col = get_sessions_collection()
        practice_col = get_practice_results_collection()
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        two_weeks_ago = now - timedelta(days=14)
        
        weak_subjects = []
        
        async for subject in subjects_col.find({"user_id": user_id}):
            subject_id = str(subject["_id"])
            issues = []
            severity = 0
            
            # Check study time vs goal
            weekly_goal = subject.get("weekly_hours_goal", 4)
            total_hours = subject.get("total_hours_studied", 0)
            if total_hours < weekly_goal:
                issues.append(f"Only {round(total_hours, 1)}h studied vs {weekly_goal}h goal")
                severity += 2
            
            # Check session completion
            completed = 0
            missed = 0
            async for session in sessions_col.find({
                "user_id": user_id,
                "subject_id": subject_id,
                "start_time": {"$gte": two_weeks_ago}
            }):
                if session.get("status") == "completed":
                    completed += 1
                elif session.get("status") == "missed":
                    missed += 1
            
            if missed > completed:
                issues.append(f"High miss rate: {missed} missed vs {completed} completed")
                severity += 3
            
            # Check upcoming exam
            exam_date = subject.get("exam_date")
            if exam_date:
                days_until = (exam_date - now).days
                if 0 < days_until <= 7 and total_hours < weekly_goal * 2:
                    issues.append(f"Exam in {days_until} days with low preparation")
                    severity += 4
            
            # Check practice accuracy
            correct = 0
            total = 0
            async for result in practice_col.find({
                "user_id": user_id,
                "subject_id": subject_id
            }).limit(10):
                total += 1
                if result["correct"]:
                    correct += 1
            
            if total > 0 and correct / total < 0.5:
                issues.append(f"Low practice accuracy: {round(correct/total*100)}%")
                severity += 2
            
            if issues:
                weak_subjects.append({
                    "subject_id": subject_id,
                    "subject_name": subject["name"],
                    "priority": subject.get("priority", "medium"),
                    "issues": issues,
                    "severity": severity,
                    "exam_date": exam_date.isoformat() if exam_date else None
                })
        
        # Sort by severity
        weak_subjects.sort(key=lambda x: -x["severity"])
        
        return {
            "weak_areas": weak_subjects,
            "count": len(weak_subjects),
            "most_urgent": weak_subjects[0] if weak_subjects else None,
            "recommendations": [
                f"Focus on {weak_subjects[0]['subject_name']}" if weak_subjects else "All subjects look good!",
                "Consider rescheduling missed sessions",
                "Do practice problems for low-accuracy subjects"
            ]
        }
    
    return await _identify()


async def get_study_trends(user_id: str, days: int = 14) -> dict:
    """
    Get study trends over time.
    
    Args:
        user_id: The user ID
        days: Number of days to analyze
        
    Returns:
        Dict with daily study data and trends
    """
    async def _get():
        from app.database import get_sessions_collection
        
        sessions_col = get_sessions_collection()
        start_date = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
        
        # Initialize daily stats
        daily_stats = {}
        for i in range(days):
            date = (start_date + timedelta(days=i)).strftime("%Y-%m-%d")
            daily_stats[date] = {
                "date": date,
                "hours_studied": 0,
                "sessions_completed": 0,
                "sessions_missed": 0,
                "subjects": set()
            }
        
        # Aggregate session data
        async for session in sessions_col.find({
            "user_id": user_id,
            "start_time": {"$gte": start_date}
        }):
            date = session["start_time"].strftime("%Y-%m-%d")
            if date in daily_stats:
                if session.get("status") == "completed":
                    duration = (session["end_time"] - session["start_time"]).total_seconds() / 3600
                    daily_stats[date]["hours_studied"] += duration
                    daily_stats[date]["sessions_completed"] += 1
                    daily_stats[date]["subjects"].add(session.get("subject_name", "Unknown"))
                elif session.get("status") == "missed":
                    daily_stats[date]["sessions_missed"] += 1
        
        # Convert to list and calculate totals
        daily_list = []
        total_hours = 0
        total_completed = 0
        total_missed = 0
        
        for date in sorted(daily_stats.keys()):
            stats = daily_stats[date]
            stats["subjects"] = list(stats["subjects"])
            stats["hours_studied"] = round(stats["hours_studied"], 2)
            daily_list.append(stats)
            total_hours += stats["hours_studied"]
            total_completed += stats["sessions_completed"]
            total_missed += stats["sessions_missed"]
        
        # Calculate trends
        first_week = sum(d["hours_studied"] for d in daily_list[:7])
        second_week = sum(d["hours_studied"] for d in daily_list[7:])
        trend = "improving" if second_week > first_week else "declining" if second_week < first_week else "stable"
        
        return {
            "daily_data": daily_list,
            "summary": {
                "total_hours": round(total_hours, 2),
                "avg_daily_hours": round(total_hours / days, 2),
                "total_completed": total_completed,
                "total_missed": total_missed,
                "completion_rate": round(total_completed / (total_completed + total_missed) * 100, 1) if (total_completed + total_missed) > 0 else 0
            },
            "trend": trend,
            "period_days": days
        }
    
    return await _get()


# ============== Adaptive Learning / Pattern Tools ==============

async def get_user_patterns(user_id: str) -> dict:
    """
    Get learned productivity patterns for a user.
    
    Args:
        user_id: The user ID
        
    Returns:
        Dict with hour/day productivity rates and preferences
    """
    async def _get():
        from app.services.pattern_service import pattern_service
        patterns = await pattern_service.get_user_patterns(user_id)
        
        if patterns:
            # Clean up for JSON serialization
            if "_id" in patterns:
                patterns["_id"] = str(patterns["_id"])
            if "updated_at" in patterns:
                patterns["updated_at"] = patterns["updated_at"].isoformat()
        
        return patterns or {"message": "No patterns available yet"}
    
    return await _get()


async def get_optimal_study_times(user_id: str, subject_id: Optional[str] = None) -> dict:
    """
    Get optimal study times based on user's historical performance.
    
    Args:
        user_id: The user ID
        subject_id: Optional subject ID for subject-specific recommendations
        
    Returns:
        Dict with optimal hours, days, and duration preferences
    """
    async def _get():
        from app.services.pattern_service import pattern_service
        return await pattern_service.get_optimal_study_times(user_id, subject_id)
    
    return await _get()


async def suggest_schedule_optimization(user_id: str) -> dict:
    """
    Analyze current schedule and suggest optimizations based on patterns.
    
    Args:
        user_id: The user ID
        
    Returns:
        Dict with optimization suggestions
    """
    async def _get():
        from app.services.pattern_service import pattern_service
        return await pattern_service.suggest_schedule_optimization(user_id)
    
    return await _get()
