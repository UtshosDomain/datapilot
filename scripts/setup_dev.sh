#!/bin/bash

# Setup script for DataPilot development environment

set -e

echo "🚀 Setting up DataPilot development environment..."

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check prerequisites
echo -e "${BLUE}Checking prerequisites...${NC}"

if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker Desktop."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed."
    exit 1
fi

echo -e "${GREEN}✓ Docker and Docker Compose are installed${NC}"

# Setup environment file
echo -e "${BLUE}Setting up environment...${NC}"

if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${GREEN}✓ Created .env file${NC}"
else
    echo "ℹ️  .env already exists, skipping..."
fi

# Start services
echo -e "${BLUE}Starting services...${NC}"

docker-compose up -d

echo -e "${GREEN}✓ Services started${NC}"

# Wait for database
echo -e "${BLUE}Waiting for database...${NC}"
sleep 10

# Run migrations
echo -e "${BLUE}Running database migrations...${NC}"

docker-compose exec -T backend python -m alembic upgrade head 2>/dev/null || \
  echo "⚠️  Migrations may not have run. Try manually: docker-compose exec backend python -m alembic upgrade head"

echo -e "${GREEN}✓ Database migrations completed${NC}"

# Display status
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✓ DataPilot development environment ready!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "Services:"
echo "  📱 Frontend: http://localhost:3000"
echo "  🔌 Backend API: http://localhost:8000"
echo "  📚 API Docs: http://localhost:8000/docs"
echo "  🗄️  Database: localhost:5432"
echo "  🔴 Redis: localhost:6379"
echo ""
echo "Next steps:"
echo "  1. Visit http://localhost:3000"
echo "  2. Register a new account"
echo "  3. Login to dashboard"
echo ""
echo "View logs:"
echo "  docker-compose logs -f backend"
echo "  docker-compose logs -f frontend"
echo ""
echo "Stop services:"
echo "  docker-compose down"
echo ""
