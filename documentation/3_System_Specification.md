# 3. System Specification

## 3.1 Hardware Requirements

### Development Environment

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Processor | Dual-core 2.0 GHz | Quad-core 3.0 GHz |
| RAM | 4 GB | 8 GB |
| Storage | 500 MB available | 2 GB available |
| Network | Broadband internet | Stable broadband connection |

### Production Server

| Component | Specification |
|-----------|---------------|
| Processor | 4+ cores |
| RAM | 8 GB minimum |
| Storage | SSD with 20 GB available |
| Network | 100 Mbps minimum bandwidth |

## 3.2 Software Requirements

### Runtime Environment

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.10+ | Application runtime |
| MongoDB | 6.0+ | Document storage |
| pip | Latest | Package management |

### Operating System Compatibility

| OS | Support Level |
|----|---------------|
| Windows 10/11 | Full support |
| Ubuntu 20.04+ | Full support |
| macOS 12+ | Full support |
| Docker | Container deployment supported |

## 3.3 Python Dependencies

### Core Framework

| Package | Version | Function |
|---------|---------|----------|
| fastapi | >=0.115.0 | Web framework |
| uvicorn[standard] | >=0.32.0 | ASGI server |
| python-multipart | >=0.0.17 | Form handling |
| pydantic | >=2.10.0 | Data validation |
| pydantic-settings | >=2.6.0 | Configuration |

### Database Layer

| Package | Version | Function |
|---------|---------|----------|
| pymongo | >=4.8.0 | MongoDB driver |
| motor | >=3.5.0 | Async MongoDB driver |

### Authentication

| Package | Version | Function |
|---------|---------|----------|
| python-jose[cryptography] | >=3.3.0 | JWT handling |
| passlib[bcrypt] | >=1.7.4 | Password hashing |

### AI Integration

| Package | Version | Function |
|---------|---------|----------|
| google-adk | >=1.0.0 | Agent Development Kit |
| google-genai | >=1.0.0 | Gemini API client |

### Utilities

| Package | Version | Function |
|---------|---------|----------|
| python-dotenv | >=1.0.1 | Environment loading |

## 3.4 External Services

### Google AI Platform

| Requirement | Details |
|-------------|---------|
| API Key | Google AI API key with Gemini access |
| Model | Configurable (default: gemini-2.0-flash) |
| Rate Limits | Subject to Google API quotas |
| Network | HTTPS access to Google AI endpoints |

### MongoDB

| Requirement | Details |
|-------------|---------|
| Instance | Local or cloud (MongoDB Atlas) |
| Authentication | Username/password |
| Database | study_planner (default) |
| Replica Set | Optional for production |

## 3.5 Browser Requirements

### Client-Side Compatibility

| Browser | Minimum Version |
|---------|-----------------|
| Google Chrome | 90+ |
| Mozilla Firefox | 88+ |
| Microsoft Edge | 90+ |
| Safari | 14+ |

### Required Features

- JavaScript enabled
- Local Storage for token persistence
- Fetch API support
- CSS Grid/Flexbox support

## 3.6 Network Configuration

### Port Requirements

| Port | Protocol | Service |
|------|----------|---------|
| 8000 | HTTP | FastAPI application (default) |
| 27017 | TCP | MongoDB |

### Firewall Rules

For production deployment:
- Allow inbound HTTP/HTTPS traffic
- Allow outbound HTTPS to Google AI endpoints
- Restrict MongoDB port to internal network

## 3.7 Environment Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| MONGODB_URI | MongoDB connection string | `mongodb://user:pass@localhost:27017/` |
| MONGODB_DATABASE | Database name | `study_planner` |
| GOOGLE_API_KEY | Google AI API key | `AIza...` |
| JWT_SECRET_KEY | Token signing secret | Random 32+ character string |

### Optional Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| HOST | 0.0.0.0 | Server bind address |
| PORT | 8000 | Server port |
| AGENT_MODEL | gemini-2.0-flash | AI model for agents |
| JWT_EXPIRATION_HOURS | 24 | Token lifetime |

## 3.8 Database Sizing

### Estimated Storage

| Collection | Records/Year | Size per Doc | Total |
|------------|--------------|--------------|-------|
| users | 1,000 | ~1 KB | ~1 MB |
| subjects | 5,000 | ~0.5 KB | ~2.5 MB |
| schedules | 50,000 | ~0.5 KB | ~25 MB |
| sessions | 500,000 | ~1 KB | ~500 MB |
| reminders | 1,000,000 | ~0.5 KB | ~500 MB |

Total estimated database size: ~1 GB for 1,000 active users over one academic year.
