# DataPilot Development Guide

## Overview

DataPilot is a full-stack application with:
- **Backend**: FastAPI (Python) running on port 8000
- **Frontend**: Next.js (TypeScript) running on port 3000
- **Database**: PostgreSQL running on port 5432
- **Cache**: Redis running on port 6379

## Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local backend development)
- Node.js 18+ (for local frontend development)

## Quick Start with Docker

### 1. Setup Environment

```bash
cd datapilot
cp .env.example .env
```

Edit `.env` and add your API keys:
```
OPENAI_API_KEY=sk_your_key_here
ANTHROPIC_API_KEY=sk_your_key_here
```

### 2. Start Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL (port 5432)
- Redis (port 6379)
- FastAPI Backend (port 8000)
- Next.js Frontend (port 3000)

### 3. Access Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### 4. Verify Setup

```bash
# Check all services
docker-compose ps

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend
```

## Local Development (Without Docker)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python -m alembic upgrade head

# Start development server
uvicorn app.main:app --reload
```

Backend will be available at http://localhost:8000

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend will be available at http://localhost:3000

## Database Migrations

### Create a New Migration

```bash
docker-compose exec backend python -m alembic revision --autogenerate -m "Add new table"
```

### Apply Migrations

```bash
docker-compose exec backend python -m alembic upgrade head
```

### Rollback Migrations

```bash
docker-compose exec backend python -m alembic downgrade -1
```

## Testing

### Backend Tests

```bash
cd backend

# Run all tests
pytest

# Run specific test file
pytest tests/test_auth.py

# Run with coverage
pytest --cov=app tests/
```

### Frontend Tests

```bash
cd frontend

# Run tests
npm test
```

## Code Quality

### Backend

```bash
cd backend

# Format code
black app/

# Lint
flake8 app/

# Type checking
mypy app/
```

### Frontend

```bash
cd frontend

# Format code
npm run format

# Lint
npm run lint
```

## API Development

All API endpoints are documented at: http://localhost:8000/docs

### Key Endpoints (Phase 1)

**Authentication:**
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login user
- `POST /api/v1/auth/logout` - Logout user

**Health:**
- `GET /health` - Application health check
- `GET /health/db` - Database health check

## Debugging

### View Backend Logs

```bash
docker-compose logs -f backend
```

### View Frontend Logs

```bash
docker-compose logs -f frontend
```

### Database Connection

```bash
docker-compose exec postgres psql -U datapilot -d datapilot
```

### Redis Connection

```bash
docker-compose exec redis redis-cli
```

## Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (careful - deletes data!)
docker-compose down -v
```

## Environment Variables

See `.env.example` for all available configuration options.

Key variables:
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `JWT_SECRET_KEY` - JWT signing key (change in production!)
- `OPENAI_API_KEY` - OpenAI API key
- `ANTHROPIC_API_KEY` - Anthropic API key

## Common Issues

### Port Already in Use

If a port is already in use, change it in `docker-compose.yml`:
```yaml
ports:
  - "3001:3000"  # Changed from 3000
```

### Database Connection Error

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View logs
docker-compose logs postgres
```

### Migration Errors

```bash
# Reset migrations (development only!)
docker-compose exec backend python -m alembic stamp head
docker-compose exec backend python -m alembic upgrade head
```

### Node Modules Issues

```bash
# Reinstall from scratch
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run dev
```

## Next Steps

- See Phase 2 plan in TECHNICAL_DESIGN_DOCUMENT.md
- Implement dataset upload service
- Add dataset profiling pipeline
- Build SQL Agent
