# 7. Testing and Implementation

## 7.1 Testing Strategy

The testing approach covers unit tests, integration tests, and end-to-end validation:

### Test Categories

| Category | Scope | Tools |
|----------|-------|-------|
| Unit Tests | Individual tools, services | pytest, pytest-asyncio |
| Integration Tests | API endpoints, database | pytest, httpx |
| End-to-End Tests | Full user workflows | Manual/Browser |
| Agent Tests | Tool invocation, response quality | Manual evaluation |

## 7.2 Unit Testing

### Tool Function Testing

| Test Case | Input | Expected Output |
|-----------|-------|-----------------|
| get_user_subjects | Valid user_id | Subject list with priorities |
| create_study_session | Subject, time | Session document |
| move_session | session_id, new_time | Updated session |
| calculate_compliance | User sessions | Percentage 0-100 |

### Pattern Service Testing

| Test Case | Verification |
|-----------|--------------|
| Hourly productivity | Rates calculated per hour |
| Day-of-week patterns | Weekday vs weekend differences |
| Optimal time ranking | High productivity hours first |
| Insufficient data handling | Graceful fallback |

### Validation Testing

| Function | Valid Input | Invalid Input |
|----------|-------------|---------------|
| Priority enum | "high" | "urgent" |
| Date parsing | "2026-01-15" | "next week" without context |
| Duration | 60 | -30, 500 |

## 7.3 Integration Testing

### API Endpoint Tests

```python
async def test_generate_schedule():
    response = await client.post(
        "/api/schedules/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={"preferences": {}}
    )
    assert response.status_code == 200
    assert "schedule_id" in response.json()
```

### Database Integration

| Test | Description |
|------|-------------|
| Subject CRUD | Create, read, update, delete subject |
| Session creation | Link session to schedule |
| Status updates | Complete/miss session transitions |
| Cascade behavior | Delete schedule affects sessions |

### Authentication Tests

| Test Case | Expected Behavior |
|-----------|-------------------|
| Valid login | Returns JWT token |
| Invalid password | 401 Unauthorized |
| Expired token | 401 Unauthorized |
| Missing token | 401 on protected routes |

## 7.4 End-to-End Test Scenarios

### Scenario 1: Schedule Generation

| Step | Action | Verification |
|------|--------|--------------|
| 1 | Login with test credentials | Token received |
| 2 | Navigate to dashboard | Subjects displayed |
| 3 | Click "Generate Schedule" | Loading indicator |
| 4 | Wait for completion | Schedule displayed |
| 5 | Verify sessions | Sessions match subjects |

### Scenario 2: Natural Language Modification

| Step | Action | Verification |
|------|--------|--------------|
| 1 | Open chat interface | Input visible |
| 2 | Type "Move calculus to 3pm tomorrow" | Message sent |
| 3 | Wait for response | Confirmation shown |
| 4 | Check schedule | Session moved |

### Scenario 3: Missed Session Flow

| Step | Action | Verification |
|------|--------|--------------|
| 1 | Let session time pass | Status becomes "missed" |
| 2 | Open reminders panel | Reschedule option shown |
| 3 | Click reschedule | New time assigned |
| 4 | Check schedule | Session at new time |

## 7.5 Test Data

### Sample User

```python
{
    "email": "student@example.com",
    "password": "password123",
    "name": "Test Student"
}
```

### Sample Subjects

```python
[
    {"name": "Calculus", "priority": "high", "exam_date": "2026-02-01"},
    {"name": "Physics", "priority": "high", "exam_date": "2026-01-25"},
    {"name": "History", "priority": "medium", "exam_date": "2026-02-10"}
]
```

### Sample Chat Commands

| Command | Expected Agent | Expected Tool |
|---------|----------------|---------------|
| "Generate my schedule for this week" | Scheduler | create_schedule |
| "What sessions do I have tomorrow?" | Scheduler | get_sessions_for_date |
| "Move physics to Friday at 2pm" | Scheduler | move_session |
| "Generate reminders for my sessions" | Reminder | create_reminder |

## 7.6 Implementation Checklist

### Pre-Deployment

| Task | Status |
|------|--------|
| MongoDB connection configured | Required |
| Google API key validated | Required |
| JWT secret set | Required |
| Test user seeded | Optional |
| Sample data loaded | Optional |

### Deployment Steps

1. **Clone Repository**
   ```bash
   cd smart-study-planner
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment**
   ```bash
   cp env.template .env
   # Edit .env with actual values
   ```

5. **Seed Sample Data**
   ```bash
   python seed_data.py
   ```

6. **Run Application**
   ```bash
   python runner.py
   ```

## 7.7 Production Configuration

### Environment Settings

| Variable | Development | Production |
|----------|-------------|------------|
| DEBUG | True | False |
| HOST | 127.0.0.1 | 0.0.0.0 |
| JWT_EXPIRATION_HOURS | 24 | 168 |
| MONGODB_URI | localhost | MongoDB Atlas |

### Uvicorn Configuration

```python
uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8000,
    workers=4,
    access_log=True,
    log_level="info"
)
```

## 7.8 Monitoring and Logging

### Health Check

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy", "app": "Smart Study Planner"}
```

### Logging Configuration

| Logger | Level | Output |
|--------|-------|--------|
| agents | DEBUG | Tool invocations |
| app.routes | INFO | Request handling |
| app.services | DEBUG | Business logic |
| uvicorn | INFO | HTTP access logs |

### Key Metrics

| Metric | Purpose |
|--------|---------|
| Schedule generations/day | Usage tracking |
| Session completion rate | Feature effectiveness |
| Chat messages/user | Engagement measurement |
| Agent response time | Performance monitoring |
