"""Background service for automatic reminder generation and sending."""
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Set

from app.database import (
    get_reminders_collection,
    get_sessions_collection,
    get_users_collection
)
from app.services.notification_service import notification_service


class ReminderService:
    """Service for automatically managing reminders in the background."""
    
    def __init__(self):
        self.running = False
        self._task = None
        self.processed_users: Set[str] = set()
    
    async def start(self):
        """Start the background reminder service."""
        if self.running:
            return
        
        self.running = True
        self._task = asyncio.create_task(self._run_loop())
        print("[+] Reminder service started")
    
    async def stop(self):
        """Stop the background reminder service."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        print("[*] Reminder service stopped")
    
    async def _run_loop(self):
        """Main loop for reminder processing."""
        while self.running:
            try:
                # Process due reminders (every minute)
                await self._process_due_reminders()
                
                # Generate new reminders for all users (every hour)
                # Check every 5 minutes if it's time to generate
                if datetime.now(timezone.utc).replace(tzinfo=None).minute % 60 < 5:  # Run in first 5 minutes of each hour
                    await self._generate_reminders_for_all_users()
                
                # Check for missed sessions and reschedule (every 15 minutes)
                if datetime.now(timezone.utc).replace(tzinfo=None).minute % 15 == 0:
                    await self._handle_missed_sessions()
                
                # Wait 1 minute before next iteration
                await asyncio.sleep(60)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[!] Error in reminder service: {e}")
                await asyncio.sleep(60)  # Wait before retrying
    
    async def _process_due_reminders(self):
        """Process reminders that are due to be sent."""
        reminders_col = get_reminders_collection()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # Find reminders that are due (scheduled_for <= now) and still pending
        async for reminder in reminders_col.find({
            "status": "pending",
            "scheduled_for": {"$lte": now}
        }).limit(50):  # Process up to 50 at a time
            try:
                # Send notification via all available channels
                notification_result = await notification_service.send_reminder(
                    user_id=reminder["user_id"],
                    reminder_id=str(reminder["_id"]),
                    title=reminder.get("title", "Study Reminder"),
                    message=reminder.get("message", ""),
                    reminder_type=reminder.get("type", "upcoming")
                )
                
                # Mark as sent
                await reminders_col.update_one(
                    {"_id": reminder["_id"]},
                    {
                        "$set": {
                            "status": "sent",
                            "sent_at": now
                        }
                    }
                )
                
                channels = [k for k, v in notification_result.items() if v and k != "error"]
                print(f"[*] Reminder sent via {', '.join(channels) if channels else 'in-app'}: "
                      f"{reminder.get('title', 'Untitled')} for user {reminder['user_id']}")
                
            except Exception as e:
                print(f"[!] Error processing reminder {reminder.get('_id')}: {e}")
    
    async def _generate_reminders_for_all_users(self):
        """Generate reminders for all active users."""
        users_col = get_users_collection()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # Only run once per hour (avoid duplicate runs)
        if now.minute > 5:
            return
        
        print("[*] Generating reminders for all users...")
        
        user_count = 0
        async for user in users_col.find({}):
            try:
                user_id = str(user["_id"])
                
                # Skip if we processed this user recently (within last 50 minutes)
                if user_id in self.processed_users:
                    continue
                
                # Generate reminders for this user
                from app.routes.reminders import run_reminder_agent
                result = await run_reminder_agent(user_id, "generate")
                
                if not result.get("error"):
                    self.processed_users.add(user_id)
                    user_count += 1
                    print(f"[+] Generated reminders for user {user_id}")
                
                # Small delay between users to avoid overwhelming the system
                await asyncio.sleep(2)
                
            except Exception as e:
                print(f"[!] Error generating reminders for user {user.get('_id')}: {e}")
        
        # Clear processed users set every hour
        if now.minute < 5:
            self.processed_users.clear()
        
        print(f"[+] Reminder generation complete for {user_count} users")
    
    async def _handle_missed_sessions(self):
        """
        Check for overdue sessions and either:
        1. Auto-reschedule to next available slot (if next day has room)
        2. Mark as missed (if no available slot)
        """
        sessions_col = get_sessions_collection()
        reminders_col = get_reminders_collection()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # Find sessions that should have ended but are still scheduled
        # (overdue by more than 15 minutes past end time)
        
        missed_count = 0
        rescheduled_count = 0
        
        async for session in sessions_col.find({
            "status": "scheduled",
            "end_time": {"$lt": now - timedelta(minutes=15)}
        }).limit(100):
            try:
                user_id = session["user_id"]
                session_duration = session["end_time"] - session["start_time"]
                
                # Try to find an available slot in the next day
                new_slot = await self._find_next_available_slot(
                    user_id=user_id,
                    duration=session_duration,
                    preferred_start_hour=9,
                    preferred_end_hour=21
                )
                
                if new_slot:
                    # Auto-reschedule to the new slot
                    new_start, new_end = new_slot
                    
                    await sessions_col.update_one(
                        {"_id": session["_id"]},
                        {
                            "$set": {
                                "start_time": new_start,
                                "end_time": new_end,
                                "status": "rescheduled",
                                "rescheduled_at": now,
                                "rescheduled_from": session["start_time"],
                                "auto_rescheduled": True
                            }
                        }
                    )
                    
                    # Create a notification about the reschedule
                    await reminders_col.insert_one({
                        "user_id": user_id,
                        "session_id": str(session["_id"]),
                        "type": "reschedule",
                        "title": f"📅 {session.get('subject_name', 'Session')} Rescheduled",
                        "message": f"Your missed session has been automatically moved to {new_start.strftime('%A at %I:%M %p')}.",
                        "scheduled_for": now,
                        "status": "pending",
                        "created_at": now
                    })
                    
                    rescheduled_count += 1
                    print(f"[+] Auto-rescheduled session {session['_id']} to {new_start.strftime('%Y-%m-%d %H:%M')}")
                    
                else:
                    # No available slot - mark as missed
                    await sessions_col.update_one(
                        {"_id": session["_id"]},
                        {
                            "$set": {
                                "status": "missed",
                                "missed_at": now,
                                "missed_count": session.get("missed_count", 0) + 1
                            }
                        }
                    )
                    
                    # Create a notification about the missed session
                    await reminders_col.insert_one({
                        "user_id": user_id,
                        "session_id": str(session["_id"]),
                        "type": "motivation",
                        "title": f"⏰ Missed: {session.get('subject_name', 'Session')}",
                        "message": f"You missed your {session.get('subject_name', 'study')} session. No available slots found for auto-reschedule. Consider manually rescheduling.",
                        "scheduled_for": now,
                        "status": "pending",
                        "created_at": now
                    })
                    
                    missed_count += 1
                    print(f"[*] Marked session {session['_id']} as missed (no slots available)")
                
            except Exception as e:
                print(f"[!] Error handling overdue session {session.get('_id')}: {e}")
        
        if rescheduled_count > 0 or missed_count > 0:
            print(f"[*] Processed overdue sessions: {rescheduled_count} rescheduled, {missed_count} missed")
    
    async def _find_next_available_slot(
        self, 
        user_id: str, 
        duration: timedelta,
        preferred_start_hour: int = 9,
        preferred_end_hour: int = 21
    ):
        """
        Find the next available time slot for a session.
        Checks tomorrow and the day after for available slots.
        
        Returns (start_time, end_time) tuple or None if no slot found.
        """
        sessions_col = get_sessions_collection()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # Check the next 2 days for available slots
        for days_ahead in [1, 2]:
            check_date = now + timedelta(days=days_ahead)
            
            # Get all sessions for this day
            day_start = check_date.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = check_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            existing_sessions = []
            async for session in sessions_col.find({
                "user_id": user_id,
                "start_time": {"$gte": day_start, "$lte": day_end},
                "status": {"$nin": ["cancelled", "missed"]}
            }).sort([("start_time", 1)]):
                existing_sessions.append({
                    "start": session["start_time"],
                    "end": session["end_time"]
                })
            
            # Find gaps in the schedule
            available_slots = []
            
            # Check from preferred start hour
            current_time = check_date.replace(hour=preferred_start_hour, minute=0, second=0, microsecond=0)
            end_of_day = check_date.replace(hour=preferred_end_hour, minute=0, second=0, microsecond=0)
            
            for session in existing_sessions:
                if current_time + duration <= session["start"]:
                    # There's a gap before this session
                    available_slots.append((current_time, current_time + duration))
                
                # Move current time to after this session
                current_time = max(current_time, session["end"])
            
            # Check for slot after the last session
            if current_time + duration <= end_of_day:
                available_slots.append((current_time, current_time + duration))
            
            # Return the first available slot
            if available_slots:
                return available_slots[0]
        
        # No slots found in the next 2 days
        return None


# Global instance
reminder_service = ReminderService()
