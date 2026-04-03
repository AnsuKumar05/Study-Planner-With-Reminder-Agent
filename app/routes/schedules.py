"""Schedule generation and management routes."""
import asyncio
import time
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
from bson import ObjectId

from app.routes.auth import get_current_user
from app.database import get_schedules_collection, get_sessions_collection, get_subjects_collection
from app.models import ScheduleGenerateRequest, ScheduleResponse, SessionInSchedule

router = APIRouter()
logger = logging.getLogger(__name__)

# --- Global LLM Management State ---
last_llm_call_time = 0.0
last_failure_time = 0.0
BLOCK_DURATION_SECONDS = 60.0
MIN_REQUEST_INTERVAL = 12.0  # 5 req/min buffer

# Per-user concurrency lock to prevent duplicate overlapping LLM triggers
user_locks = {}

def get_user_lock(user_id: str) -> asyncio.Lock:
    if user_id not in user_locks:
        user_locks[user_id] = asyncio.Lock()
    return user_locks[user_id]


async def run_scheduler_agent(user_id: str, request: ScheduleGenerateRequest) -> dict:
    global last_failure_time, last_llm_call_time
    
    # 1. Circuit Breaker Checks
    if time.time() - last_failure_time < BLOCK_DURATION_SECONDS:
        return {
            "success": False,
            "error": "Service temporarily unavailable"
        }
        
    # 2. Concurrency Duplicate Prevention
    user_lock = get_user_lock(user_id)
    if user_lock.locked():
        return {
            "success": False,
            "error": "A schedule generation is already in progress. Please wait."
        }
        
    async with user_lock:
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai.types import Content, Part
        from agents.scheduler_agent import scheduler_agent
        
        session_service = InMemorySessionService()
        runner = Runner(
            agent=scheduler_agent,
            app_name="study_planner",
            session_service=session_service
        )
        
        session = await session_service.create_session(
            app_name="study_planner",
            user_id=user_id,
            session_id=f"schedule_{user_id}_{time.time()}",
            state={"user_id": user_id}
        )
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        message = f"""
        Generate an optimized study schedule for user {user_id} with these parameters:
        - Start date: {request.start_date.isoformat()}
        - End date: {request.end_date.isoformat()}
        - Preferred hours per day: {request.preferred_hours_per_day}
        - Preferred study window: {request.preferred_start_hour}:00 to {request.preferred_end_hour}:00
        """
        
        user_content = Content(role="user", parts=[Part(text=message)])
        
        max_retries = 3
        base_delay = 5.0
        
        for attempt in range(max_retries):
            response_text = ""
            
            # 3. Global Rate Limiting Buffer (5 requests per min max)
            elapsed = time.time() - last_llm_call_time
            if elapsed < MIN_REQUEST_INTERVAL:
                await asyncio.sleep(MIN_REQUEST_INTERVAL - elapsed)
                
            last_llm_call_time = time.time()
            
            try:
                result = runner.run_async(session_id=session.id, user_id=user_id, new_message=user_content)
                
                if hasattr(result, "__aiter__"):
                    async for event in result:
                        if not event:
                            continue
                        if hasattr(event, 'content') and event.content:
                            parts = getattr(event.content, "parts", [])
                            for part in parts:
                                text = getattr(part, 'text', None)
                                if text:
                                    response_text += text
                else:
                    final_res = await result
                    if hasattr(final_res, 'content') and final_res.content:
                        parts = getattr(final_res.content, 'parts', [])
                        for part in parts:
                            text = getattr(part, 'text', None)
                            if text:
                                response_text += text
                
                try:
                    if hasattr(runner, 'aclose'):
                        await asyncio.wait_for(runner.aclose(), timeout=1.0)
                    elif hasattr(runner, 'close'):
                        runner.close()
                except:
                    pass
                    
                return {
                    "success": True, 
                    "response": response_text if response_text else "Basic structure constructed."
                }
                
            except Exception as e:
                error_str = str(e).lower()
                
                # 4. Retry handling parsing dynamic API retryDelay payload
                if "exhausted" in error_str or "429" in error_str or "quota" in error_str:
                    if attempt < max_retries - 1:
                        delay_match = re.search(r"retrydelay.*?(\d+)s", error_str)
                        if delay_match:
                            delay = int(delay_match.group(1))
                        else:
                            delay = base_delay * (2 ** attempt)
                            
                        await asyncio.sleep(delay)
                        continue
                
                # Terminal Circuit Breaker
                last_failure_time = time.time()
                logger.exception("LLM request failed")
                return {
                    "success": False,
                    "error": "Service temporarily unavailable"
                }
                
        return {
            "success": False,
            "error": "Service temporarily unavailable"
        }


@router.post("/generate")
async def generate_schedule(
    request: ScheduleGenerateRequest,
    user: dict = Depends(get_current_user)
):
    try:
        # Guarantee Single Call / No multi-nested parallel agents
        result = await run_scheduler_agent(user["id"], request)
        
        # 5. Robust Clean Fallback logic avoiding 500 endpoint crashes
        if not result.get("success"):
            return {
                "id": "fallback_schedule",
                "user_id": user["id"],
                "week_start": request.start_date,
                "week_end": request.end_date,
                "sessions": [],
                "total_hours": 0,
                "generated_by_agent": False,
                "agent_reasoning": "AI service temporarily unavailable. Generating default layout logic.",
                "error": result.get("error", "Service unavailable"),
                "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
            }
            
        schedules = get_schedules_collection()
        schedule = await schedules.find_one(
            {
                "user_id": user["id"],
                "week_start": {"$lte": request.end_date},
                "week_end": {"$gte": request.start_date}
            },
            sort=[("created_at", -1)]
        )
        
        if not schedule:
            schedule = await schedules.find_one(
                {"user_id": user["id"]},
                sort=[("created_at", -1)]
            )
            
        if not schedule:
            return ScheduleResponse(
                id="pending",
                user_id=user["id"],
                week_start=request.start_date,
                week_end=request.end_date,
                sessions=[],
                total_hours=0,
                generated_by_agent=True,
                agent_reasoning=result.get("response", "Schedule generation in progress"),
                created_at=datetime.now(timezone.utc).replace(tzinfo=None)
            )
            
        sessions_col = get_sessions_collection()
        sessions = []
        total_hours = 0
        
        session_docs = await sessions_col.find({"schedule_id": str(schedule["_id"])}).to_list(length=100)
        for session in session_docs:
            duration = (session["end_time"] - session["start_time"]).total_seconds() / 3600
            total_hours += duration
            
            subject_name = session.get("subject_name", "Unknown")
            sessions.append(SessionInSchedule(
                id=str(session["_id"]),
                subject_id=session["subject_id"],
                subject_name=subject_name,
                start_time=session["start_time"],
                end_time=session["end_time"],
                status=session.get("status", "scheduled"),
                duration_hours=round(duration, 2)
            ))
            
        # Removed asynchronous nested double-call to `run_reminder_agent` which exhausted Quotas
             
        return ScheduleResponse(
            id=str(schedule["_id"]),
            user_id=user["id"],
            week_start=schedule["week_start"],
            week_end=schedule["week_end"],
            sessions=sessions,
            total_hours=round(total_hours, 2),
            generated_by_agent=True,
            agent_reasoning=schedule.get("agent_reasoning", result.get("response")),
            created_at=schedule["created_at"]
        )
    except Exception as e:
        logger.exception("LLM request failed")
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


@router.get("/current")
async def get_current_schedule(user: dict = Depends(get_current_user)):
    try:
        schedules = get_schedules_collection()
        sessions_col = get_sessions_collection()
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        schedule = await schedules.find_one({
            "user_id": user["id"],
            "week_start": {"$lte": now},
            "week_end": {"$gte": now}
        })
        
        if not schedule:
            schedule = await schedules.find_one(
                {"user_id": user["id"]},
                sort=[("created_at", -1)]
            )
            
        if not schedule:
            return JSONResponse(status_code=200, content=None)
            
        sessions = []
        total_hours = 0
        
        session_docs = await sessions_col.find({"schedule_id": str(schedule["_id"])}).to_list(length=100)
        for session in session_docs:
            duration = (session["end_time"] - session["start_time"]).total_seconds() / 3600
            total_hours += duration
            
            sessions.append(SessionInSchedule(
                id=str(session["_id"]),
                subject_id=session["subject_id"],
                subject_name=session.get("subject_name", "Unknown"),
                start_time=session["start_time"],
                end_time=session["end_time"],
                status=session.get("status", "scheduled"),
                duration_hours=round(duration, 2)
            ))
            
        return ScheduleResponse(
            id=str(schedule["_id"]),
            user_id=user["id"],
            week_start=schedule["week_start"],
            week_end=schedule["week_end"],
            sessions=sessions,
            total_hours=round(total_hours, 2),
            generated_by_agent=schedule.get("generated_by_agent", False),
            agent_reasoning=schedule.get("agent_reasoning"),
            created_at=schedule["created_at"]
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


@router.get("")
async def list_schedules(limit: int = 10, user: dict = Depends(get_current_user)):
    try:
        schedules = get_schedules_collection()
        sessions_col = get_sessions_collection()
        
        result = []
        schedule_docs = await schedules.find({"user_id": user["id"]}).sort([("created_at", -1)]).to_list(length=limit)
        for schedule in schedule_docs:
            sessions = []
            total_hours = 0
            
            session_docs = await sessions_col.find({"schedule_id": str(schedule["_id"])}).to_list(length=100)
            for session in session_docs:
                duration = (session["end_time"] - session["start_time"]).total_seconds() / 3600
                total_hours += duration
                
                sessions.append(SessionInSchedule(
                    id=str(session["_id"]),
                    subject_id=session["subject_id"],
                    subject_name=session.get("subject_name", "Unknown"),
                    start_time=session["start_time"],
                    end_time=session["end_time"],
                    status=session.get("status", "scheduled"),
                    duration_hours=round(duration, 2)
                ))
            
            result.append(ScheduleResponse(
                id=str(schedule["_id"]),
                user_id=user["id"],
                week_start=schedule["week_start"],
                week_end=schedule["week_end"],
                sessions=sessions,
                total_hours=round(total_hours, 2),
                generated_by_agent=schedule.get("generated_by_agent", False),
                agent_reasoning=schedule.get("agent_reasoning"),
                created_at=schedule["created_at"]
            ))
            
        return result
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})
