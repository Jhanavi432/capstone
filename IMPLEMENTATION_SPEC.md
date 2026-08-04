# ClaimFlow AI: Implementation Specification

**Target Audience**: Developers implementing Phase 1 features  
**Status**: Ready for implementation  
**Focus**: Code-level implementation details, file-by-file breakdown

---

## I. Phase 1A: Auth & Queue (Week 1-2)

### 1.1 Authentication Manager

**File**: `auth/manager.py`

```python
class AuthManager:
    """Manages JWT tokens, RBAC, and secrets"""
    
    def __init__(self, vault_url: str = None):
        self.vault = self._init_vault(vault_url)
        self.secret_key = self.vault.get_secret("jwt_secret_key")
        self.algorithm = "HS256"
    
    def create_token(self, user_id: str, roles: list[str]) -> str:
        """Create JWT token with roles embedded"""
        payload = {
            "sub": user_id,
            "roles": roles,
            "exp": datetime.utcnow() + timedelta(hours=24)
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> dict:
        """Decode and validate JWT"""
        return jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
    
    def check_permission(self, user_roles: list[str], required_role: str) -> bool:
        """Check if user has required role"""
        return required_role in user_roles
```

**File**: `auth/dependencies.py`

```python
async def get_current_user(token: str = Depends(HTTPBearer())) -> dict:
    """FastAPI dependency: extract user from JWT"""
    try:
        payload = auth_manager.verify_token(token.credentials)
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def require_role(required_role: str):
    """Factory: create dependency that requires a role"""
    async def dependency(current_user: dict = Depends(get_current_user)):
        if not auth_manager.check_permission(current_user["roles"], required_role):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return dependency
```

**File**: `app/api/auth.py` (NEW)

```python
@router.post("/login")
async def login(request: LoginRequest) -> TokenResponse:
    """Authenticate user and return JWT token"""
    # Verify credentials against DB
    user = db.query(User).filter(User.email == request.email).first()
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = auth_manager.create_token(user.id, user.roles)
    return TokenResponse(access_token=token, token_type="bearer")
```

---

### 1.2 Async Task Queue

**File**: `queue/task_queue.py`

```python
from celery import Celery
from app.config import settings

# Initialize Celery
celery_app = Celery(
    "claimflow",
    broker=settings.redis_url,  # redis://localhost:6379/0
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 min hard limit
)

@celery_app.task(bind=True, max_retries=3)
def process_claim_task(self, claim_id: str):
    """Background task: process claim through all agents"""
    try:
        claim_state = ClaimState(claim_id=claim_id)
        final_state = orchestrator.run_claim(claim_state)
        return {"status": "success", "decision": final_state.decision}
    except Exception as exc:
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)
```

**File**: `app/api/claims.py` (MODIFIED)

```python
@router.post("/claims")
async def submit_claim(claim: ClaimRequest, current_user: dict = Depends(get_current_user)) -> dict:
    """Submit claim and queue for processing"""
    # Validate claim
    # ... validation code ...
    
    # Create claim record
    claim_record = Claim(
        claim_number=f"CLM-{uuid4()}",
        claimant_name=claim.claimant_name,
        # ... other fields ...
        status="queued"
    )
    db.add(claim_record)
    db.commit()
    
    # Queue async task
    task = process_claim_task.delay(str(claim_record.id))
    
    return {
        "claim_id": str(claim_record.id),
        "status": "queued",
        "task_id": task.id
    }
```

**File**: `queue/worker.py`

```python
# Entry point for Celery worker
# Run: celery -A queue.task_queue worker --loglevel=info

from queue.task_queue import celery_app

if __name__ == '__main__':
    celery_app.worker_main()
```

---

### 1.3 Observability Setup

**File**: `observability/telemetry.py`

```python
from opentelemetry import trace, metrics
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

def init_telemetry():
    """Initialize OpenTelemetry for tracing and metrics"""
    
    # Jaeger exporter for traces
    jaeger_exporter = JaegerExporter(
        agent_host_name="localhost",
        agent_port=6831,
    )
    
    trace_provider = TracerProvider()
    trace_provider.add_span_processor(
        BatchSpanProcessor(jaeger_exporter)
    )
    trace.set_tracer_provider(trace_provider)
    
    # Auto-instrument libraries
    FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument(engine=engine)
    RequestsInstrumentor().instrument()
    
    return trace_provider
```

**File**: `observability/logging.py`

```python
import logging
import json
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
        
        return json.dumps(log_obj)

def setup_logging():
    """Configure structured JSON logging"""
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
```

---

### 1.4 Data Quality Framework

**File**: `data_governance/quality.py`

```python
from pydantic import BaseModel, validator
from typing import Optional

class DQRule:
    """Data quality rule"""
    def __init__(self, field: str, nullable: bool = False, 
                 min_len: int = None, max_len: int = None):
        self.field = field
        self.nullable = nullable
        self.min_len = min_len
        self.max_len = max_len
    
    def validate(self, value: any) -> tuple[bool, str]:
        """Validate value against rule"""
        if value is None:
            if not self.nullable:
                return False, f"{self.field} cannot be null"
            return True, ""
        
        if isinstance(value, str):
            if self.min_len and len(value) < self.min_len:
                return False, f"{self.field} too short (min {self.min_len})"
            if self.max_len and len(value) > self.max_len:
                return False, f"{self.field} too long (max {self.max_len})"
        
        return True, ""

class DataQualityValidator:
    """Validates claim data against DQ rules"""
    
    def __init__(self, rules: list[DQRule]):
        self.rules = {r.field: r for r in rules}
    
    def validate_claim(self, claim: dict) -> tuple[bool, list[str]]:
        """Validate entire claim"""
        errors = []
        for field, rule in self.rules.items():
            if field in claim:
                valid, error = rule.validate(claim[field])
                if not valid:
                    errors.append(error)
        return len(errors) == 0, errors
```

**File**: `data_governance/rules/quality_rules.json`

```json
{
  "rules": [
    {"field": "claimant_name", "nullable": false, "min_len": 2, "max_len": 100},
    {"field": "policy_number", "nullable": false, "min_len": 5, "max_len": 20},
    {"field": "claim_amount", "nullable": false, "type": "numeric", "min": 0},
    {"field": "incident_date", "nullable": false, "type": "date"}
  ]
}
```

---

## II. Phase 1B: Data Governance (Week 2-3)

### 2.1 Data Classification

**File**: `data_governance/classification.py`

```python
import re
from enum import Enum

class DataSensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"

class PIIDetector:
    """Detect PII in claim data"""
    
    PATTERNS = {
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        "phone": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
        "credit_card": r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
    }
    
    def detect_pii(self, text: str) -> dict[str, list[str]]:
        """Find PII types in text"""
        findings = {}
        for pii_type, pattern in self.PATTERNS.items():
            matches = re.findall(pattern, text)
            if matches:
                findings[pii_type] = matches
        return findings

class DataClassifier:
    """Classify fields by sensitivity"""
    
    FIELD_SENSITIVITY = {
        "claimant_name": DataSensitivity.INTERNAL,
        "claimant_email": DataSensitivity.INTERNAL,
        "claimant_phone": DataSensitivity.RESTRICTED,  # PII
        "ssn": DataSensitivity.RESTRICTED,  # PII
        "incident_description": DataSensitivity.CONFIDENTIAL,
        "coverage_details": DataSensitivity.INTERNAL,
    }
    
    def classify_field(self, field: str) -> DataSensitivity:
        """Get sensitivity level for field"""
        return self.FIELD_SENSITIVITY.get(field, DataSensitivity.PUBLIC)
    
    def should_encrypt(self, field: str) -> bool:
        """Check if field should be encrypted at rest"""
        sensitivity = self.classify_field(field)
        return sensitivity in [DataSensitivity.CONFIDENTIAL, DataSensitivity.RESTRICTED]
```

---

### 2.2 Data Lineage

**File**: `data_governance/lineage.py`

```python
from uuid import uuid4
from datetime import datetime

class DataLineageEvent:
    """Track data lineage: source → transform → sink"""
    
    def __init__(self, field: str, source: str, transform: str = None):
        self.id = str(uuid4())
        self.field = field
        self.source = source  # e.g., "claim_form", "policy_db", "agent_intake"
        self.transform = transform  # e.g., "extracted_text", "llm_processed"
        self.timestamp = datetime.utcnow()

class DataLineageTracker:
    """Track data provenance through claim processing"""
    
    def __init__(self, claim_id: str):
        self.claim_id = claim_id
        self.events: list[DataLineageEvent] = []
    
    def track(self, field: str, source: str, transform: str = None):
        """Record lineage event"""
        event = DataLineageEvent(field, source, transform)
        self.events.append(event)
    
    def get_lineage(self, field: str) -> list[DataLineageEvent]:
        """Get full lineage for a field"""
        return [e for e in self.events if e.field == field]
    
    def export_to_neo4j(self, neo4j_driver):
        """Export lineage to Neo4j for visualization"""
        with neo4j_driver.session() as session:
            for event in self.events:
                session.run(
                    """
                    CREATE (l:Lineage {
                        claim_id: $claim_id,
                        field: $field,
                        source: $source,
                        transform: $transform,
                        timestamp: $timestamp
                    })
                    """,
                    claim_id=self.claim_id,
                    field=event.field,
                    source=event.source,
                    transform=event.transform,
                    timestamp=event.timestamp.isoformat()
                )
```

---

## III. Phase 1C: Knowledge Graph (Week 3-4)

### 3.1 GraphRAG MCP Server

**File**: `mcp_servers/graphrag_server.py`

```python
from mcp.server import Server
from neo4j import GraphDatabase
import json

server = Server("graphrag-server")
neo4j_driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))

@server.list_tools()
def list_tools() -> list:
    return [
        {
            "name": "query_policy_graph",
            "description": "Find related policies and coverage",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "policy_number": {"type": "string"},
                    "relation": {"type": "string", "enum": ["coverage", "exclusions", "similar"]}
                }
            }
        },
        {
            "name": "check_coverage",
            "description": "Check if coverage applies to incident",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "policy_id": {"type": "string"},
                    "incident_type": {"type": "string"},
                    "amount": {"type": "number"}
                }
            }
        }
    ]

@server.call_tool()
def call_tool(name: str, arguments: dict) -> str:
    if name == "query_policy_graph":
        return query_policy_graph(arguments)
    elif name == "check_coverage":
        return check_coverage(arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")

def query_policy_graph(args: dict) -> str:
    """Query Neo4j policy graph"""
    with neo4j_driver.session() as session:
        result = session.run(
            """
            MATCH (p:Policy {number: $policy_number})
            -[r]-> (related)
            RETURN p, r, related
            LIMIT 10
            """,
            policy_number=args["policy_number"]
        )
        
        nodes = []
        for record in result:
            nodes.append({
                "policy": record["p"].properties,
                "relation": record["r"].type,
                "related": record["related"].properties
            })
        
        return json.dumps(nodes)

def check_coverage(args: dict) -> str:
    """Check if coverage applies"""
    with neo4j_driver.session() as session:
        result = session.run(
            """
            MATCH (c:Coverage {policy_id: $policy_id, incident_type: $incident_type})
            WHERE c.limit >= $amount
            RETURN c.applies as applies, c.deductible as deductible
            """,
            policy_id=args["policy_id"],
            incident_type=args["incident_type"],
            amount=args["amount"]
        )
        
        record = result.single()
        if record:
            return json.dumps({"applies": record["applies"], "deductible": record["deductible"]})
        return json.dumps({"applies": False, "reason": "No coverage found"})

if __name__ == "__main__":
    server.run()
```

---

### 3.2 Neo4j Schema & Data Loading

**File**: `scripts/load_policies.py`

```python
from neo4j import GraphDatabase
import json

def init_neo4j_schema(driver):
    """Create Neo4j schema"""
    with driver.session() as session:
        # Create constraints
        session.run("CREATE CONSTRAINT policy_number IF NOT EXISTS ON (p:Policy) ASSERT p.number IS UNIQUE")
        session.run("CREATE CONSTRAINT coverage_id IF NOT EXISTS ON (c:Coverage) ASSERT c.id IS UNIQUE")
        
        # Create indexes
        session.run("CREATE INDEX policy_type IF NOT EXISTS ON (p:Policy) FOR (p.type)")
        session.run("CREATE INDEX coverage_policy IF NOT EXISTS ON (c:Coverage) FOR (c.policy_id)")

def load_policies(driver, policy_file: str):
    """Load policy data into Neo4j"""
    with open(policy_file, 'r') as f:
        policies = json.load(f)
    
    with driver.session() as session:
        for policy in policies:
            # Create policy node
            session.run(
                """
                MERGE (p:Policy {number: $number})
                SET p.type = $type,
                    p.premium = $premium,
                    p.effective_date = $effective_date
                """,
                number=policy["number"],
                type=policy["type"],
                premium=policy["premium"],
                effective_date=policy["effective_date"]
            )
            
            # Create coverage nodes and relationships
            for coverage in policy.get("coverages", []):
                session.run(
                    """
                    MATCH (p:Policy {number: $policy_number})
                    MERGE (c:Coverage {id: $coverage_id})
                    SET c.type = $coverage_type,
                        c.limit = $limit,
                        c.deductible = $deductible
                    MERGE (p)-[:HAS_COVERAGE]->(c)
                    """,
                    policy_number=policy["number"],
                    coverage_id=f"{policy['number']}-{coverage['type']}",
                    coverage_type=coverage["type"],
                    limit=coverage["limit"],
                    deductible=coverage["deductible"]
                )

if __name__ == "__main__":
    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))
    init_neo4j_schema(driver)
    load_policies(driver, "data/policies.json")
    print("✓ Neo4j schema and policies loaded")
```

---

## IV. Phase 1D: Agent Memory (Week 4-5)

### 4.1 Agent Memory System

**File**: `memory/vector_store.py`

```python
from openai import OpenAI  # For embeddings
import redis
import json

class VectorStore:
    """Store and retrieve embeddings for agent memory"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.client = OpenAI()  # Uses OPENAI_API_KEY
        self.redis = redis.from_url(redis_url)
        self.embedding_model = "text-embedding-3-small"
    
    def embed(self, text: str) -> list[float]:
        """Generate embedding for text"""
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def store(self, key: str, text: str, metadata: dict = None):
        """Store text with embedding"""
        embedding = self.embed(text)
        
        # Store in Redis with key: claimflow:embeddings:{key}
        self.redis.hset(
            f"claimflow:embeddings:{key}",
            mapping={
                "text": text,
                "embedding": json.dumps(embedding),
                "metadata": json.dumps(metadata or {})
            }
        )
    
    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """Find similar memories by semantic search"""
        query_embedding = self.embed(query)
        
        # Simple similarity search (in production, use FAISS or specialized vector DB)
        results = []
        for key in self.redis.scan_iter("claimflow:embeddings:*"):
            data = self.redis.hgetall(key)
            stored_embedding = json.loads(data.get("embedding", "[]"))
            
            # Cosine similarity
            similarity = self._cosine_similarity(query_embedding, stored_embedding)
            if similarity > 0.7:  # Threshold
                results.append({
                    "key": key.decode(),
                    "text": data["text"].decode(),
                    "similarity": similarity,
                    "metadata": json.loads(data.get("metadata", "{}"))
                })
        
        return sorted(results, key=lambda x: x["similarity"], reverse=True)[:top_k]
    
    @staticmethod
    def _cosine_similarity(a: list, b: list) -> float:
        """Compute cosine similarity between vectors"""
        import math
        dot_product = sum(x * y for x, y in zip(a, b))
        magnitude_a = math.sqrt(sum(x ** 2 for x in a))
        magnitude_b = math.sqrt(sum(x ** 2 for x in b))
        if magnitude_a == 0 or magnitude_b == 0:
            return 0
        return dot_product / (magnitude_a * magnitude_b)
```

**File**: `agents/memory.py`

```python
from memory.vector_store import VectorStore
from memory.cache import RedisCache

class AgentMemory:
    """Agent memory system: persistent knowledge across claims"""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.vector_store = VectorStore()
        self.cache = RedisCache(prefix=f"agent:{agent_name}")
    
    def remember_claim(self, claim_id: str, summary: str, metadata: dict = None):
        """Store claim memory for later retrieval"""
        key = f"{self.agent_name}:claim:{claim_id}"
        self.vector_store.store(key, summary, metadata or {})
    
    def remember_pattern(self, pattern_name: str, pattern_data: dict):
        """Store discovered pattern (fraud signals, coverage rules)"""
        key = f"{self.agent_name}:pattern:{pattern_name}"
        self.vector_store.store(key, json.dumps(pattern_data), {"type": "pattern"})
    
    def recall_similar_claims(self, claim_summary: str, top_k: int = 3) -> list[dict]:
        """Find similar claims from memory"""
        return self.vector_store.search(claim_summary, top_k=top_k)
    
    def recall_relevant_patterns(self, incident_type: str) -> list[dict]:
        """Find relevant patterns for incident type"""
        return self.vector_store.search(f"pattern for {incident_type}", top_k=5)
    
    def get_hot_cache(self, key: str) -> any:
        """Get frequently accessed memory (hot cache in Redis)"""
        return self.cache.get(key)
    
    def set_hot_cache(self, key: str, value: any, ttl: int = 3600):
        """Set hot cache (expires after 1 hour)"""
        self.cache.set(key, value, ttl=ttl)
```

---

### 4.2 Evaluation Framework

**File**: `eval/metrics.py`

```python
from dataclasses import dataclass
from enum import Enum

class ClaimOutcome(str, Enum):
    APPROVED = "approved"
    DENIED = "denied"
    PENDING = "pending"

@dataclass
class ClaimEvaluation:
    """Evaluation of a claim's agent decision"""
    claim_id: str
    predicted_decision: ClaimOutcome
    ground_truth_decision: ClaimOutcome
    confidence: float
    latency_seconds: float
    cost_usd: float
    
    @property
    def is_correct(self) -> bool:
        return self.predicted_decision == self.ground_truth_decision

class ClaimEvaluator:
    """Evaluate agent performance on benchmark dataset"""
    
    def __init__(self):
        self.evaluations: list[ClaimEvaluation] = []
    
    def add_evaluation(self, eval: ClaimEvaluation):
        """Record evaluation result"""
        self.evaluations.append(eval)
    
    def accuracy(self) -> float:
        """Overall accuracy"""
        if not self.evaluations:
            return 0.0
        correct = sum(1 for e in self.evaluations if e.is_correct)
        return correct / len(self.evaluations)
    
    def precision(self, decision: ClaimOutcome) -> float:
        """Precision for specific decision"""
        predicted = [e for e in self.evaluations if e.predicted_decision == decision]
        if not predicted:
            return 0.0
        correct = sum(1 for e in predicted if e.is_correct)
        return correct / len(predicted)
    
    def recall(self, decision: ClaimOutcome) -> float:
        """Recall for specific decision"""
        ground_truth = [e for e in self.evaluations if e.ground_truth_decision == decision]
        if not ground_truth:
            return 0.0
        correct = sum(1 for e in ground_truth if e.is_correct)
        return correct / len(ground_truth)
    
    def avg_latency(self) -> float:
        """Average processing latency"""
        if not self.evaluations:
            return 0.0
        return sum(e.latency_seconds for e in self.evaluations) / len(self.evaluations)
    
    def avg_cost(self) -> float:
        """Average cost per claim"""
        if not self.evaluations:
            return 0.0
        return sum(e.cost_usd for e in self.evaluations) / len(self.evaluations)
    
    def summary_report(self) -> dict:
        """Generate evaluation summary"""
        return {
            "total_claims": len(self.evaluations),
            "accuracy": self.accuracy(),
            "precision_approved": self.precision(ClaimOutcome.APPROVED),
            "recall_approved": self.recall(ClaimOutcome.APPROVED),
            "precision_denied": self.precision(ClaimOutcome.DENIED),
            "recall_denied": self.recall(ClaimOutcome.DENIED),
            "avg_latency_seconds": self.avg_latency(),
            "avg_cost_usd": self.avg_cost(),
            "total_cost_usd": sum(e.cost_usd for e in self.evaluations),
        }
```

---

## V. Configuration & Env Variables

**File**: `.env.example` (UPDATED)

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

# Vector DB (embeddings)
WEAVIATE_URL=http://localhost:8080

# Secrets
VAULT_TYPE=env  # env | aws_secrets_manager | hashicorp_vault
AWS_REGION=us-east-1
JWT_SECRET_KEY=supersecretkey

# Observability
JAEGER_ENABLED=true
JAEGER_AGENT_HOST=localhost
JAEGER_AGENT_PORT=6831

# Debug
DEBUG=false
```

**File**: `app/config.py` (UPDATED)

```python
class Settings(BaseSettings):
    # API
    anthropic_api_key: str
    claude_model: str = "claude-sonnet-5"
    
    # Database
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    
    # Neo4j
    neo4j_url: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"
    
    # Weaviate
    weaviate_url: str = "http://localhost:8080"
    
    # Auth
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # Observability
    jaeger_enabled: bool = True
    jaeger_agent_host: str = "localhost"
    jaeger_agent_port: int = 6831
    
    # Debug
    debug: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = False
```

---

## VI. Docker Compose Updates

**File**: `infra/docker/docker-compose.yml` (UPDATED)

```yaml
version: '3.8'

services:
  # PostgreSQL (existing)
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

  # Redis (new: queue + cache + sessions)
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  # Neo4j (new: knowledge graph)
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

  # Weaviate (new: vector DB for embeddings)
  weaviate:
    image: semitechnologies/weaviate:latest
    ports:
      - "8080:8080"
    environment:
      QUERY_DEFAULTS_LIMIT: 25
      AUTHENTICATION_APIKEY_ENABLED: 'true'
      AUTHENTICATION_APIKEY_ALLOWED_KEYS: 'weaviate-key'
    volumes:
      - weaviate_data:/var/lib/weaviate

  # Jaeger (new: distributed tracing)
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "6831:6831/udp"
      - "16686:16686"  # UI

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
      WEAVIATE_URL: http://weaviate:8080
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
      - neo4j
      - weaviate
    volumes:
      - ../../:/app

  # Celery Worker (new: async task processing)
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
  weaviate_data:
```

---

## VII. Testing Strategy

**File**: `tests/unit/test_auth.py`

```python
import pytest
from auth.manager import AuthManager

def test_create_and_verify_token():
    """Test JWT creation and verification"""
    auth = AuthManager(vault_url=None)  # Use test vault
    
    token = auth.create_token("user123", ["adjuster"])
    payload = auth.verify_token(token)
    
    assert payload["sub"] == "user123"
    assert "adjuster" in payload["roles"]

def test_role_permission():
    """Test role-based permission checking"""
    auth = AuthManager()
    
    assert auth.check_permission(["supervisor"], "supervisor") == True
    assert auth.check_permission(["adjuster"], "supervisor") == False
```

**File**: `tests/integration/test_claim_flow.py`

```python
import pytest
from app.main import app
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    return TestClient(app)

def test_submit_claim_queued(client):
    """Test that claims are queued async"""
    response = client.post("/claims", json={
        "claimant_name": "John Doe",
        "policy_number": "POL-123",
        "incident_description": "Car accident",
        "claim_amount": 5000
    })
    
    assert response.status_code == 200
    assert response.json()["status"] == "queued"
    assert "task_id" in response.json()
```

---

## Next Steps

1. **Week 1**: Implement auth manager + queue setup
2. **Week 2**: Add data governance (DQ, classification)
3. **Week 3**: Build GraphRAG server + Neo4j integration
4. **Week 4**: Agent memory + evaluation framework
5. **Week 5**: Self-healing + error recovery
6. **Week 6**: Load testing + documentation

Track progress in [CLAIMFLOW_ENTERPRISE_TRANSFORMATION.md](./CLAIMFLOW_ENTERPRISE_TRANSFORMATION.md)

---

**Specification Owner**: ClaimFlow AI Team  
**Last Updated**: 2026-08-04  
**Review Cycle**: Weekly
