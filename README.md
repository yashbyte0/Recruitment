# Candidate Deployment System

A smart army candidate deployment management system that recommends optimal candidate postings based on experience, rank, age, medical fitness, posting history, and course requirements.

## Features

- **Candidate Management**: Add, edit, search, and bulk import candidates
- **Course Tracking**: Manage courses and track candidate completions
- **Smart Recommendations**: AI-powered candidate matching based on validation rules
- **Deployment Requests**: Create and manage posting requests with candidate suggestions
- **Posting History**: Track complete deployment history for each candidate

## Tech Stack

| Component | Technology | Port |
|-----------|------------|------|
| Frontend | Next.js 14 | 3003 |
| Backend | FastAPI (Python 3.11) | 8002 |
| Database | PostgreSQL 15 | 5432 (existing) |

## Prerequisites

- Docker and Docker Compose installed
- PostgreSQL 15 running on port 5432
- Python 3.11+ (for local development)
- Node.js 20+ (for local development)

## Quick Start

### 1. Create Database

```bash
# Create the database in existing PostgreSQL
createdb -h localhost -p 5432 -U postgres candidate_deployment

# Or using psql
psql -h localhost -p 5432 -U postgres -c "CREATE DATABASE candidate_deployment;"
```

### 2. Environment Variables

Create `.env` file in `backend/` directory:

```env
DATABASE_URL=postgresql+asyncpg://postgres:yourpassword@localhost:5432/candidate_deployment
CORS_ORIGINS=http://localhost:3003
```

### 3. Start Services with Docker

```bash
# From project root
cd /home/sttl/project/candidate_deployment
docker-compose up -d
```

### 4. Access the Application

- Frontend: http://localhost:3003
- Backend API: http://localhost:8002
- API Documentation: http://localhost:8002/docs

## Development Setup

### Backend (Local)

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

### Frontend (Local)

```bash
cd frontend
npm install
npm run dev
```

## Database Schema

The system uses 6 main tables:

- **candidates**: Soldier information (name, rank, age, experience, medical fitness)
- **courses**: Reference data for training courses
- **course_completions**: Junction table tracking courses completed by candidates
- **postings**: Deployment history for each candidate
- **deployment_requests**: New posting requests with requirements
- **deployment_recommendations**: AI-generated candidate matches with scores

Tables are auto-created on first startup.

## Validation Rules

Candidates are scored based on priority:

1. **Experience (30%)**: Match with post requirements
2. **Rank (25%)**: Appropriate rank for position
3. **Age (15%)**: Older candidates → peace/low altitude
4. **Medical Fitness (15%)**: Must meet field requirements
5. **Posting History (10%)**: Avoid same location 3+ times
6. **Courses (5%)**: Required course completions

### Field Requirements Matrix

| Field Type | Physical Requirement | Age Preference |
|------------|---------------------|----------------|
| HIGH_ALTITUDE | HIGH | < 40 years preferred |
| ON_FIELD | MEDIUM-HIGH | < 50 years preferred |
| PEACE | LOW-MEDIUM | Older candidates allowed |

## API Endpoints

### Candidates
- `GET /api/candidates` - List all candidates
- `POST /api/candidates` - Create new candidate
- `POST /api/candidates/bulk-import` - Import from file

### Deployments
- `GET /api/deployment-requests` - List all requests
- `POST /api/deployment-requests` - Create new request
- `POST /api/recommendations/generate/{id}` - Get AI recommendations

See `/docs` for full API documentation.

## Project Structure

```
candidate_deployment/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app entry
│       ├── models/              # SQLAlchemy models
│       ├── schemas/             # Pydantic schemas
│       ├── crud/                # Database operations
│       ├── api/                 # API endpoints
│       └── services/            # Recommendation engine
├── frontend/
│   └── src/
│       ├── app/                 # Next.js pages
│       ├── components/          # React components
│       └── lib/                 # API client
└── docker-compose.yml
```

## License

MIT
