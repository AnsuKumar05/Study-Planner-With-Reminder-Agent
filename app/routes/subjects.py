"""Subject management routes."""
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.routes.auth import get_current_user
from app.database import get_subjects_collection
from app.models import SubjectCreate, SubjectUpdate, SubjectResponse

router = APIRouter()


@router.get("", response_model=List[SubjectResponse])
async def list_subjects(user: dict = Depends(get_current_user)):
    """List all subjects for the current user."""
    subjects = get_subjects_collection()
    
    result = []
    async for doc in subjects.find({"user_id": user["id"]}).sort([("priority", 1), ("name", 1)]):
        result.append(SubjectResponse(
            id=str(doc["_id"]),
            user_id=doc["user_id"],
            name=doc["name"],
            priority=doc["priority"],
            exam_date=doc.get("exam_date"),
            weekly_hours_goal=doc.get("weekly_hours_goal", 4),
            color=doc.get("color"),
            total_hours_studied=doc.get("total_hours_studied", 0),
            created_at=doc["created_at"]
        ))
    
    return result


@router.post("", response_model=SubjectResponse)
async def create_subject(
    subject: SubjectCreate,
    user: dict = Depends(get_current_user)
):
    """Create a new subject."""
    subjects = get_subjects_collection()
    
    # Check for duplicate name
    existing = await subjects.find_one({
        "user_id": user["id"],
        "name": {"$regex": f"^{subject.name}$", "$options": "i"}
    })
    if existing:
        raise HTTPException(status_code=400, detail="Subject with this name already exists")
    
    doc = {
        "user_id": user["id"],
        "name": subject.name,
        "priority": subject.priority.value,
        "exam_date": subject.exam_date,
        "weekly_hours_goal": subject.weekly_hours_goal,
        "color": subject.color or _generate_color(subject.name),
        "total_hours_studied": 0,
        "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
    }
    
    result = await subjects.insert_one(doc)
    
    return SubjectResponse(
        id=str(result.inserted_id),
        user_id=user["id"],
        name=doc["name"],
        priority=doc["priority"],
        exam_date=doc["exam_date"],
        weekly_hours_goal=doc["weekly_hours_goal"],
        color=doc["color"],
        total_hours_studied=0,
        created_at=doc["created_at"]
    )


@router.get("/{subject_id}", response_model=SubjectResponse)
async def get_subject(subject_id: str, user: dict = Depends(get_current_user)):
    """Get a specific subject."""
    subjects = get_subjects_collection()
    
    doc = await subjects.find_one({
        "_id": ObjectId(subject_id),
        "user_id": user["id"]
    })
    
    if not doc:
        raise HTTPException(status_code=404, detail="Subject not found")
    
    return SubjectResponse(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        name=doc["name"],
        priority=doc["priority"],
        exam_date=doc.get("exam_date"),
        weekly_hours_goal=doc.get("weekly_hours_goal", 4),
        color=doc.get("color"),
        total_hours_studied=doc.get("total_hours_studied", 0),
        created_at=doc["created_at"]
    )


@router.patch("/{subject_id}", response_model=SubjectResponse)
async def update_subject(
    subject_id: str,
    updates: SubjectUpdate,
    user: dict = Depends(get_current_user)
):
    """Update a subject."""
    subjects = get_subjects_collection()
    
    # Build update dict
    update_dict = {}
    if updates.name is not None:
        update_dict["name"] = updates.name
    if updates.priority is not None:
        update_dict["priority"] = updates.priority.value
    if updates.exam_date is not None:
        update_dict["exam_date"] = updates.exam_date
    if updates.weekly_hours_goal is not None:
        update_dict["weekly_hours_goal"] = updates.weekly_hours_goal
    if updates.color is not None:
        update_dict["color"] = updates.color
    
    if not update_dict:
        raise HTTPException(status_code=400, detail="No updates provided")
    
    update_dict["updated_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    
    result = await subjects.find_one_and_update(
        {"_id": ObjectId(subject_id), "user_id": user["id"]},
        {"$set": update_dict},
        return_document=True
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Subject not found")
    
    return SubjectResponse(
        id=str(result["_id"]),
        user_id=result["user_id"],
        name=result["name"],
        priority=result["priority"],
        exam_date=result.get("exam_date"),
        weekly_hours_goal=result.get("weekly_hours_goal", 4),
        color=result.get("color"),
        total_hours_studied=result.get("total_hours_studied", 0),
        created_at=result["created_at"]
    )


@router.delete("/{subject_id}")
async def delete_subject(subject_id: str, user: dict = Depends(get_current_user)):
    """Delete a subject."""
    subjects = get_subjects_collection()
    
    result = await subjects.delete_one({
        "_id": ObjectId(subject_id),
        "user_id": user["id"]
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Subject not found")
    
    return {"message": "Subject deleted"}


def _generate_color(name: str) -> str:
    """Generate a color based on name hash."""
    colors = [
        "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7",
        "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#85C1E9"
    ]
    return colors[hash(name) % len(colors)]
