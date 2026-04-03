"""Reminder routes."""
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.routes.auth import get_current_user
from app.database import get_reminders_collection
from app.models import ReminderResponse

router = APIRouter()


async def run_reminder_agent(user_id: str, action: str) -> dict:
    """Run the reminder agent."""
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai.types import Content, Part
    from agents.reminder_agent import reminder_agent
    
    session_service = InMemorySessionService()
    runner = Runner(
        agent=reminder_agent,
        app_name="study_planner",
        session_service=session_service
    )
    
    session = await session_service.create_session(
        app_name="study_planner",
        user_id=user_id,
        session_id=f"reminder_{user_id}_{datetime.now(timezone.utc).replace(tzinfo=None).timestamp()}",
        state={"user_id": user_id}
    )
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    current_date_str = now.strftime("%Y-%m-%d")
    current_time_str = now.strftime("%H:%M:%S UTC")
    current_datetime_str = now.strftime("%A, %B %d, %Y at %I:%M %p UTC")
    
    if action == "generate":
        message = f"""
        Current Date and Time: {current_datetime_str} ({current_date_str} {current_time_str})
        
        Generate reminders for user {user_id}:
        
        1. Check for upcoming sessions in the next 24 hours
        2. Check for upcoming exams in the next 7 days
        3. Check user's compliance stats to see if motivation is needed
        4. Create appropriate reminders for each situation
        
        Be encouraging and helpful in your reminder messages.
        Use the current date ({current_date_str}) to calculate when reminders should be sent.
        """
    elif action == "reschedule":
        message = f"""
        Current Date and Time: {current_datetime_str} ({current_date_str} {current_time_str})
        
        Handle missed sessions for user {user_id}:
        
        1. Find all missed sessions
        2. Check for available time slots
        3. Reschedule each missed session
        4. Create reschedule reminders to notify the user
        
        Prioritize sessions that have been missed the least.
        Use the current date ({current_date_str}) to determine which sessions are in the past.
        """
    else:
        message = f"""
        Current Date and Time: {current_datetime_str} ({current_date_str} {current_time_str})
        
        Check reminders status for user {user_id}
        """
    
    user_content = Content(role="user", parts=[Part(text=message)])
    
    response_text = ""
    try:
        result = runner.run_async(
            session_id=session.id,
            user_id=user_id,
            new_message=user_content
        )
        
        if hasattr(result, "__aiter__"):
            async for event in result:
                if hasattr(event, 'content') and event.content:
                    if hasattr(event.content, 'parts'):
                        for part in event.content.parts:
                            if hasattr(part, 'text') and part.text:
                                response_text += part.text
        else:
            final_res = await result
            if hasattr(final_res, 'content') and final_res.content and hasattr(final_res.content, 'parts'):
                for part in final_res.content.parts:
                    if hasattr(part, 'text') and part.text:
                        response_text += part.text
                        
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Reminder LLM stream error: {e}")
        return {
            "error": str(e), 
            "response": response_text,
            "message": "Action failed during generation"
        }
    finally:
        # Keep runner in scope to prevent premature garbage collection
        # and allow background cleanup tasks to complete
        import asyncio
        try:
            # Try to close if methods exist
            if hasattr(runner, 'aclose'):
                await asyncio.wait_for(runner.aclose(), timeout=1.0)
            elif hasattr(runner, 'close'):
                runner.close()
        except (AttributeError, asyncio.TimeoutError, Exception):
            pass
        
        # Small delay to allow background cleanup tasks to complete
        await asyncio.sleep(0.05)
    
    return {"response": response_text, "error": None}


@router.get("/upcoming", response_model=List[ReminderResponse])
async def get_upcoming_reminders(
    hours: int = 24,
    user: dict = Depends(get_current_user)
):
    """Get upcoming reminders."""
    reminders = get_reminders_collection()
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    deadline = now + timedelta(hours=hours)
    
    result = []
    async for doc in reminders.find({
        "user_id": user["id"],
        "scheduled_for": {"$gte": now, "$lte": deadline},
        "status": "pending"
    }).sort([("scheduled_for", 1)]):
        result.append(ReminderResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            session_id=doc.get("session_id"),
            type=doc["type"],
            title=doc["title"],
            message=doc["message"],
            scheduled_for=doc["scheduled_for"],
            sent_at=doc.get("sent_at"),
            status=doc["status"]
        ))
    
    return result


@router.post("/generate")
async def generate_reminders(user: dict = Depends(get_current_user)):
    """Generate reminders using the AI agent."""
    result = await run_reminder_agent(user["id"], "generate")
    
    if result.get("error"):
        return {
            "status": "error",
            "error": result["error"],
            "reminders_created": 0,
            "agent_response": result.get("response", "")
        }
    
    # Count created reminders
    reminders = get_reminders_collection()
    recent_count = await reminders.count_documents({
        "user_id": user["id"],
        "created_at": {"$gte": datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)}
    })
    
    return {
        "status": "success",
        "reminders_created": recent_count,
        "agent_response": result.get("response", "")
    }


@router.post("/reschedule")
async def trigger_rescheduling(user: dict = Depends(get_current_user)):
    """Trigger rescheduling of missed sessions."""
    result = await run_reminder_agent(user["id"], "reschedule")
    
    if result.get("error"):
        return {
            "status": "error",
            "error": result["error"],
            "agent_response": result.get("response", "")
        }
    
    return {
        "status": "success",
        "agent_response": result.get("response", "")
    }


@router.post("/{reminder_id}/dismiss")
async def dismiss_reminder(
    reminder_id: str,
    user: dict = Depends(get_current_user)
):
    """Dismiss a reminder."""
    reminders = get_reminders_collection()
    
    result = await reminders.update_one(
        {"_id": ObjectId(reminder_id), "user_id": user["id"]},
        {"$set": {"status": "dismissed"}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    return {"message": "Reminder dismissed"}


@router.post("/{reminder_id}/send")
async def mark_reminder_sent(
    reminder_id: str,
    user: dict = Depends(get_current_user)
):
    """Mark a reminder as sent."""
    reminders = get_reminders_collection()
    
    result = await reminders.update_one(
        {"_id": ObjectId(reminder_id), "user_id": user["id"]},
        {"$set": {"status": "sent", "sent_at": datetime.now(timezone.utc).replace(tzinfo=None)}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    return {"message": "Reminder marked as sent"}
