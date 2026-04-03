"""Notification routes for in-app notifications."""
from typing import List
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.routes.auth import get_current_user
from app.services.notification_service import notification_service

router = APIRouter()


@router.get("")
async def get_notifications(
    unread_only: bool = False,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """Get notifications for the current user."""
    notifications = await notification_service.get_user_notifications(
        user_id=user["id"],
        limit=limit,
        unread_only=unread_only
    )
    
    return {
        "notifications": notifications,
        "count": len(notifications),
        "unread_count": sum(1 for n in notifications if not n["read"])
    }


@router.post("/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user: dict = Depends(get_current_user)
):
    """Mark a notification as read."""
    success = await notification_service.mark_notification_read(
        notification_id=notification_id,
        user_id=user["id"]
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return {"message": "Notification marked as read"}


@router.post("/read-all")
async def mark_all_notifications_read(
    user: dict = Depends(get_current_user)
):
    """Mark all notifications as read."""
    count = await notification_service.mark_all_read(user["id"])
    
    return {
        "message": f"Marked {count} notifications as read",
        "count": count
    }
