"""Metrics and compliance tracking routes."""
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends

from app.routes.auth import get_current_user
from app.database import get_sessions_collection, get_metrics_collection
from app.models import ComplianceMetrics, WeeklyMetrics

router = APIRouter()


@router.get("/compliance", response_model=ComplianceMetrics)
async def get_compliance_metrics(
    period: str = "week",
    user: dict = Depends(get_current_user)
):
    """Get compliance metrics for the user."""
    sessions = get_sessions_collection()
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    
    if period == "week":
        start_date = now - timedelta(days=7)
    elif period == "month":
        start_date = now - timedelta(days=30)
    else:
        start_date = now - timedelta(days=7)
    
    # Aggregate session stats
    stats = {
        "total": 0,
        "completed": 0,
        "missed": 0,
        "rescheduled": 0,
        "hours_planned": 0,
        "hours_studied": 0
    }
    
    async for doc in sessions.find({
        "user_id": user["id"],
        "start_time": {"$gte": start_date}
    }):
        stats["total"] += 1
        duration = (doc["end_time"] - doc["start_time"]).total_seconds() / 3600
        stats["hours_planned"] += duration
        
        status = doc.get("status", "scheduled")
        if status == "completed":
            stats["completed"] += 1
            stats["hours_studied"] += duration
        elif status == "missed":
            stats["missed"] += 1
        elif status == "rescheduled":
            stats["rescheduled"] += 1
    
    compliance_rate = stats["completed"] / stats["total"] if stats["total"] > 0 else 0
    
    # Calculate streak
    streak = await _calculate_streak(user["id"])
    
    return ComplianceMetrics(
        user_id=user["id"],
        period=period,
        total_sessions=stats["total"],
        completed_sessions=stats["completed"],
        missed_sessions=stats["missed"],
        rescheduled_sessions=stats["rescheduled"],
        compliance_rate=round(compliance_rate, 3),
        total_hours_planned=round(stats["hours_planned"], 2),
        total_hours_studied=round(stats["hours_studied"], 2),
        streak_days=streak
    )


@router.get("/weekly", response_model=List[WeeklyMetrics])
async def get_weekly_metrics(
    weeks: int = 4,
    user: dict = Depends(get_current_user)
):
    """Get weekly metrics for the past N weeks."""
    sessions = get_sessions_collection()
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    result = []
    
    for i in range(weeks):
        week_end = now - timedelta(days=i * 7)
        week_start = week_end - timedelta(days=7)
        
        stats = {"total": 0, "completed": 0, "missed": 0, "rescheduled": 0, "hours": 0}
        
        async for doc in sessions.find({
            "user_id": user["id"],
            "start_time": {"$gte": week_start, "$lt": week_end}
        }):
            stats["total"] += 1
            status = doc.get("status", "scheduled")
            
            if status == "completed":
                stats["completed"] += 1
                duration = (doc["end_time"] - doc["start_time"]).total_seconds() / 3600
                stats["hours"] += duration
            elif status == "missed":
                stats["missed"] += 1
            elif status == "rescheduled":
                stats["rescheduled"] += 1
        
        compliance = stats["completed"] / stats["total"] if stats["total"] > 0 else 0
        
        result.append(WeeklyMetrics(
            week_start=week_start,
            compliance_rate=round(compliance, 3),
            missed_sessions=stats["missed"],
            rescheduled_count=stats["rescheduled"],
            hours_studied=round(stats["hours"], 2)
        ))
    
    return result


@router.get("/summary")
async def get_metrics_summary(user: dict = Depends(get_current_user)):
    """Get a summary of all key metrics."""
    sessions = get_sessions_collection()
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    week_ago = now - timedelta(days=7)
    
    # This week's stats
    total_this_week = 0
    completed_this_week = 0
    hours_this_week = 0
    
    async for doc in sessions.find({
        "user_id": user["id"],
        "start_time": {"$gte": week_ago}
    }):
        total_this_week += 1
        if doc.get("status") == "completed":
            completed_this_week += 1
            duration = (doc["end_time"] - doc["start_time"]).total_seconds() / 3600
            hours_this_week += duration
    
    # Upcoming sessions
    upcoming_24h = await sessions.count_documents({
        "user_id": user["id"],
        "start_time": {"$gte": now, "$lte": now + timedelta(hours=24)},
        "status": {"$in": ["scheduled", "rescheduled"]}
    })
    
    # Pending reschedules
    pending_reschedules = await sessions.count_documents({
        "user_id": user["id"],
        "status": "missed"
    })
    
    streak = await _calculate_streak(user["id"])
    
    return {
        "this_week": {
            "sessions_completed": completed_this_week,
            "sessions_total": total_this_week,
            "hours_studied": round(hours_this_week, 2),
            "compliance_rate": round(completed_this_week / total_this_week, 3) if total_this_week > 0 else 0
        },
        "upcoming_24h": upcoming_24h,
        "pending_reschedules": pending_reschedules,
        "streak_days": streak
    }


async def _calculate_streak(user_id: str) -> int:
    """Calculate the current study streak in days."""
    sessions = get_sessions_collection()
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    streak = 0
    check_date = now.date()
    
    # Check each day going back
    for _ in range(365):  # Max 1 year
        day_start = datetime.combine(check_date, datetime.min.time())
        day_end = datetime.combine(check_date, datetime.max.time())
        
        # Check if user completed any session on this day
        completed = await sessions.count_documents({
            "user_id": user_id,
            "start_time": {"$gte": day_start, "$lte": day_end},
            "status": "completed"
        })
        
        if completed > 0:
            streak += 1
            check_date = check_date - timedelta(days=1)
        else:
            # If today, don't break streak yet
            if check_date == now.date():
                check_date = check_date - timedelta(days=1)
            else:
                break
    
    return streak
