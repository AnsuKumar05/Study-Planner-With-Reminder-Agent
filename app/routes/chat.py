"""Chat interface for agents with auto-routing and conversation history."""
import logging
import asyncio
import time
import re
from datetime import datetime, timezone
from typing import Dict, List
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse

from app.routes.auth import get_current_user
from app.models import ChatRequest, ChatResponse

router = APIRouter()
logger = logging.getLogger(__name__)

# --- Global LLM Management State ---
_conversation_history: Dict[str, List[dict]] = defaultdict(list)
MAX_HISTORY_MESSAGES = 20

# Global Rate Limiting & Circuit Breaker (cross-module sharing simulated via globals)
last_llm_call_time = 0.0
last_failure_time = 0.0
BLOCK_DURATION_SECONDS = 60.0
MIN_REQUEST_INTERVAL = 12.0  # Configured for 5 req/min (1 every 12s)

# Concurrency Locks to prevent duplicate concurrent LLM requests per user
user_locks = {}

def get_user_lock(user_id: str) -> asyncio.Lock:
    if user_id not in user_locks:
        user_locks[user_id] = asyncio.Lock()
    return user_locks[user_id]


def get_conversation_history(user_id: str) -> List[dict]:
    return _conversation_history[user_id]


def add_to_history(user_id: str, role: str, content: str, agent: str = None):
    _conversation_history[user_id].append({
        "role": role,
        "content": content,
        "agent": agent,
        "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    })
    
    if len(_conversation_history[user_id]) > MAX_HISTORY_MESSAGES:
        _conversation_history[user_id] = _conversation_history[user_id][-MAX_HISTORY_MESSAGES:]


def clear_history(user_id: str):
    _conversation_history[user_id] = []


def format_history_for_context(user_id: str) -> str:
    history = get_conversation_history(user_id)
    if not history:
        return ""
    
    formatted = "\n## Recent Conversation History\n"
    formatted += "(Use this context to understand what the user is referring to)\n\n"
    
    for msg in history[-10:]:
        role = "User" if msg["role"] == "user" else f"Assistant ({msg.get('agent', 'unknown')})"
        content = msg["content"][:500] + "..." if len(msg["content"]) > 500 else msg["content"]
        formatted += f"**{role}**: {content}\n\n"
    
    return formatted


def detect_agent_intent(user_id: str, message: str) -> str:
    message_lower = message.lower()
    
    reminder_keywords = [
        "remind", "reminder", "notification", "alert", "notify",
        "don't forget", "missed session", "send me", "let me know"
    ]
    scheduler_keywords = [
        "schedule", "session", "move", "cancel", "swap", "reschedule",
        "tomorrow", "today", "this week", "next week", "add session",
        "what do i have", "when is my", "extend", "free time", "available",
        "what's on", "my sessions", "study time", "generate schedule",
        "change my", "shift my", "postpone", "add subject", "create subject", 
        "new subject", "add a subject", "make the session", "create the session", 
        "book", "slot"
    ]
    
    for kw in reminder_keywords:
        if kw in message_lower:
            return "reminder"
    for kw in scheduler_keywords:
        if kw in message_lower:
            return "scheduler"
            
    history = get_conversation_history(user_id)
    if history:
        recent_messages = history[-6:]
        last_agent = None
        for msg in reversed(recent_messages):
            if msg.get("agent"):
                last_agent = msg.get("agent")
                break
                
        follow_up_indicators = [
            "yes", "yeah", "ok", "okay", "sure", "do it", "make it", 
            "create it", "go ahead", "please", "do that", "make that",
            "yes please", "yep", "then do", "then make", "set it",
            "book it", "schedule it"
        ]
        
        is_follow_up = any(ind in message_lower for ind in follow_up_indicators)
        if is_follow_up and last_agent in ["scheduler", "reminder"]:
            return last_agent
            
        recent_text = " ".join([m.get("content", "").lower() for m in recent_messages])
        scheduler_context_keywords = [
            "session", "schedule", "integrals", "calculus", "physics", "subject",
            "study session", "tomorrow", "time slot"
        ]
        if is_follow_up and any(kw in recent_text for kw in scheduler_context_keywords):
            return "scheduler"
            
    return "tutor"


async def run_agent_chat(user_id: str, message: str, agent_name: str) -> dict:
    global last_failure_time, last_llm_call_time
    start_time = datetime.now(timezone.utc).replace(tzinfo=None)
    
    # 1. Circuit Breaker Global Check
    if time.time() - last_failure_time < BLOCK_DURATION_SECONDS:
        return {
            "success": False,
            "error": "Service temporarily unavailable",
            "message": "Chat failed"
        }
        
    # 2. Prevent Duplicate/Concurrent Executions per user
    user_lock = get_user_lock(user_id)
    if user_lock.locked():
        return {
            "success": False,
            "error": "A request is already processing. Please wait.",
            "message": "Request blocked"
        }
        
    async with user_lock:
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai.types import Content, Part
        
        if agent_name == "scheduler":
            from agents.scheduler_agent import scheduler_agent as agent
        elif agent_name == "reminder":
            from agents.reminder_agent import reminder_agent as agent
        elif agent_name == "tutor":
            from agents.tutor_agent import tutor_agent as agent
        else:
            return {"success": False, "error": f"Unknown agent: {agent_name}"}
            
        session_service = InMemorySessionService()
        runner = Runner(
            agent=agent,
            app_name="study_planner",
            session_service=session_service
        )
        
        session = await session_service.create_session(
            app_name="study_planner",
            user_id=user_id,
            session_id=f"chat_{agent_name}_{user_id}_{time.time()}",
            state={"user_id": user_id}
        )
        
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        current_date_str = now.strftime("%Y-%m-%d")
        current_time_str = now.strftime("%H:%M:%S UTC")
        current_datetime_str = now.strftime("%A, %B %d, %Y at %I:%M %p UTC")
        
        history_context = format_history_for_context(user_id)
        full_message = f"""
        Current Date and Time: {current_datetime_str} ({current_date_str} {current_time_str})
        User ID: {user_id}
        
        {history_context}
        
        ## Current User Message
        {message}
        
        ## Instructions
        Please help the user with their request. If you need to access their data, use tools.
        IMPORTANT: Today is {current_date_str}. Calculate dates based on today. Look at history context.
        """
        
        user_content = Content(role="user", parts=[Part(text=full_message)])
        max_retries = 3
        base_delay = 5.0
        
        for attempt in range(max_retries):
            response_text = ""
            
            # 3. Global Rate Limiter Check (1 req / 12s)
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
                        if hasattr(event, "content") and event.content:
                            parts = getattr(event.content, "parts", [])
                            for part in parts:
                                text = getattr(part, "text", None)
                                if text:
                                    response_text += text
                else:
                    final_res = await result
                    if hasattr(final_res, "content") and final_res.content:
                        parts = getattr(final_res.content, "parts", [])
                        for part in parts:
                            text = getattr(part, "text", None)
                            if text:
                                response_text += text
                                
                duration_ms = int((datetime.now(timezone.utc).replace(tzinfo=None) - start_time).total_seconds() * 1000)
                
                try:
                    if hasattr(runner, 'aclose'):
                        await asyncio.wait_for(runner.aclose(), timeout=1.0)
                    elif hasattr(runner, 'close'):
                        runner.close()
                except:
                    pass
                
                return {
                    "success": True,
                    "response": response_text if response_text else "No response generated",
                    "duration_ms": duration_ms
                }
                
            except Exception as e:
                error_str = str(e).lower()
                
                # 4. Exponential Backoff & Retry Delay parsing for Quota Errors
                if "exhausted" in error_str or "429" in error_str or "quota" in error_str:
                    if attempt < max_retries - 1:
                        # Extract exact retryDelay string if API returned it (e.g. 'retryDelay': '33s')
                        delay_match = re.search(r"retrydelay.*?(\d+)s", error_str)
                        if delay_match:
                            delay = int(delay_match.group(1))
                        else:
                            delay = base_delay * (2 ** attempt)
                            
                        # Respect limit
                        await asyncio.sleep(delay)
                        continue
                
                # 5. Circuit Breaker Tracking (Trips only on terminal failure)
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


@router.post("", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatRequest,
    user: dict = Depends(get_current_user)
):
    try:
        valid_agents = ["scheduler", "reminder", "tutor"]
        
        if not request.agent or request.agent not in valid_agents:
            agent = detect_agent_intent(user["id"], request.message)
        else:
            agent = request.agent
            
        add_to_history(user["id"], "user", request.message)
        
        # Safe single LLM call. Does not trigger secondary backend layers.
        result = await run_agent_chat(user["id"], request.message, agent)
        
        if not result.get("success"):
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": result.get("error", "Service temporarily unavailable")
                }
            )
            
        add_to_history(user["id"], "assistant", result["response"], agent)
        
        return {
            "agent": agent,
            "response": result["response"],
            "duration_ms": result.get("duration_ms", 0)
        }
    except Exception as e:
        logger.exception("LLM request failed")
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})


@router.delete("/history")
async def clear_chat_history(user: dict = Depends(get_current_user)):
    try:
        clear_history(user["id"])
        return {"message": "Conversation history cleared"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})
