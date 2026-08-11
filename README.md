# DataPilot

**Your AI Data Analyst**

A production-grade AI-powered data analytics platform that enables users to upload datasets and ask natural-language questions, receiving accurate, validated analytical insights without needing to write SQL or Python.

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- Node.js 18+ (for frontend development)

### Local Development

1. **Clone and Setup**
```bash
cd datapilot
cp .env.example .env
# Edit .env with your API keys
```

2. **Start Services**
```bash
docker-compose up -d
```

3. **Run Migrations**
```bash
docker-compose exec backend python -m alembic upgrade head
```

4. **Access Application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

5. **Stop Services**
```bash
docker-compose down
```

## Development Structure

```
datapilot/
├── frontend/          (Next.js)
├── backend/           (FastAPI)
├── docker/            (Docker configurations)
├── docs/              (Documentation)
└── scripts/           (Utility scripts)
```

## Phase 1 Deliverables

- ✓ Docker Compose environment
- ✓ PostgreSQL with schema and migrations
- ✓ FastAPI scaffold with health checks
- ✓ User authentication (register, login, logout)
- ✓ Next.js frontend scaffold
- ✓ Basic navigation and dashboard

## Documentation

- [Technical Design Document](../TECHNICAL_DESIGN_DOCUMENT.md)
- [Development Guide](./docs/DEVELOPMENT.md)
- [API Documentation](./docs/API.md)
- [Architecture](./docs/ARCHITECTURE.md)

## Tech Stack

- **Frontend**: Next.js 14, TypeScript, Tailwind CSS
- **Backend**: FastAPI, Python 3.11, PostgreSQL
- **Data**: DuckDB, Pandas, NumPy
- **LLM**: OpenAI API, Claude (Anthropic)
- **Deployment**: Docker, Docker Compose

## Next Steps (Phase 2+)

- Dataset upload and storage
- Dataset profiling
- SQL Agent implementation
- Python Agent and sandbox
- Visualization generation
- Analysis planning and validation

## License

MIT

## Contributing

See CONTRIBUTING.md for contribution guidelines.
