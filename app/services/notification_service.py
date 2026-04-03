"""Notification service for sending reminders via multiple channels."""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
from datetime import datetime, timezone

from app.config import get_settings
from app.database import get_users_collection, get_notifications_collection

settings = get_settings()


class NotificationService:
    """Service for sending notifications via multiple channels."""
    
    def __init__(self):
        # Check if SMTP is configured (handle missing attributes gracefully)
        smtp_host = getattr(settings, 'smtp_host', '')
        smtp_user = getattr(settings, 'smtp_user', '')
        smtp_password = getattr(settings, 'smtp_password', '')
        self.smtp_enabled = bool(smtp_host and smtp_user and smtp_password)
    
    async def send_reminder(
        self,
        user_id: str,
        reminder_id: str,
        title: str,
        message: str,
        reminder_type: str
    ) -> Dict[str, Any]:
        """
        Send a reminder notification via all available channels.
        
        Returns:
            Dict with status of each notification channel
        """
        # Get user info
        users_col = get_users_collection()
        user = await users_col.find_one({"_id": user_id})
        
        if not user:
            return {"error": "User not found"}
        
        results = {
            "in_app": False,
            "email": False,
            "browser": False
        }
        
        # 1. Store in-app notification (always available)
        try:
            await self._create_in_app_notification(
                user_id=user_id,
                reminder_id=reminder_id,
                title=title,
                message=message,
                reminder_type=reminder_type
            )
            results["in_app"] = True
        except Exception as e:
            print(f"[!] Failed to create in-app notification: {e}")
        
        # 2. Send email notification (if configured)
        if self.smtp_enabled:
            try:
                await self._send_email_notification(
                    email=user.get("email"),
                    name=user.get("name", "Student"),
                    title=title,
                    message=message,
                    reminder_type=reminder_type
                )
                results["email"] = True
            except Exception as e:
                print(f"[!] Failed to send email notification: {e}")
        
        # 3. Browser push notifications are handled client-side
        # The frontend will check for new notifications and request permission
        
        return results
    
    async def _create_in_app_notification(
        self,
        user_id: str,
        reminder_id: str,
        title: str,
        message: str,
        reminder_type: str
    ):
        """Create an in-app notification."""
        notifications_col = get_notifications_collection()
        
        notification = {
            "user_id": user_id,
            "reminder_id": reminder_id,
            "title": title,
            "message": message,
            "type": reminder_type,
            "read": False,
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None)
        }
        
        await notifications_col.insert_one(notification)
    
    async def _send_email_notification(
        self,
        email: str,
        name: str,
        title: str,
        message: str,
        reminder_type: str
    ):
        """Send email notification via SMTP."""
        if not self.smtp_enabled:
            return
        
        # Create email
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"📚 Study Reminder: {title}"
        smtp_from = getattr(settings, 'smtp_from_email', '') or getattr(settings, 'smtp_user', '')
        msg['From'] = smtp_from
        msg['To'] = email
        
        # Email body
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                          color: white; padding: 20px; border-radius: 8px 8px 0 0; }}
                .content {{ background: #f9f9f9; padding: 20px; border-radius: 0 0 8px 8px; }}
                .reminder-type {{ display: inline-block; padding: 4px 12px; 
                                 background: #667eea; color: white; border-radius: 4px; 
                                 font-size: 12px; margin-bottom: 10px; }}
                .message {{ background: white; padding: 15px; border-radius: 4px; 
                           margin: 15px 0; border-left: 4px solid #667eea; }}
                .footer {{ text-align: center; margin-top: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📚 Study Planner Reminder</h1>
                </div>
                <div class="content">
                    <div class="reminder-type">{reminder_type.upper()}</div>
                    <h2>{title}</h2>
                    <div class="message">
                        <p>{message.replace(chr(10), '<br>')}</p>
                    </div>
                    <p>Hi {name},</p>
                    <p>This is an automated reminder from your Study Planner.</p>
                    <div class="footer">
                        <p>You're receiving this because you have reminders enabled.</p>
                        <p>Visit your dashboard to manage your schedule.</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_body = f"""
Study Planner Reminder
{title}

{message}

Hi {name},

This is an automated reminder from your Study Planner.

Visit your dashboard to manage your schedule.
        """
        
        part1 = MIMEText(text_body, 'plain')
        part2 = MIMEText(html_body, 'html')
        
        msg.attach(part1)
        msg.attach(part2)
        
        # Send email
        smtp_host = getattr(settings, 'smtp_host', '')
        smtp_port = getattr(settings, 'smtp_port', 587)
        smtp_user = getattr(settings, 'smtp_user', '')
        smtp_password = getattr(settings, 'smtp_password', '')
        smtp_use_tls = getattr(settings, 'smtp_use_tls', True)
        
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            if smtp_use_tls:
                server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        
        print(f"[+] Email notification sent to {email}")
    
    async def get_user_notifications(
        self,
        user_id: str,
        limit: int = 20,
        unread_only: bool = False
    ) -> list:
        """Get notifications for a user."""
        notifications_col = get_notifications_collection()
        
        query = {"user_id": user_id}
        if unread_only:
            query["read"] = False
        
        notifications = []
        async for notif in notifications_col.find(query).sort([("created_at", -1)]).limit(limit):
            notifications.append({
                "id": str(notif["_id"]),
                "reminder_id": notif.get("reminder_id"),
                "title": notif["title"],
                "message": notif["message"],
                "type": notif["type"],
                "read": notif.get("read", False),
                "created_at": notif["created_at"].isoformat()
            })
        
        return notifications
    
    async def mark_notification_read(
        self,
        notification_id: str,
        user_id: str
    ) -> bool:
        """Mark a notification as read."""
        from bson import ObjectId
        
        notifications_col = get_notifications_collection()
        result = await notifications_col.update_one(
            {"_id": ObjectId(notification_id), "user_id": user_id},
            {"$set": {"read": True}}
        )
        
        return result.modified_count > 0
    
    async def mark_all_read(
        self,
        user_id: str
    ) -> int:
        """Mark all notifications as read for a user."""
        notifications_col = get_notifications_collection()
        result = await notifications_col.update_many(
            {"user_id": user_id, "read": False},
            {"$set": {"read": True}}
        )
        
        return result.modified_count


# Global instance
notification_service = NotificationService()
