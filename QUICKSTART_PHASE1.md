# ClaimFlow AI: Phase 1 Implementation Quick Start

**Purpose**: Get Phase 1A (Auth + Queue + Observability) running in Week 1  
**Estimated Time**: 4-6 hours for experienced Python developers  
**Status**: Ready to implement

---

## Step 1: Project Structure Setup (30 min)

```bash
cd /home/labuser/Desktop/Persistent_Folder/AI-agent

# Create new directories
mkdir -p auth queue observability data_governance/rules resilience eval/datasets

# Create __init__.py files
touch auth/__init__.py
touch queue/__init__.py
touch observability/__init__.py
touch data_governance/__init__.py
touch resilience/__init__.py
touch eval/__init__.py
touch eval/datasets/__init__.py
```

---

## Step 2: Update Requirements (15 min)

**File**: `requirements.txt` (ADD to existing)

```txt
# Existing dependencies (keep them)
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
pydantic==2.4.2
pydantic-settings==2.0.3
anthropic==0.7.0
chromadb==0.4.10
mcp==0.8.0
streamlit==1.28.1
click==8.1.7

# NEW: Authentication & Secrets (Week 1)
pyjwt==2.8.1
python-multipart==0.0.6
cryptography==41.0.7
python-jose==3.3.0

# NEW: Queue & Async (Week 1)
celery==5.3.4
redis==5.0.0

# NEW: Observability (Week 1)
opentelemetry-api==1.21.0
opentelemetry-sdk==1.21.0
opentelemetry-exporter-jaeger==1.21.0
opentelemetry-instrumentation-fastapi==0.42b0
opentelemetry-instrumentation-sqlalchemy==0.42b0
opentelemetry-instrumentation-requests==0.42b0
prometheus-client==0.19.0

# NEW: Data Governance (Week 2)
great-expectations==0.18.11
neo4j==5.15.0

# NEW: Vector Store (Week 4)
weaviate-client==3.24.0
openai==1.3.5

# NEW: Testing (Week 6)
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
httpx==0.25.1
```

**Then install**:
```bash
pip install -r requirements.txt
```

---

## Step 3: Authentication Manager (Week 1 Day 1-2)

**File**: `auth/manager.py`

```python
"""Authentication Manager: JWT tokens, RBAC, secrets"""

import os
import json
from datetime import datetime, timedelta
from typing import Optional, List
import jwt
from cryptography.fernet import Fernet

class VaultAdapter:
    """Pluggable vault for secrets (env, AWS Secrets Manager, HashiCorp Vault)"""
    
    def __init__(self, vault_type: str = "env"):
        self.vault_type = vault_type
    
    def get_secret(self, key: str) -> str:
        """Get secret from vault"""
        if self.vault_type == "env":
            return os.getenv(key, "")
        # TODO: Add AWS Secrets Manager, HashiCorp Vault adapters
        raise NotImplementedError(f"Vault type {self.vault_type} not implemented")

class AuthManager:
    """Manages JWT tokens, RBAC, secrets"""
    
    def __init__(self, vault_url: Optional[str] = None, vault_type: str = "env"):
        self.vault = VaultAdapter(vault_type)
        self.secret_key = self.vault.get_secret("JWT_SECRET_KEY")
        if not self.secret_key:
            raise ValueError("JWT_SECRET_KEY not found in vault")
        
        self.algorithm = "HS256"
        self.expiration_hours = 24
    
    def create_token(self, user_id: str, email: str, roles: List[str]) -> str:
        """Create JWT token with user info and roles"""
        payload = {
            "sub": user_id,
            "email": email,
            "roles": roles,
            "exp": datetime.utcnow() + timedelta(hours=self.expiration_hours),
            "iat": datetime.utcnow(),
        }
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return token
    
    def verify_token(self, token: str) -> dict:
        """Decode and validate JWT"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token")
    
    def check_permission(self, user_roles: List[str], required_role: str) -> bool:
        """Check if user has required role"""
        # Admin can do anything
        if "admin" in user_roles:
            return True
        
        # Check exact role match
        return required_role in user_roles
    
    def get_secret(self, key: str) -> str:
        """Get secret from vault (for API keys, DB passwords)"""
        return self.vault.get_secret(key)

# Global instance
auth_manager = AuthManager()
```

**File**: `auth/dependencies.py`

```python
"""FastAPI dependencies for authentication and RBAC"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from auth.manager import auth_manager

security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthCredentials = Depends(security)) -> dict:
    """FastAPI dependency: extract and validate JWT token"""
    try:
        payload = auth_manager.verify_token(credentials.credentials)
        return payload
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )

def require_role(required_role: str):
    """Factory: create dependency that requires a role"""
    async def dependency(current_user: dict = Depends(get_current_user)) -> dict:
        user_roles = current_user.get("roles", [])
        if not auth_manager.check_permission(user_roles, required_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires the '{required_role}' role"
            )
        return current_user
    return dependency
```

**File**: `auth/schemas.py`

```python
"""Pydantic models for auth endpoints"""

from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 86400  # 24 hours

class UserResponse(BaseModel):
    user_id: str
    email: str
    roles: list[str]
    created_at: str
```

**File**: `auth/models.py` (Add to app/db/models.py)

```python
# ADD THESE to app/db/models.py

class User(Base):
    """User account"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)  # bcrypt hash
    roles = Column(JSONB, default=["adjuster"])  # ["adjuster", "supervisor", "auditor", "admin"]
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)

class Role(Base):
    """Role definition"""
    __tablename__ = "roles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False)  # "adjuster", "supervisor", etc
    description = Column(String)
    permissions = Column(JSONB, default=[])  # ["claim:read", "claim:approve", ...]

class Permission(Base):
    """Permission definition"""
    __tablename__ = "permissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False)  # "claim:read", "claim:approve"
    description = Column(String)
```

---

## Step 4: Authentication Endpoints (Week 1 Day 2)

**File**: `app/api/auth.py` (NEW)

```python
"""Authentication endpoints"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from auth.manager import auth_manager
from auth.schemas import LoginRequest, TokenResponse, UserResponse
from auth.dependencies import get_current_user
from app.db.session import get_db
from app.db.models import User
import bcrypt

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and return JWT token"""
    
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Verify password
    if not bcrypt.checkpw(request.password.encode(), user.hashed_password.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Create token
    token = auth_manager.create_token(str(user.id), user.email, user.roles)
    
    # Update last_login
    user.last_login = datetime.utcnow()
    db.commit()
    
    return TokenResponse(access_token=token)

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user info"""
    return UserResponse(
        user_id=current_user["sub"],
        email=current_user["email"],
        roles=current_user["roles"]
    )
```

**File**: `app/main.py` (UPDATE - add auth router)

```python
# ADD after existing imports
from app.api import auth

# ADD after existing routers
app.include_router(auth.router)
```

---

## Step 5: Async Queue Setup (Week 1 Day 3)

**File**: `queue/task_queue.py` (NEW)

```python
"""Celery task queue for async claim processing"""

from celery import Celery
from app.config import settings
import os

# Initialize Celery app
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery(
    "claimflow",
    broker=redis_url,
    backend=redis_url,
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 min hard limit
    task_soft_time_limit=25 * 60,  # 25 min soft limit (for cleanup)
)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_claim_task(self, claim_id: str):
    """Background task: process claim through all agents"""
    from orchestrator.claim_orchestrator import orchestrator
    from agents.base import ClaimState
    
    try:
        print(f"Processing claim {claim_id}")
        claim_state = ClaimState(claim_id=claim_id)
        final_state = orchestrator.run_claim(claim_state)
        return {
            "status": "success",
            "decision": final_state.decision,
            "decision_amount": float(final_state.decision_amount) if final_state.decision_amount else None
        }
    except Exception as exc:
        print(f"Error processing claim {claim_id}: {exc}")
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)
```

**File**: `queue/tasks.py` (NEW)

```python
"""Task definitions"""

from queue.task_queue import celery_app, process_claim_task

# Export for use in API
__all__ = ['process_claim_task']
```

**File**: `queue/worker.py` (NEW)

```python
"""Celery worker entry point
Run with: celery -A queue.task_queue worker --loglevel=info
"""

from queue.task_queue import celery_app

if __name__ == "__main__":
    celery_app.worker_main()
```

---

## Step 6: Observability Setup (Week 1 Day 4-5)

**File**: `observability/telemetry.py` (NEW)

```python
"""OpenTelemetry setup for distributed tracing"""

from opentelemetry import trace, metrics
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
import os

def init_telemetry(app, engine):
    """Initialize OpenTelemetry for tracing"""
    
    jaeger_enabled = os.getenv("JAEGER_ENABLED", "true").lower() == "true"
    
    if not jaeger_enabled:
        print("⊘ Jaeger disabled")
        return None
    
    jaeger_host = os.getenv("JAEGER_AGENT_HOST", "localhost")
    jaeger_port = int(os.getenv("JAEGER_AGENT_PORT", "6831"))
    
    print(f"🔗 Initializing Jaeger tracing ({jaeger_host}:{jaeger_port})...")
    
    # Create Jaeger exporter
    try:
        jaeger_exporter = JaegerExporter(
            agent_host_name=jaeger_host,
            agent_port=jaeger_port,
        )
        
        # Create trace provider
        trace_provider = TracerProvider()
        trace_provider.add_span_processor(
            BatchSpanProcessor(jaeger_exporter)
        )
        trace.set_tracer_provider(trace_provider)
        
        # Auto-instrument libraries
        FastAPIInstrumentor.instrument_app(app)
        SQLAlchemyInstrumentor().instrument(engine=engine)
        RequestsInstrumentor().instrument()
        
        print("✓ Jaeger tracing initialized")
        return trace_provider
    except Exception as e:
        print(f"✗ Jaeger initialization failed: {e}")
        return None

def get_tracer(name: str = "claimflow"):
    """Get tracer instance"""
    return trace.get_tracer(name)
```

**File**: `observability/logging.py` (NEW)

```python
"""Structured JSON logging"""

import logging
import json
import sys
from datetime import datetime

class JSONFormatter(logging.Formatter):
    """Format logs as JSON for ELK/Datadog"""
    
    def format(self, record):
        log_obj = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Add context if available
        if hasattr(record, 'claim_id'):
            log_obj["claim_id"] = record.claim_id
        if hasattr(record, 'agent'):
            log_obj["agent"] = record.agent
        if hasattr(record, 'trace_id'):
            log_obj["trace_id"] = record.trace_id
        
        # Add exception info if present
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_obj)

def setup_logging(debug: bool = False):
    """Configure structured JSON logging"""
    
    # Create handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    
    # Get root logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    logger.addHandler(handler)
    
    print("✓ JSON logging configured")
```

**File**: `observability/metrics.py` (NEW)

```python
"""Prometheus metrics"""

from prometheus_client import Counter, Histogram, Gauge
import time

# Claims processing metrics
claims_processed = Counter('claims_processed_total', 'Total claims processed', ['status'])
claims_latency = Histogram('claims_latency_seconds', 'Claim processing latency')
claims_cost = Histogram('claims_cost_usd', 'Cost per claim')

# Agent metrics
agent_turns = Counter('agent_turns_total', 'Total agent turns', ['agent'])
tool_calls = Counter('tool_calls_total', 'Total tool calls', ['tool', 'status'])
tool_latency = Histogram('tool_latency_seconds', 'Tool call latency', ['tool'])

# System metrics
queue_depth = Gauge('queue_depth', 'Number of claims in queue')
worker_count = Gauge('worker_count', 'Number of active workers')

def record_claim_processing(status: str, latency: float, cost: float):
    """Record claim processing metrics"""
    claims_processed.labels(status=status).inc()
    claims_latency.observe(latency)
    claims_cost.observe(cost)

def record_tool_call(tool_name: str, status: str, latency: float):
    """Record tool call metrics"""
    tool_calls.labels(tool=tool_name, status=status).inc()
    tool_latency.labels(tool=tool_name).observe(latency)
```

---

## Step 7: Update Config (15 min)

**File**: `app/config.py` (UPDATE)

```python
"""ClaimFlow AI Configuration"""

import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Claude API
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-5")

    # Database
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://claimflow:claimflow@localhost:5432/claimflow"
    )

    # Redis (for queue, cache, sessions)
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Neo4j (knowledge graph)
    neo4j_url: str = os.getenv("NEO4J_URL", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "password")

    # Auth
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-prod")
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    # Observability
    jaeger_enabled: bool = os.getenv("JAEGER_ENABLED", "true").lower() == "true"
    jaeger_agent_host: str = os.getenv("JAEGER_AGENT_HOST", "localhost")
    jaeger_agent_port: int = int(os.getenv("JAEGER_AGENT_PORT", "6831"))

    # API Server
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    # Dashboard
    api_base_url: str = os.getenv("API_BASE_URL", "http://localhost:8000")

    # Debug
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
```

---

## Step 8: Update Main App (20 min)

**File**: `app/main.py` (UPDATE - ADD telemetry, auth, queue)

```python
"""
ClaimFlow AI FastAPI Backend with Auth, Queue, and Observability
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.config import settings
from app.db.session import engine
from app.db.models import Base
from app.api import health, claims, auth
from orchestrator.mcp_adapter import MCPToolBridge, DOCUMENT_SERVER_TOOLS, DATABASE_SERVER_TOOLS, RAG_SERVER_TOOLS
from orchestrator.claim_orchestrator import ClaimOrchestrator
from orchestrator.audit import AuditLogger
from observability.telemetry import init_telemetry
from observability.logging import setup_logging
from queue.task_queue import celery_app

# Global instances
mcp_bridge: MCPToolBridge = None
orchestrator: ClaimOrchestrator = None
audit_logger: AuditLogger = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context: startup and shutdown logic"""
    global mcp_bridge, orchestrator, audit_logger

    # --- STARTUP ---
    print("🚀 ClaimFlow AI Backend Starting...")

    # Setup logging
    setup_logging(debug=settings.debug)
    print("✓ Logging configured")

    # Create database tables
    print("  📊 Creating database schema...")
    Base.metadata.create_all(bind=engine)

    # Initialize telemetry
    print("  📡 Initializing observability...")
    init_telemetry(app, engine)

    # Initialize MCP bridge
    print("  🔗 Initializing MCP servers...")
    mcp_bridge = MCPToolBridge()

    # Launch MCP servers
    mcp_servers = [
        ("document-server", "mcp_servers/document_server.py", DOCUMENT_SERVER_TOOLS),
        ("database-server", "mcp_servers/database_server.py", DATABASE_SERVER_TOOLS),
        ("rag-server", "mcp_servers/rag_server.py", RAG_SERVER_TOOLS),
    ]

    for server_name, server_script, server_tools in mcp_servers:
        result = mcp_bridge.launch_mcp_server(server_name, server_script)
        if result["status"] == "success":
            print(f"    ✓ {server_name} launched")
            mcp_bridge.servers[server_name]["tools"] = mcp_bridge.build_tools_from_server(
                server_name=server_name,
                tool_definitions=server_tools,
            )
        else:
            print(f"    ✗ {server_name} failed: {result.get('message')}")

    # Initialize audit logger
    print("  📝 Initializing audit logger...")
    audit_logger = AuditLogger(database_bridge=mcp_bridge)

    # Initialize orchestrator
    print("  🎭 Initializing claim orchestrator...")
    orchestrator = ClaimOrchestrator(
        mcp_bridge=mcp_bridge,
        audit_logger=audit_logger,
        claude_model=settings.claude_model,
    )

    # Register orchestrator with claims API
    claims.set_orchestrator(orchestrator)

    print("✅ ClaimFlow AI Backend Ready!")
    print(f"   API: http://{settings.api_host}:{settings.api_port}")
    print(f"   Docs: http://{settings.api_host}:{settings.api_port}/docs")
    print(f"   Model: {settings.claude_model}")
    print(f"   Database: {settings.database_url.split('@')[-1] if '@' in settings.database_url else 'local'}")

    yield

    # --- SHUTDOWN ---
    print("\n🛑 ClaimFlow AI Backend Shutting Down...")
    if mcp_bridge:
        mcp_bridge.shutdown()
    print("✓ Cleanup complete")


# Create FastAPI app
app = FastAPI(
    title="ClaimFlow AI",
    description="Multi-agent insurance claims processing platform",
    version="0.1.0",
    lifespan=lifespan,
)

# Mount Prometheus metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router)
app.include_router(claims.router)
app.include_router(auth.router)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "ClaimFlow AI",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
        "metrics": "/metrics",
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level="info",
    )
```

---

## Step 9: Update .env.example (10 min)

**File**: `.env.example` (UPDATE)

```bash
# API
ANTHROPIC_API_KEY=sk-...
CLAUDE_MODEL=claude-sonnet-5

# Database
DATABASE_URL=postgresql://claimflow:claimflow@localhost:5432/claimflow

# Redis (for queue, cache, sessions)
REDIS_URL=redis://localhost:6379/0

# Neo4j (knowledge graph)
NEO4J_URL=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# Auth & Security
JWT_SECRET_KEY=your-secret-key-here-change-in-production
VAULT_TYPE=env  # env | aws_secrets_manager | hashicorp_vault

# Observability
JAEGER_ENABLED=true
JAEGER_AGENT_HOST=localhost
JAEGER_AGENT_PORT=6831

# Debug
DEBUG=false
```

---

## Step 10: Update Docker Compose (30 min)

**File**: `infra/docker/docker-compose.yml` (UPDATE)

```yaml
version: '3.8'

services:
  # PostgreSQL
  postgres:
    image: postgres:15
    environment:
      POSTGRES_USER: claimflow
      POSTGRES_PASSWORD: claimflow
      POSTGRES_DB: claimflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U claimflow"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis (for queue, cache)
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Neo4j (knowledge graph)
  neo4j:
    image: neo4j:5
    environment:
      NEO4J_AUTH: neo4j/password
      NEO4J_apoc_export_allow__list: '*'
      NEO4J_apoc_import_file_enabled: 'true'
    ports:
      - "7687:7687"
      - "7474:7474"  # browser
    volumes:
      - neo4j_data:/var/lib/neo4j/data
    healthcheck:
      test: ["CMD", "cypher-shell", "-u", "neo4j", "-p", "password", "RETURN 1"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Jaeger (distributed tracing)
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "6831:6831/udp"  # UDP agent
      - "16686:16686"     # Web UI
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:16686"]
      interval: 10s
      timeout: 5s
      retries: 5

  # FastAPI Backend
  api:
    build:
      context: ../..
      dockerfile: infra/docker/Dockerfile.api
    environment:
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
      DATABASE_URL: postgresql://claimflow:claimflow@postgres:5432/claimflow
      REDIS_URL: redis://redis:6379/0
      NEO4J_URL: bolt://neo4j:7687
      JAEGER_ENABLED: "true"
      JAEGER_AGENT_HOST: jaeger
      JWT_SECRET_KEY: ${JWT_SECRET_KEY:-dev-secret-key}
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      neo4j:
        condition: service_healthy
      jaeger:
        condition: service_healthy
    volumes:
      - ../../:/app
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Celery Worker (async task processing)
  worker:
    build:
      context: ../..
      dockerfile: infra/docker/Dockerfile.worker
    environment:
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
      DATABASE_URL: postgresql://claimflow:claimflow@postgres:5432/claimflow
      REDIS_URL: redis://redis:6379/0
    command: celery -A queue.task_queue worker --loglevel=info
    depends_on:
      - redis
      - postgres
    volumes:
      - ../../:/app

  # Streamlit Dashboard
  dashboard:
    build:
      context: ../..
      dockerfile: infra/docker/Dockerfile.dashboard
    environment:
      API_BASE_URL: http://api:8000
    ports:
      - "8501:8501"
    depends_on:
      - api
    volumes:
      - ../../:/app

volumes:
  postgres_data:
  redis_data:
  neo4j_data:
```

**File**: `infra/docker/Dockerfile.worker` (NEW)

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["celery", "-A", "queue.task_queue", "worker", "--loglevel=info"]
```

---

## Step 11: Create Initial Users (SQL)

**File**: `scripts/init_users.sql` (NEW)

```sql
-- Initialize test users for development

INSERT INTO users (id, email, hashed_password, roles, is_active, created_at) VALUES
(
    '550e8400-e29b-41d4-a716-446655440001',
    'adjuster@company.com',
    '$2b$12$...',  -- bcrypt hash of "password123"
    '["adjuster"]',
    true,
    NOW()
),
(
    '550e8400-e29b-41d4-a716-446655440002',
    'supervisor@company.com',
    '$2b$12$...',  -- bcrypt hash of "password123"
    '["supervisor", "adjuster"]',
    true,
    NOW()
),
(
    '550e8400-e29b-41d4-a716-446655440003',
    'auditor@company.com',
    '$2b$12$...',  -- bcrypt hash of "password123"
    '["auditor"]',
    true,
    NOW()
),
(
    '550e8400-e29b-41d4-a716-446655440004',
    'admin@company.com',
    '$2b$12$...',  -- bcrypt hash of "password123"
    '["admin", "supervisor", "adjuster"]',
    true,
    NOW()
);
```

---

## Step 12: Test & Run (45 min)

```bash
cd infra/docker

# Copy .env
cp ../../.env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Start all services
docker-compose up --build

# Wait for all services to be healthy (~60 seconds)
# Check: docker-compose ps (all should show "healthy")

# In another terminal, test the API
curl http://localhost:8000/health

# Test auth login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "adjuster@company.com",
    "password": "password123"
  }'

# Should return:
# {"access_token": "eyJ...", "token_type": "bearer", "expires_in": 86400}

# Test authenticated endpoint
TOKEN="eyJ..."  # from above
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/claims

# Check Prometheus metrics
curl http://localhost:8000/metrics

# View Jaeger traces
open http://localhost:16686
```

---

## Step 13: Next Week (Week 2)

Once Week 1 is complete:
1. Data Governance (quality, classification, lineage)
2. Update claims endpoint to use async queue
3. Add role checks to all endpoints
4. Set up basic monitoring dashboard

---

## Troubleshooting

**"postgres not healthy"**:
```bash
docker-compose logs postgres
# Check that POSTGRES_PASSWORD is set in .env
```

**"celery worker won't start"**:
```bash
docker-compose logs worker
# Check that REDIS_URL and DATABASE_URL are set
```

**"JWT_SECRET_KEY not found"**:
```bash
# Make sure .env has JWT_SECRET_KEY=your-secret-key
# Regenerate if needed: python -c "import secrets; print(secrets.token_hex(32))"
```

**"Jaeger not receiving traces"**:
```bash
docker-compose logs jaeger
# Try accessing http://localhost:16686
# May need to wait 30s for first trace to appear
```

---

## Next Steps

1. ✅ Complete Week 1 implementation
2. 📝 Run through demo scenario (login → submit claim)
3. ✅ All tests passing (`pytest tests/`)
4. 📊 View metrics on http://localhost:8000/metrics
5. 🔍 View traces on http://localhost:16686

**Estimated completion**: 4-6 hours for experienced team

**Questions?** See [CLAIMFLOW_ENTERPRISE_TRANSFORMATION.md](./CLAIMFLOW_ENTERPRISE_TRANSFORMATION.md) for full context.

---

**Last Updated**: 2026-08-04  
**Status**: Ready to implement
