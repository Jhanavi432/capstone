#!/bin/bash
# Quick start script for ClaimFlow AI

set -e

echo "🚀 ClaimFlow AI Quick Start"
echo ""

# Check .env
if [ ! -f .env ]; then
    echo "📝 Creating .env from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your ANTHROPIC_API_KEY"
    echo "   Then run: ./run.sh again"
    exit 1
fi

# Check ANTHROPIC_API_KEY
if ! grep -q "ANTHROPIC_API_KEY=sk-" .env; then
    echo "❌ ANTHROPIC_API_KEY not set in .env"
    exit 1
fi

echo "✅ Configuration ready"
echo ""

# Option 1: Docker (recommended)
if command -v docker-compose &> /dev/null; then
    echo "🐳 Starting with Docker Compose..."
    cd infra/docker
    docker-compose up --build
else
    echo "⚠️  Docker not found. Starting with local Python..."
    echo ""

    # Install deps
    if [ ! -d ".venv" ]; then
        echo "📦 Installing dependencies..."
        pip install -r requirements.txt
    fi

    echo ""
    echo "ℹ️  You need Postgres running. Options:"
    echo "   1. Docker: docker run -e POSTGRES_PASSWORD=claimflow -p 5432:5432 postgres:15"
    echo "   2. Local: brew install postgresql && brew services start postgresql"
    echo ""
    echo "Starting FastAPI backend..."
    python -m uvicorn app.main:app --reload
fi
