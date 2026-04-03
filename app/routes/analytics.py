"""Analytics routes for exam readiness, weak areas, and study trends."""
from datetime import datetime, timedelta, timezone
from typing import List, Optional
import traceback
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.routes.auth import get_current_user
from app.database import get_subjects_collection, get_sessions_collection

router = APIRouter()


# ============== Response Models ==============

class ReadinessFactor(BaseModel):
    score: float
    details: dict


class SubjectReadiness(BaseModel):
    subject_id: str
    subject_name: str
    readiness_score: float
    readiness_level: str
    days_until_exam: Optional[int]
    recommendations: List[str]


class WeakArea(BaseModel):
    subject_id: str
    subject_name: str
    priority: str
    issues: List[str]
    severity: int


class DailyStats(BaseModel):
    date: str
    hours_studied: float
    sessions_completed: int
    sessions_missed: int
    subjects: List[str]


class TrendSummary(BaseModel):
    total_hours: float
    avg_daily_hours: float
    total_completed: int
    total_missed: int
    completion_rate: float
    trend: str


# ============== Endpoints ==============

@router.get("/readiness")
async def get_exam_readiness(user: dict = Depends(get_current_user)):
    """
    Get exam readiness scores for all subjects with upcoming exams.
    """
    try:
        from agents.tools import calculate_exam_readiness
        
        subjects_col = get_subjects_collection()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        readiness_data = []
        
        subjects = await subjects_col.find({"user_id": user["id"]}).to_list(length=100)
        for subject in subjects:
            subject_id = str(subject["_id"])
            result = await calculate_exam_readiness(user["id"], subject_id)
            
            if result and "error" not in result:
                days_until = None
                if subject.get("exam_date"):
                    days_until = (subject["exam_date"] - now).days
                    if days_until < 0:
                        days_until = None  # Exam passed
                
                readiness_data.append({
                    "subject_id": subject_id,
                    "subject_name": subject["name"],
                    "readiness_score": result.get("readiness_score", 0),
                    "readiness_level": result.get("readiness_level", "Unknown"),
                    "days_until_exam": days_until,
                    "factors": result.get("factors", {}),
                    "recommendations": result.get("recommendations", [])
                })
        
        # Sort by readiness (lowest first - most attention needed)
        readiness_data.sort(key=lambda x: x["readiness_score"])
        
        # Calculate overall readiness
        if readiness_data:
            avg_readiness = sum(r["readiness_score"] for r in readiness_data) / len(readiness_data)
        else:
            avg_readiness = 0
            
        return {
            "subjects": readiness_data,
            "overall_readiness": round(avg_readiness, 1),
            "subjects_needing_attention": [r for r in readiness_data if r["readiness_score"] < 50]
        }
    except Exception as e:
        logging.error(traceback.format_exc())
        return JSONResponse(status_code=500, content={"error": str(e), "status": 500, "traceback": traceback.format_exc()})


@router.get("/weak-areas")
async def get_weak_areas(user: dict = Depends(get_current_user)):
    """
    Identify subjects and topics that need more attention.
    """
    try:
        from agents.tools import identify_weak_areas
        result = await identify_weak_areas(user["id"])
        
        return {
            "weak_areas": result.get("weak_areas", []),
            "count": result.get("count", 0),
            "most_urgent": result.get("most_urgent"),
            "recommendations": result.get("recommendations", [])
        }
    except Exception as e:
        logging.error(traceback.format_exc())
        return JSONResponse(status_code=500, content={"error": str(e), "status": 500})


@router.get("/trends")
async def get_study_trends(
    days: int = 14,
    user: dict = Depends(get_current_user)
):
    """
    Get study trends over time.
    """
    try:
        from agents.tools import get_study_trends as get_trends
        
        if days < 1 or days > 90:
            raise HTTPException(status_code=400, detail="Days must be between 1 and 90")
        
        result = await get_trends(user["id"], days)
        
        return {
            "daily_data": result.get("daily_data", []),
            "summary": result.get("summary", {}),
            "trend": result.get("trend", "stable"),
            "period_days": result.get("period_days", days)
        }
    except Exception as e:
        logging.error(traceback.format_exc())
        return JSONResponse(status_code=500, content={"error": str(e), "status": 500})


@router.get("/recommendations")
async def get_study_recommendations(user: dict = Depends(get_current_user)):
    """
    Get AI-powered study recommendations based on current progress and upcoming exams.
    """
    try:
        from agents.tools import identify_weak_areas, get_upcoming_exams, get_study_trends
        
        # Gather data
        weak_areas = await identify_weak_areas(user["id"])
        upcoming_exams = await get_upcoming_exams(user["id"], 14)  # 2 weeks ahead
        trends = await get_study_trends(user["id"], 7)  # Last week
        
        recommendations = []
        priority_actions = []
        
        # Exam-based recommendations
        for exam in upcoming_exams.get("exams", []):
            days = exam["days_until"]
            subject = exam["subject_name"]
            
            if days <= 3:
                priority_actions.append({
                    "action": f"Intensive review for {subject}",
                    "reason": f"Exam in {days} days",
                    "priority": "critical"
                })
            elif days <= 7:
                recommendations.append({
                    "action": f"Increase {subject} study sessions",
                    "reason": f"Exam in {days} days",
                    "priority": "high"
                })
        
        # Weak area recommendations
        for area in weak_areas.get("weak_areas", [])[:3]:  # Top 3 weak areas
            if area["severity"] >= 3:
                recommendations.append({
                    "action": f"Focus more on {area['subject_name']}",
                    "reason": area["issues"][0] if area.get("issues") else "Needs improvement",
                    "priority": "medium"
                })
        
        # Trend-based recommendations
        trend = trends.get("trend", "stable")
        summary = trends.get("summary", {})
        
        if trend == "declining":
            recommendations.append({
                "action": "Increase daily study time",
                "reason": "Study hours declining compared to last week",
                "priority": "medium"
            })
        
        if summary.get("completion_rate", 100) < 70:
            recommendations.append({
                "action": "Improve session attendance",
                "reason": f"Only {summary.get('completion_rate', 0)}% of sessions completed",
                "priority": "high"
            })
        
        # What to study today
        today_focus = []
        if upcoming_exams.get("has_urgent"):
            today_focus = [e["subject_name"] for e in upcoming_exams.get("exams", [])[:2]]
        elif weak_areas.get("most_urgent"):
            today_focus = [weak_areas["most_urgent"]["subject_name"]]
        
        return {
            "priority_actions": priority_actions,
            "recommendations": recommendations,
            "today_focus": today_focus,
            "study_trend": trend,
            "weekly_hours": summary.get("total_hours", 0)
        }
    except Exception as e:
        logging.error(traceback.format_exc())
        return JSONResponse(status_code=500, content={"error": str(e), "status": 500})


@router.get("/summary")
async def get_analytics_summary(user: dict = Depends(get_current_user)):
    """
    Get a comprehensive analytics summary combining readiness, weak areas, and trends.
    """
    try:
        from agents.tools import calculate_exam_readiness, identify_weak_areas, get_study_trends
        subjects_col = get_subjects_collection()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        subjects = await subjects_col.find({"user_id": user["id"]}).to_list(length=100)
        readiness_data = []
        for subject in subjects:
            result = await calculate_exam_readiness(user["id"], str(subject["_id"]))
            if result and "error" not in result:
                readiness_data.append(result)
                
        avg_readiness = sum(r.get("readiness_score", 0) for r in readiness_data) / len(readiness_data) if readiness_data else 0
                
        weak_areas_result = await identify_weak_areas(user["id"])
        trends_result = await get_study_trends(user["id"], 7)
        
        return {
            "readiness": {
                "overall": round(avg_readiness, 1),
                "subjects_count": len(readiness_data),
                "needs_attention_count": len([r for r in readiness_data if r.get("readiness_score", 100) < 50])
            },
            "weak_areas": {
                "count": weak_areas_result.get("count", 0),
                "most_urgent": weak_areas_result.get("most_urgent", {}).get("subject_name") if weak_areas_result.get("most_urgent") else None
            },
            "trends": {
                "weekly_hours": trends_result.get("summary", {}).get("total_hours", 0),
                "completion_rate": trends_result.get("summary", {}).get("completion_rate", 0),
                "trend": trends_result.get("trend", "stable")
            },
            "recommendations": [],
            "today_focus": []
        }
    except Exception as e:
        logging.error(traceback.format_exc())
        return JSONResponse(status_code=500, content={"error": str(e), "status": 500})
