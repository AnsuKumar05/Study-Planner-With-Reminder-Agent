"""MongoDB database connection and collections."""

from motor.motor_asyncio import AsyncIOMotorClient
from motor.motor_asyncio import AsyncIOMotorDatabase
from motor.motor_asyncio import AsyncIOMotorCollection

from app.config import get_settings

settings = get_settings()

# Global client instance
_client: AsyncIOMotorClient = None
_db: AsyncIOMotorDatabase = None


async def connect_to_mongodb():
    """Connect to MongoDB."""
    global _client, _db
    import logging
    logger = logging.getLogger(__name__)
    _client = AsyncIOMotorClient(settings.mongodb_uri)
    _db = _client[settings.mongodb_database]

    # Test connection
    try:
        await _client.admin.command("ping")
        logger.info("Connected to MongoDB")
        await create_indexes()
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")

async def create_indexes():
    """Create optimal database indexes for performance."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info("Creating database indexes for performance optimization...")
    await _db["users"].create_index("email", unique=True)
    await _db["sessions"].create_index([("user_id", 1), ("start_time", 1)])
    await _db["schedules"].create_index("user_id")
    await _db["reminders"].create_index([("user_id", 1), ("scheduled_time", 1)])
    await _db["reminders"].create_index("status")
    await _db["subjects"].create_index("user_id")
    logger.info("Database indexes created successfully.")



async def close_mongodb_connection():
    """Close MongoDB connection."""
    global _client
    if _client:
        _client.close()  # ❗ motor close is NOT async


def get_database() -> AsyncIOMotorDatabase:
    return _db


# Collection accessors
def get_users_collection() -> AsyncIOMotorCollection:
    return _db["users"]


def get_subjects_collection() -> AsyncIOMotorCollection:
    return _db["subjects"]


def get_schedules_collection() -> AsyncIOMotorCollection:
    return _db["schedules"]


def get_sessions_collection() -> AsyncIOMotorCollection:
    return _db["sessions"]


def get_reminders_collection() -> AsyncIOMotorCollection:
    return _db["reminders"]


def get_metrics_collection() -> AsyncIOMotorCollection:
    return _db["metrics"]


def get_notifications_collection() -> AsyncIOMotorCollection:
    return _db["notifications"]


def get_topics_collection() -> AsyncIOMotorCollection:
    return _db["topics"]


def get_practice_results_collection() -> AsyncIOMotorCollection:
    return _db["practice_results"]


def get_user_patterns_collection() -> AsyncIOMotorCollection:
    return _db["user_patterns"]