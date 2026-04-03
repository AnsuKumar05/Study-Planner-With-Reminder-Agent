"""Session management routes."""
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.routes.auth import get_current_user
from app.database import get_sessions_collection, get_subjects_collection
from app.models import SessionCreate, SessionUpdate, SessionResponse

router = APIRouter()


@router.get("", response_model=List[SessionResponse])
async def list_sessions(
    status: str = None,
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    """List sessions for the current user."""
    sessions = get_sessions_collection()
    
    query = {"user_id": user["id"]}
    if status:
        query["status"] = status
    
    result = []
    async for doc in sessions.find(query).sort([("start_time", 1)]).limit(limit):
        result.append(SessionResponse(
            id=str(doc["_id"]),
            schedule_id=doc.get("schedule_id", ""),
            subject_id=doc["subject_id"],
            subject_name=doc.get("subject_name"),
            start_time=doc["start_time"],
            end_time=doc["end_time"],
            status=doc.get("status", "scheduled"),
            missed_count=doc.get("missed_count", 0),
            completed_at=doc.get("completed_at"),
            created_at=doc["created_at"]
        ))
    
    return result


@router.get("/upcoming", response_model=List[SessionResponse])
async def get_upcoming_sessions(
    hours: int = 24,
    user: dict = Depends(get_current_user)
):
    """Get upcoming sessions within specified hours."""
    from datetime import timedelta
    
    sessions = get_sessions_collection()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    deadline = now + timedelta(hours=hours)
    
    result = []
    async for doc in sessions.find({
        "user_id": user["id"],
        "start_time": {"$gte": now, "$lte": deadline},
        "status": {"$in": ["scheduled", "rescheduled"]}
    }).sort([("start_time", 1)]):
        result.append(SessionResponse(
            id=str(doc["_id"]),
            schedule_id=doc.get("schedule_id", ""),
            subject_id=doc["subject_id"],
            subject_name=doc.get("subject_name"),
            start_time=doc["start_time"],
            end_time=doc["end_time"],
            status=doc.get("status", "scheduled"),
            missed_count=doc.get("missed_count", 0),
            completed_at=doc.get("completed_at"),
            created_at=doc["created_at"]
        ))
    
    return result


@router.post("/{session_id}/complete", response_model=SessionResponse)
async def complete_session(
    session_id: str,
    user: dict = Depends(get_current_user)
):
    """Mark a session as completed."""
    sessions = get_sessions_collection()
    subjects = get_subjects_collection()
    
    # Get the session first
    session = await sessions.find_one({
        "_id": ObjectId(session_id),
        "user_id": user["id"]
    })
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.get("status") == "completed":
        raise HTTPException(status_code=400, detail="Session already completed")
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    
    # Update session
    result = await sessions.find_one_and_update(
        {"_id": ObjectId(session_id)},
        {
            "$set": {
                "status": "completed",
                "completed_at": now
            }
        },
        return_document=True
    )
    
    # Update subject hours
    duration = (session["end_time"] - session["start_time"]).total_seconds() / 3600
    await subjects.update_one(
        {"_id": ObjectId(session["subject_id"])},
        {"$inc": {"total_hours_studied": duration}}
    )
    
    return SessionResponse(
        id=str(result["_id"]),
        schedule_id=result.get("schedule_id", ""),
        subject_id=result["subject_id"],
        subject_name=result.get("subject_name"),
        start_time=result["start_time"],
        end_time=result["end_time"],
        status="completed",
        missed_count=result.get("missed_count", 0),
        completed_at=now,
        created_at=result["created_at"]
    )


@router.post("/{session_id}/missed", response_model=SessionResponse)
async def mark_session_missed(
    session_id: str,
    user: dict = Depends(get_current_user)
):
    """Mark a session as missed (triggers rescheduling)."""
    sessions = get_sessions_collection()
    
    session = await sessions.find_one({
        "_id": ObjectId(session_id),
        "user_id": user["id"]
    })
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.get("status") in ["completed", "missed"]:
        raise HTTPException(status_code=400, detail=f"Session already {session.get('status')}")
    
    result = await sessions.find_one_and_update(
        {"_id": ObjectId(session_id)},
        {
            "$set": {"status": "missed"},
            "$inc": {"missed_count": 1}
        },
        return_document=True
    )
    
    return SessionResponse(
        id=str(result["_id"]),
        schedule_id=result.get("schedule_id", ""),
        subject_id=result["subject_id"],
        subject_name=result.get("subject_name"),
        start_time=result["start_time"],
        end_time=result["end_time"],
        status="missed",
        missed_count=result.get("missed_count", 1),
        completed_at=None,
        created_at=result["created_at"]
    )


@router.patch("/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: str,
    updates: SessionUpdate,
    user: dict = Depends(get_current_user)
):
    """Update a session."""
    sessions = get_sessions_collection()
    
    update_dict = {}
    if updates.start_time is not None:
        update_dict["start_time"] = updates.start_time
    if updates.end_time is not None:
        update_dict["end_time"] = updates.end_time
    if updates.status is not None:
        update_dict["status"] = updates.status.value
    
    if not update_dict:
        raise HTTPException(status_code=400, detail="No updates provided")
    
    update_dict["updated_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    
    result = await sessions.find_one_and_update(
        {"_id": ObjectId(session_id), "user_id": user["id"]},
        {"$set": update_dict},
        return_document=True
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionResponse(
        id=str(result["_id"]),
        schedule_id=result.get("schedule_id", ""),
        subject_id=result["subject_id"],
        subject_name=result.get("subject_name"),
        start_time=result["start_time"],
        end_time=result["end_time"],
        status=result.get("status", "scheduled"),
        missed_count=result.get("missed_count", 0),
        completed_at=result.get("completed_at"),
        created_at=result["created_at"]
    )
