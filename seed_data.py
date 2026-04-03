"""
Seed Data Script for Study Planner.

Creates sample data for testing the system.
"""
import asyncio
from datetime import datetime, timedelta
from passlib.context import CryptContext
from pymongo import AsyncMongoClient

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Update this to match your MongoDB connection
MONGODB_URI = "mongodb://localhost:27017/"
MONGODB_DATABASE = "study_planner"


async def seed_data():
    """Seed the database with sample data."""
    client = AsyncMongoClient(MONGODB_URI)
    db = client[MONGODB_DATABASE]
    
    print("[*] Seeding database...")
    
    # Create test user
    users = db["users"]
    existing_user = await users.find_one({"email": "student@example.com"})
    
    if existing_user:
        user_id = str(existing_user["_id"])
        print(f"  [+] User already exists: {user_id}")
    else:
        result = await users.insert_one({
            "email": "student@example.com",
            "password_hash": pwd_context.hash("password123"),
            "name": "Test Student",
            "preferences": {},
            "created_at": datetime.utcnow()
        })
        user_id = str(result.inserted_id)
        print(f"  [+] Created user: {user_id}")
    
    # Create subjects
    subjects = db["subjects"]
    now = datetime.utcnow()
    
    subject_data = [
        {
            "name": "Calculus",
            "priority": "high",
            "exam_date": now + timedelta(days=14),
            "weekly_hours_goal": 8,
            "color": "#FF6B6B"
        },
        {
            "name": "Physics",
            "priority": "high",
            "exam_date": now + timedelta(days=10),
            "weekly_hours_goal": 7,
            "color": "#4ECDC4"
        },
        {
            "name": "Computer Science",
            "priority": "medium",
            "exam_date": now + timedelta(days=21),
            "weekly_hours_goal": 6,
            "color": "#45B7D1"
        },
        {
            "name": "English Literature",
            "priority": "low",
            "exam_date": None,
            "weekly_hours_goal": 4,
            "color": "#96CEB4"
        },
        {
            "name": "History",
            "priority": "medium",
            "exam_date": now + timedelta(days=18),
            "weekly_hours_goal": 5,
            "color": "#FFEAA7"
        },
    ]
    
    subject_ids = {}
    for subject in subject_data:
        existing = await subjects.find_one({"user_id": user_id, "name": subject["name"]})
        if existing:
            subject_ids[subject["name"]] = str(existing["_id"])
        else:
            result = await subjects.insert_one({
                "user_id": user_id,
                **subject,
                "total_hours_studied": 0,
                "created_at": datetime.utcnow()
            })
            subject_ids[subject["name"]] = str(result.inserted_id)
    
    print(f"  [+] Created/verified {len(subject_ids)} subjects")
    
    # Create some sample sessions (simulating past study)
    sessions = db["sessions"]
    schedules = db["schedules"]
    
    # Create a past schedule
    week_ago = now - timedelta(days=7)
    existing_schedule = await schedules.find_one({
        "user_id": user_id,
        "week_start": {"$gte": week_ago - timedelta(days=1)}
    })
    
    if not existing_schedule:
        schedule_result = await schedules.insert_one({
            "user_id": user_id,
            "week_start": week_ago,
            "week_end": week_ago + timedelta(days=7),
            "session_ids": [],
            "total_hours": 0,
            "generated_by_agent": False,
            "agent_reasoning": "Sample seed data schedule",
            "created_at": week_ago
        })
        schedule_id = str(schedule_result.inserted_id)
        
        # Create sample sessions for the past week
        session_data = [
            # Day 1
            {"subject": "Calculus", "day": 0, "hour": 9, "duration": 1.5, "status": "completed"},
            {"subject": "Physics", "day": 0, "hour": 14, "duration": 1.5, "status": "completed"},
            # Day 2
            {"subject": "Computer Science", "day": 1, "hour": 10, "duration": 2, "status": "completed"},
            {"subject": "History", "day": 1, "hour": 15, "duration": 1.5, "status": "missed"},
            # Day 3
            {"subject": "Calculus", "day": 2, "hour": 9, "duration": 1.5, "status": "completed"},
            {"subject": "English Literature", "day": 2, "hour": 14, "duration": 1, "status": "completed"},
            # Day 4
            {"subject": "Physics", "day": 3, "hour": 10, "duration": 2, "status": "completed"},
            {"subject": "Computer Science", "day": 3, "hour": 15, "duration": 1.5, "status": "missed"},
            # Day 5
            {"subject": "Calculus", "day": 4, "hour": 9, "duration": 1.5, "status": "completed"},
            {"subject": "History", "day": 4, "hour": 14, "duration": 1.5, "status": "completed"},
            # Day 6
            {"subject": "Physics", "day": 5, "hour": 10, "duration": 2, "status": "completed"},
            # Day 7
            {"subject": "Computer Science", "day": 6, "hour": 14, "duration": 2, "status": "completed"},
        ]
        
        session_count = 0
        for s in session_data:
            start = week_ago + timedelta(days=s["day"], hours=s["hour"])
            end = start + timedelta(hours=s["duration"])
            
            await sessions.insert_one({
                "user_id": user_id,
                "schedule_id": schedule_id,
                "subject_id": subject_ids[s["subject"]],
                "subject_name": s["subject"],
                "start_time": start,
                "end_time": end,
                "title": f"{s['subject']} Study Session",
                "status": s["status"],
                "missed_count": 1 if s["status"] == "missed" else 0,
                "completed_at": end if s["status"] == "completed" else None,
                "created_at": week_ago
            })
            session_count += 1
            
            # Update subject hours if completed
            if s["status"] == "completed":
                await subjects.update_one(
                    {"_id": subject_ids[s["subject"]]},
                    {"$inc": {"total_hours_studied": s["duration"]}}
                )
        
        print(f"  [+] Created {session_count} sample sessions")
    else:
        print("  [+] Sample sessions already exist")
    
    # Create some sample reminders
    reminders = db["reminders"]
    existing_reminders = await reminders.count_documents({"user_id": user_id})
    
    if existing_reminders == 0:
        reminder_data = [
            {
                "type": "upcoming",
                "title": "Calculus in 1 hour",
                "message": "Your Calculus study session starts at 9:00 AM. Get ready!",
                "scheduled_for": now + timedelta(hours=1),
                "status": "pending"
            },
            {
                "type": "deadline",
                "title": "Physics Exam in 10 days",
                "message": "Your Physics exam is coming up. You've studied 7 hours so far.",
                "scheduled_for": now + timedelta(hours=2),
                "status": "pending"
            },
            {
                "type": "motivation",
                "title": "Great progress this week!",
                "message": "You've completed 10 out of 12 sessions. Keep it up!",
                "scheduled_for": now + timedelta(hours=3),
                "status": "pending"
            }
        ]
        
        for r in reminder_data:
            await reminders.insert_one({
                "user_id": user_id,
                "session_id": None,
                **r,
                "sent_at": None,
                "created_at": now
            })
        
        print(f"  [+] Created {len(reminder_data)} sample reminders")
    else:
        print("  [+] Sample reminders already exist")
    
    await client.close()
    
    print("\n[+] Seeding complete!")
    print("\n[*] Test credentials:")
    print("    Email: student@example.com")
    print("    Password: password123")


if __name__ == "__main__":
    asyncio.run(seed_data())
