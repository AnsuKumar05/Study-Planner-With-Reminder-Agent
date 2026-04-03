"""
Pattern Learning Service - Analyzes user behavior to optimize schedules.

Tracks productivity patterns by time of day, day of week, and subject
to provide personalized schedule recommendations.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional

from app.database import (
    get_sessions_collection,
    get_user_patterns_collection,
    get_users_collection
)


class PatternService:
    """Service for learning and applying user productivity patterns."""
    
    def __init__(self):
        self.running = False
        self._task = None
    
    async def start(self):
        """Start the pattern learning service."""
        if self.running:
            return
        self.running = True
        self._task = asyncio.create_task(self._run_loop())
        print("[+] Pattern learning service started")
    
    async def stop(self):
        """Stop the pattern learning service."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        print("[*] Pattern learning service stopped")
    
    async def _run_loop(self):
        """Background loop to update patterns periodically."""
        while self.running:
            try:
                await self._update_all_user_patterns()
            except Exception as e:
                print(f"[!] Error in pattern service loop: {e}")
            
            # Update patterns every hour
            await asyncio.sleep(3600)
    
    async def _update_all_user_patterns(self):
        """Update patterns for all users."""
        users_col = get_users_collection()
        async for user in users_col.find({}):
            await self.update_user_patterns(str(user["_id"]))
    
    async def update_user_patterns(self, user_id: str) -> Dict[str, Any]:
        """
        Analyze a user's session history and update their productivity patterns.
        
        Tracks:
        - Hour productivity: completion rate by hour of day
        - Day productivity: completion rate by day of week
        - Subject preferences: best times for each subject
        - Session duration preference: average preferred session length
        """
        sessions_col = get_sessions_collection()
        patterns_col = get_user_patterns_collection()
        
        # Get last 30 days of sessions
        start_date = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=30)
        
        # Initialize tracking dictionaries
        hour_stats = {str(h): {"completed": 0, "total": 0} for h in range(24)}
        day_stats = {d: {"completed": 0, "total": 0} for d in [
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
        ]}
        subject_times = {}  # subject_id -> {hour -> completion_count}
        session_durations = []
        
        # Analyze sessions
        async for session in sessions_col.find({
            "user_id": user_id,
            "start_time": {"$gte": start_date}
        }):
            hour = str(session["start_time"].hour)
            day = session["start_time"].strftime("%A")
            status = session.get("status", "scheduled")
            subject_id = session.get("subject_id", "unknown")
            
            # Track hour stats
            hour_stats[hour]["total"] += 1
            if status == "completed":
                hour_stats[hour]["completed"] += 1
            
            # Track day stats
            day_stats[day]["total"] += 1
            if status == "completed":
                day_stats[day]["completed"] += 1
            
            # Track subject time preferences
            if subject_id not in subject_times:
                subject_times[subject_id] = {"morning": 0, "afternoon": 0, "evening": 0}
            
            if status == "completed":
                hour_int = session["start_time"].hour
                if 5 <= hour_int < 12:
                    subject_times[subject_id]["morning"] += 1
                elif 12 <= hour_int < 17:
                    subject_times[subject_id]["afternoon"] += 1
                else:
                    subject_times[subject_id]["evening"] += 1
            
            # Track session durations for completed sessions
            if status == "completed":
                duration = (session["end_time"] - session["start_time"]).total_seconds() / 60
                session_durations.append(duration)
        
        # Calculate productivity rates
        hour_productivity = {}
        for hour, stats in hour_stats.items():
            if stats["total"] > 0:
                hour_productivity[hour] = round(stats["completed"] / stats["total"], 2)
        
        day_productivity = {}
        for day, stats in day_stats.items():
            if stats["total"] > 0:
                day_productivity[day] = round(stats["completed"] / stats["total"], 2)
        
        # Determine best times for each subject
        subject_preferences = {}
        for subject_id, times in subject_times.items():
            if sum(times.values()) > 0:
                best_time = max(times, key=times.get)
                subject_preferences[subject_id] = best_time
        
        # Calculate average session duration preference
        avg_duration = round(sum(session_durations) / len(session_durations)) if session_durations else 60
        
        # Determine optimal hours (top 5 by completion rate)
        sorted_hours = sorted(hour_productivity.items(), key=lambda x: x[1], reverse=True)
        optimal_hours = [int(h) for h, _ in sorted_hours[:5] if hour_productivity.get(h, 0) > 0.5]
        
        # Determine optimal days
        sorted_days = sorted(day_productivity.items(), key=lambda x: x[1], reverse=True)
        optimal_days = [d for d, rate in sorted_days if rate > 0.5]
        
        # Build pattern document
        pattern_doc = {
            "user_id": user_id,
            "hour_productivity": hour_productivity,
            "day_productivity": day_productivity,
            "subject_preferences": subject_preferences,
            "avg_session_duration_preference": avg_duration,
            "optimal_hours": optimal_hours,
            "optimal_days": optimal_days,
            "total_sessions_analyzed": sum(s["total"] for s in hour_stats.values()),
            "updated_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        # Upsert the pattern
        await patterns_col.update_one(
            {"user_id": user_id},
            {"$set": pattern_doc},
            upsert=True
        )
        
        return pattern_doc
    
    async def get_user_patterns(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get stored patterns for a user."""
        patterns_col = get_user_patterns_collection()
        pattern = await patterns_col.find_one({"user_id": user_id})
        
        if pattern:
            pattern["_id"] = str(pattern["_id"])
            return pattern
        
        # If no patterns exist, generate them
        return await self.update_user_patterns(user_id)
    
    async def get_optimal_study_times(self, user_id: str, subject_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get optimal study times for a user, optionally for a specific subject.
        
        Returns recommended hours and days based on historical performance.
        """
        patterns = await self.get_user_patterns(user_id)
        
        if not patterns:
            # Return defaults if no patterns
            return {
                "optimal_hours": [9, 10, 14, 15, 16],
                "optimal_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                "preferred_duration": 60,
                "subject_best_time": None
            }
        
        result = {
            "optimal_hours": patterns.get("optimal_hours", [9, 10, 14, 15, 16]),
            "optimal_days": patterns.get("optimal_days", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]),
            "preferred_duration": patterns.get("avg_session_duration_preference", 60),
            "subject_best_time": None
        }
        
        # Add subject-specific preference if available
        if subject_id and patterns.get("subject_preferences"):
            result["subject_best_time"] = patterns["subject_preferences"].get(subject_id)
        
        return result
    
    async def suggest_schedule_optimization(self, user_id: str) -> Dict[str, Any]:
        """
        Analyze current schedule and suggest optimizations based on patterns.
        """
        patterns = await self.get_user_patterns(user_id)
        sessions_col = get_sessions_collection()
        
        if not patterns:
            return {"suggestions": [], "message": "Not enough data for suggestions"}
        
        suggestions = []
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        week_ahead = now + timedelta(days=7)
        
        # Analyze upcoming sessions
        low_productivity_sessions = []
        
        async for session in sessions_col.find({
            "user_id": user_id,
            "start_time": {"$gte": now, "$lte": week_ahead},
            "status": "scheduled"
        }):
            hour = str(session["start_time"].hour)
            day = session["start_time"].strftime("%A")
            
            hour_rate = patterns.get("hour_productivity", {}).get(hour, 0.5)
            day_rate = patterns.get("day_productivity", {}).get(day, 0.5)
            
            # Flag sessions in low-productivity slots
            if hour_rate < 0.4 or day_rate < 0.4:
                low_productivity_sessions.append({
                    "session_id": str(session["_id"]),
                    "subject": session.get("subject_name", "Unknown"),
                    "current_time": session["start_time"].strftime("%A %I:%M %p"),
                    "hour_rate": hour_rate,
                    "day_rate": day_rate
                })
        
        # Generate suggestions
        if low_productivity_sessions:
            optimal_hours = patterns.get("optimal_hours", [])
            optimal_days = patterns.get("optimal_days", [])
            
            for session in low_productivity_sessions[:3]:  # Top 3 suggestions
                suggestions.append({
                    "type": "reschedule",
                    "session_id": session["session_id"],
                    "subject": session["subject"],
                    "current_time": session["current_time"],
                    "reason": f"Low historical completion rate at this time ({int(session['hour_rate']*100)}%)",
                    "recommendation": f"Consider moving to {optimal_hours[0] if optimal_hours else 10}:00 on {optimal_days[0] if optimal_days else 'Monday'}"
                })
        
        # Check if using optimal times
        if patterns.get("optimal_hours"):
            suggestions.append({
                "type": "general",
                "recommendation": f"Your most productive hours are: {', '.join(str(h) + ':00' for h in patterns['optimal_hours'][:3])}"
            })
        
        return {
            "suggestions": suggestions,
            "optimal_hours": patterns.get("optimal_hours", []),
            "optimal_days": patterns.get("optimal_days", []),
            "sessions_analyzed": patterns.get("total_sessions_analyzed", 0)
        }


# Singleton instance
pattern_service = PatternService()
