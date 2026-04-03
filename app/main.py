"""
Study Planner with Reminder Agent - Main Application

An AI-powered study planning system with two core agents:
- Scheduler Agent: Generates optimized study timetables
- Reminder Agent: Provides context-aware reminders and rescheduling
"""
import os
import asyncio
import nest_asyncio
import warnings
from contextlib import asynccontextmanager
import sniffio
# Patch sniffio to properly detect the event loop backend alongside nest_asyncio in Python 3.14
sniffio.current_async_library = lambda: "asyncio"

from fastapi import FastAPI, Request
from fastapi.responses import Response, JSONResponse
import logging
import mimetypes

from app.config import get_settings
from app.database import connect_to_mongodb, close_mongodb_connection
from app.routes import auth, subjects, schedules, sessions, reminders, metrics, chat, notifications, analytics
from app.services.reminder_service import reminder_service
from app.services.pattern_service import pattern_service

# Removed global nest_asyncio.apply() to fix anyio.NoEventLoopError in Python 3.14

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Suppress warnings about unretrieved task exceptions from google-genai cleanup
warnings.filterwarnings('ignore', message='.*coroutine.*was never awaited')
warnings.filterwarnings('ignore', message='.*Task exception was never retrieved.*')

settings = get_settings()

# Configure Google AI API key for ADK agents
# This must be set before agents are imported/used
if settings.google_api_key:
    os.environ.setdefault("GOOGLE_API_KEY", settings.google_api_key)
    os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "False")
else:
    # Check if it's set in environment directly
    if not os.environ.get("GOOGLE_API_KEY"):
        print("[!] WARNING: GOOGLE_API_KEY not set. Agents will not work without it.")
        print("[!] Set GOOGLE_API_KEY in .env file or environment variables.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("[*] Starting Study Planner with Reminder Agent...")
    
    # Set up exception handler for background tasks
    loop = asyncio.get_event_loop()
    old_exception_handler = loop.get_exception_handler()
    
    # Removed nest_asyncio to prevent Python 3.14 / anyio.NoEventLoopError conflicts
    def exception_handler(loop, context):
        # Suppress harmless cleanup errors from google-genai
        exception = context.get('exception')
        if isinstance(exception, AttributeError) and '_async_httpx_client' in str(exception):
            return  # Suppress this specific error
        # Call original handler for other exceptions
        if old_exception_handler:
            old_exception_handler(loop, context)
        else:
            loop.default_exception_handler(context)
    
    loop.set_exception_handler(exception_handler)
    
    await connect_to_mongodb()
    logger.info("[+] MongoDB connected")
    
    # Verify API key is configured
    if settings.google_api_key or os.environ.get("GOOGLE_API_KEY"):
        logger.info("[+] Google API key configured")
    else:
        logger.warning("[!] WARNING: Google API key not configured - agents will fail!")
    
    logger.info("[+] Scheduler, Reminder, and Tutor agents ready")
    
    # Start background services
    await asyncio.create_task(reminder_service.start())
    await asyncio.create_task(pattern_service.start())
    
    yield
    
    # Shutdown
    logger.info("[*] Shutting down...")
    await asyncio.create_task(reminder_service.stop())
    await asyncio.create_task(pattern_service.stop())
    await asyncio.create_task(close_mongodb_connection())
    logger.info("[*] Goodbye!")


app = FastAPI(
    title="Study Planner with Reminder Agent",
    description="""
    An AI-powered study planning assistant that helps students manage their academic schedule.
    
    ## Features
    
    - **Intelligent Scheduling**: AI generates optimized study timetables based on subjects, priorities, and exam dates
    - **Adaptive Reminders**: Context-aware notifications at optimal times
    - **Automatic Rescheduling**: Missed sessions are automatically rescheduled
    - **Compliance Tracking**: Monitor your study habits and improve over time
    
    ## Agents
    
    - **Scheduler Agent**: Analyzes your academic profile and creates balanced study plans
    - **Reminder Agent**: Keeps you on track with smart reminders and handles rescheduling
    """,
    version="1.0.0",
    lifespan=lifespan,
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler to return 500 JSON response predictably."""
    logger.exception(f"Full Crash Caught Event: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "status": 500}
    )


# Serve static files natively to bypass anyio backend
@app.get("/static/{filepath:path}")
def get_static(filepath: str):
    from fastapi import HTTPException
    import os
    target = os.path.join("static", filepath)
    if not os.path.isfile(target):
        raise HTTPException(status_code=404, detail="File not found")
    
    with open(target, "rb") as f:
        content = f.read()
    
    mime_type, _ = mimetypes.guess_type(filepath)
    return Response(content=content, media_type=mime_type or "application/octet-stream")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(subjects.router, prefix="/api/subjects", tags=["Subjects"])
app.include_router(schedules.router, prefix="/api/schedules", tags=["Schedules"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["Sessions"])
app.include_router(reminders.router, prefix="/api/reminders", tags=["Reminders"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["Metrics"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])


@app.get("/")
def root():
    """Serve the main dashboard."""
    with open("static/index.html", "rb") as f:
        return Response(content=f.read(), media_type="text/html")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "app": settings.app_name}
