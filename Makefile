.PHONY: help install docker-up docker-down docker-logs api dashboard test clean

help:
	@echo "ClaimFlow AI - Make Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install      Install dependencies"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up    Start all services (postgres, api, dashboard)"
	@echo "  make docker-down  Stop all services"
	@echo "  make docker-logs  View logs from all services"
	@echo ""
	@echo "Local Development:"
	@echo "  make api          Run FastAPI backend (requires postgres running)"
	@echo "  make dashboard    Run Streamlit dashboard"
	@echo ""
	@echo "Testing:"
	@echo "  make test         Run unit tests"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean        Remove __pycache__, .venv, logs/"

install:
	pip install -r requirements.txt

docker-up:
	cd infra/docker && docker-compose up --build

docker-down:
	cd infra/docker && docker-compose down

docker-logs:
	cd infra/docker && docker-compose logs -f

api:
	@test -f .env || (echo "Missing .env file. Run: cp .env.example .env" && exit 1)
	python -m uvicorn app.main:app --reload

dashboard:
	@test -f .env || (echo "Missing .env file. Run: cp .env.example .env" && exit 1)
	streamlit run dashboard/streamlit_app.py

test:
	pytest tests/ -v

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .venv/ venv/
	rm -rf logs/ chroma_db/
	echo "✓ Cleaned"
