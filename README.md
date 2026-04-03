# Study Planner with Reminder Agent

An AI-powered study planning assistant that helps students manage their academic schedule effectively.

## Features

- **Intelligent Scheduling**: AI-powered Scheduler Agent generates optimized study timetables based on:
  - Subject priorities
  - Upcoming exam dates
  - Preferred study hours
  - Available time slots

- **Adaptive Reminders**: Context-aware Reminder Agent provides:
  - Timely notifications before sessions
  - Deadline alerts as exams approach
  - Motivational nudges when compliance drops
  - Automatic rescheduling of missed sessions

- **Compliance Tracking**: Monitor your study habits with:
  - Weekly compliance rates
  - Study streaks
  - Hours studied per subject
  - Missed session tracking

## Tech Stack

- **Backend**: FastAPI + Python 3.10+
- **Database**: MongoDB (async with PyMongo)
- **AI Agents**: Google Agent Development Kit (ADK)
- **Frontend**: Vanilla JS with modern CSS

## Quick Start

### Prerequisites

- Python 3.10+
- MongoDB running locally
- Google AI API key

### Installation

1. Clone and navigate to the project:
```bash
cd smart-study-planner
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp env.template .env
# Edit .env with your settings
```

5. Seed sample data:
```bash
python seed_data.py
```

6. Run the application:
```bash
python runner.py
```

7. Open http://localhost:8000 in your browser

### Test Credentials

- Email: `student@example.com'
- Password: `password123`

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get token
- `GET /api/auth/me` - Get current user

### Subjects
- `GET /api/subjects` - List all subjects
- `POST /api/subjects` - Create subject
- `PATCH /api/subjects/{id}` - Update subject
- `DELETE /api/subjects/{id}` - Delete subject

### Schedules
- `POST /api/schedules/generate` - Generate schedule with AI
- `GET /api/schedules/current` - Get current week's schedule
- `GET /api/schedules` - List recent schedules

### Sessions
- `GET /api/sessions` - List sessions
- `GET /api/sessions/upcoming` - Get upcoming sessions
- `POST /api/sessions/{id}/complete` - Mark complete
- `POST /api/sessions/{id}/missed` - Mark missed

### Reminders
- `GET /api/reminders/upcoming` - Get pending reminders
- `POST /api/reminders/generate` - Generate with AI
- `POST /api/reminders/reschedule` - Reschedule missed sessions

### Metrics
- `GET /api/metrics/compliance` - Get compliance stats
- `GET /api/metrics/weekly` - Get weekly breakdown
- `GET /api/metrics/summary` - Get dashboard summary

### Chat
- `POST /api/chat` - Chat with AI agents

## Agents

### Scheduler Agent
Generates optimized study schedules by:
1. Analyzing subject priorities and exam dates
2. Checking user's compliance patterns
3. Distributing study time appropriately
4. Spacing sessions for better retention

### Reminder Agent
Keeps students on track by:
1. Creating timely reminders for sessions
2. Alerting about approaching deadlines
3. Providing motivation when needed
4. Automatically rescheduling missed sessions

## Project Structure

```
smart-study-planner/
├── app/
│   ├── main.py           # FastAPI application
│   ├── config.py         # Settings
│   ├── database.py       # MongoDB connection
│   ├── models.py         # Pydantic schemas
│   └── routes/           # API endpoints
├── agents/
│   ├── scheduler_agent.py # Schedule generation
│   ├── reminder_agent.py  # Reminders & rescheduling
│   └── tools.py          # Shared agent tools
├── static/               # Frontend files
├── runner.py             # Entry point
├── seed_data.py          # Sample data
└── requirements.txt
```

## License

MIT
