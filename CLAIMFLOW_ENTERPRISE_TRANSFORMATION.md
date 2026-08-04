# ClaimFlow AI: Enterprise Transformation Roadmap

**Status**: Phase 0 (MVP) → Phase 1+ (Enterprise)  
**Target Date**: Hackathon Ready (4-6 weeks)  
**Vision**: Production-grade insurance claims platform with enterprise data governance, AI observability, and self-healing capabilities

---

## Executive Summary

ClaimFlow AI is transitioning from a prototype 4-agent claims processor to a **production-grade enterprise platform**. This document outlines:

1. **Gap Analysis** — What's missing for enterprise readiness
2. **Architecture Changes** — How to structure the platform
3. **Implementation Roadmap** — Phase-by-phase execution
4. **Proof Pack** — Hackathon-ready artifacts
5. **Success Metrics** — How we measure enterprise readiness

---

## Part 1: Gap Analysis

### Current State (Phase 0 MVP)
✅ **Existing Strengths:**
- 4-agent orchestration (Intake, Policy, Fraud, Decision)
- 3 MCP servers (Document, Database, RAG)
- Postgres data model (claims, audit_log, documents)
- FastAPI backend + Streamlit dashboard
- Basic audit logging (turn-by-turn traces)
- Docker/Compose deployment
- Claude API integration

❌ **Phase 0 Limitations:**
- Single orchestrator (no worker pool scalability)
- No data quality gates
- No data classification/PII handling
- No role-based access control (RBAC)
- No knowledge graph (basic RAG only)
- No persistent agent memory
- No error recovery/self-healing
- No agent performance evaluation
- No cost tracking (FinOps)
- No advanced monitoring/tracing
- Manual secret management
- Limited test coverage

---

### Gap Analysis by Pillar

#### 1. **Data Governance** (CRITICAL)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **Data Quality** | None | Need DQ framework, data contracts, validation gates | Claims processed with unvalidated data |
| **Data Lineage** | None | Need flow tracking, dependency graphs | Can't audit claim data provenance |
| **Classification** | None | Need PII/sensitivity tags, encryption | Compliance/security risk |
| **Master Data** | Partial | Need MDM for customers, policies, coverage | Duplicate/stale master records |
| **Contracts** | None | Need schema contracts between services | Breaking changes cascade |

**Priority**: CRITICAL — Required for compliance, audit, and scaling

---

#### 2. **Identity & Access** (CRITICAL)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **RBAC** | None | Need adjuster/supervisor/auditor roles | No access control, compliance violation |
| **Permissions** | None | Need claim approval, audit log access | Adjuster can see any claim |
| **Secrets** | ENV vars | Need vault (HashiCorp, AWS Secrets Manager) | API keys in docker-compose.yml |
| **Audit Trail** | DB only | Need immutable compliance log | Auditor can't verify who changed what |
| **MFA/SSO** | None | Need integration with corporate IdP | No multi-factor auth |

**Priority**: CRITICAL — Required for production deployment

---

#### 3. **AI Observability & Memory** (HIGH)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **Agent Traces** | Text logs | Need structured tracing (OpenTelemetry) | Hard to debug agent reasoning |
| **Agent Memory** | None | Need persistent KB (claims patterns, fraud signals) | Each claim processed in isolation |
| **Model Evaluation** | None | Need metrics (accuracy, cost, latency) | Can't optimize agent performance |
| **Prompt Versioning** | None | Need A/B testing, evaluation sets | No way to compare agent versions |
| **Token/Cost** | None | Need per-claim, per-agent cost tracking | Can't optimize model spend |

**Priority**: HIGH — Required for production monitoring and optimization

---

#### 4. **Resilience & Scaling** (HIGH)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **Queuing** | Synchronous | Need async task queue (Celery/Bull) | Can't handle 1000 claims/day |
| **Retry Logic** | None | Need exponential backoff, circuit breakers | Single API timeout fails entire claim |
| **Self-Healing** | None | Need auto-remediation for common errors | Claims stuck in failed state |
| **Worker Pool** | Singleton | Need distributed orchestrator | Single machine bottleneck |
| **Load Balancing** | None | Need horizontal scaling | Can't scale beyond single pod |

**Priority**: HIGH — Required for production load

---

#### 5. **Knowledge & Reasoning** (MEDIUM-HIGH)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **RAG** | Chromadb | Need GraphRAG for policy relationships | Limited policy reasoning |
| **Knowledge Graph** | None | Need nodes/edges for policies, coverage, risks | Can't reason about policy combinations |
| **Policy Reasoning** | Rule-based | Need LLM-based reasoning with graph context | Misses complex coverage scenarios |
| **Fraud Signals** | Generic | Need trained patterns from claim history | Generic fraud detection |

**Priority**: MEDIUM-HIGH — Required for accuracy at scale

---

#### 6. **Operational Excellence** (MEDIUM)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **Monitoring** | Manual logs | Need metrics (claims/hr, approval rate, cost) | Can't see system health |
| **Alerting** | None | Need Slack/PagerDuty alerts | Issues discovered by customers |
| **FinOps** | None | Need model cost breakdown, optimization | Runaway API spend |
| **Logging** | Postgres | Need structured logs (ELK/Datadog) | Hard to search/correlate |
| **CI/CD** | Manual | Need GitHub Actions for lint/test/deploy | Deployment friction |

**Priority**: MEDIUM — Required for production support

---

#### 7. **Testing & Quality** (MEDIUM)
| Component | Current | Gap | Impact |
|-----------|---------|-----|--------|
| **Unit Tests** | ~30% | Need >80% coverage | Regressions in critical paths |
| **Integration** | Manual | Need automated E2E tests | Breaking changes ship |
| **Evaluation** | None | Need agent performance datasets | Can't measure improvement |
| **Load Tests** | None | Need capacity planning | Unknown limits |

**Priority**: MEDIUM → HIGH (as we scale)

---

## Part 2: Production-Ready Architecture

### 2.1 Overall Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway / Load Balancer              │
└─────────────────────────────────────────────────────────────┘
           │
    ┌──────┴──────┐
    │             │
┌───▼───┐  ┌──────▼──────┐
│FastAPI│  │Streamlit    │
│Backend│  │Dashboard    │
└───┬───┘  └─────────────┘
    │
    └─────────────┬──────────────────────┬─────────────────┐
                  │                      │                 │
            ┌─────▼─────┐        ┌───────▼────────┐   ┌────▼─────┐
            │Orchestrator│        │Auth & RBAC     │   │Secrets    │
            │(Async)     │        │Manager         │   │Vault      │
            └─────┬─────┘        └────────────────┘   └───────────┘
                  │
        ┌─────────┼─────────────────┐
        │         │                 │
    ┌───▼──┐  ┌──▼──┐         ┌────▼─────┐
    │Queue │  │Task │         │Scheduler │
    │(Bull)│  │Pool │         │          │
    └──────┘  └─────┘         └──────────┘
        │
        └─────────────┬──────────────────┬──────────────┐
                      │                  │              │
              ┌───────▼──────┐  ┌────────▼───┐   ┌─────▼──────┐
              │Agent Layer   │  │MCP Servers │   │Data Layer  │
              │(4 agents)    │  │(6 total)   │   │            │
              └───────┬──────┘  └────────────┘   └─────┬──────┘
                      │                              │
        ┌─────────────┴──────────────┐    ┌─────────┴──────────┐
        │                            │    │                    │
    ┌───▼────────┐      ┌────────────▼┐ ┌┴──────┐   ┌────────┐
    │Agent Memory│      │Graph RAG    │ │Postgres│   │Cache   │
    │(Vector DB) │      │(Neo4j)      │ │        │   │(Redis) │
    └────────────┘      └─────────────┘ └┬──────┘   └────────┘
                                         │
                        ┌────────────────┴──────────────┐
                        │                               │
                   ┌────▼──────┐              ┌────────▼──┐
                   │Data Quality│              │Lineage    │
                   │Framework   │              │& Audit    │
                   └────────────┘              └───────────┘

    ┌──────────────────────────────────────────────────────────┐
    │     Observability (OpenTelemetry + Datadog/New Relic)    │
    │  - Metrics: claims/hr, approval rate, cost/claim         │
    │  - Logs: structured JSON (ELK/Datadog)                   │
    │  - Traces: distributed tracing across agents/MCP         │
    │  - Alerts: Slack/PagerDuty for failures/anomalies        │
    └──────────────────────────────────────────────────────────┘
```

### 2.2 Core Layers

#### **Layer 1: API & Gateway**
- **FastAPI** (existing, enhanced)
  - Separate routes: `/claims`, `/admin`, `/audit`, `/analytics`
  - Request validation with Pydantic v2
  - Rate limiting + request ID tracking
  - OpenAPI docs generation

- **Load Balancer** (Nginx/HAProxy in Docker)
  - Health checks every 10s
  - Circuit breaker for backend failures
  - Request routing by claim_id hash (sticky sessions)

#### **Layer 2: Authentication & Authorization**
- **Auth Manager** (new)
  - JWT token generation + validation
  - RBAC: Adjuster / Supervisor / Auditor / Admin roles
  - Permission checks at endpoint level (FastAPI dependency)

- **Secrets Vault** (new)
  - AWS Secrets Manager / HashiCorp Vault / 1Password
  - Rotate API keys monthly
  - Audit trail of secret access

#### **Layer 3: Orchestration & Execution**
- **Async Queue** (Bull/Celery)
  - Claims submitted → queued with priority
  - Background workers process claims in parallel
  - Dead-letter queue for failed claims

- **Task Pool** (Worker processes)
  - Configurable # of workers per agent
  - Metrics: claims processed/worker, CPU, memory
  - Auto-scaling based on queue depth

#### **Layer 4: Agent Layer**
- **4 Core Agents** (existing, refactored)
  - Intake Agent → Policy Agent → Fraud Agent → Decision Agent
  - Each agent has persistent memory (Redis cache + Vector DB)
  - Agent → Agent communication via state passing

- **Agent Memory** (new)
  - Redis for hot cache (recent claims, fraud patterns)
  - Vector DB (Pinecone/Weaviate) for semantic search
  - Memory invalidation strategy (LRU, TTL)

#### **Layer 5: External Services (MCP)**
**Existing:**
1. Document Server (parse PDFs, extract text)
2. Database Server (CRUD claims, audit logs)
3. RAG Server (search policies)

**New MCP Servers (to implement):**
4. **MDM Server** — Customer/policy master data
5. **CRM Server** — Claimant history, prior claims
6. **GraphRAG Server** — Policy knowledge graph + reasoning
7. **Evaluation Server** — Agent performance metrics

#### **Layer 6: Data Layer**
- **Postgres** (existing)
  - Partitioned by claim date (quarterly)
  - Indexes on claim_id, policy_number, status
  - JSONB for flexible fields (coverage_details, risk_flags)

- **Neo4j** (new)
  - Nodes: Policy, Coverage, Risk, Customer, ClaimHistory
  - Edges: policy→coverage, coverage→exclusions, customer→history
  - Full-text search on policy text

- **Redis** (new)
  - Session cache (JWT tokens)
  - Agent memory (hot patterns, recent claims)
  - Task queue (Bull)

- **Vector DB** (new)
  - Embeddings: policy documents, claim descriptions
  - Similarity search for fraud pattern matching
  - Rerank: Cohere/Claude re-ranker for relevance

#### **Layer 7: Data Governance**
- **Data Quality Framework** (new)
  - DQ rules per table (nullability, ranges, formats)
  - Pre-processing validation gates
  - Data quality metrics (completeness %, validity %)

- **Data Classification** (new)
  - PII tags: SSN, email, phone, account
  - Sensitivity levels: Public / Internal / Confidential / Restricted
  - Encryption at rest: AES-256 for classified fields

- **Data Lineage** (new)
  - Track claim data origin: source document → extracted field → decision
  - Lineage graph in Neo4j
  - Audit query: "who touched field X in claim Y?"

#### **Layer 8: Observability**
- **Metrics** (Prometheus + Datadog)
  - Claims processed/hour, success rate, avg latency
  - Cost per claim, model spend by agent
  - Queue depth, worker utilization

- **Logging** (ELK / Datadog)
  - Structured JSON logs (claim_id, agent, turn, tool_name)
  - Log aggregation + searching
  - Compliance audit trail (immutable)

- **Tracing** (OpenTelemetry)
  - Distributed traces across API → Orchestrator → Agent → MCP
  - Span: each agent turn, each tool call, each DB query
  - Flame graphs for performance analysis

- **Alerting** (Slack / PagerDuty)
  - High error rate (>5% failed claims)
  - API latency (p95 > 10s)
  - Cost spike (>50% over budget)
  - Security: failed auth attempts, vault access

---

## Part 3: File-Level Implementation Plan

### Phase 1A: Foundation (Week 1-2)
**Goal**: Get async queuing, auth, and monitoring in place

#### New Files to Create:
```
claimflow-enterprise/
├── auth/
│   ├── __init__.py
│   ├── models.py           # User, Role, Permission SQLAlchemy models
│   ├── manager.py          # AuthManager (JWT, RBAC, secrets)
│   ├── dependencies.py     # FastAPI dependencies (require_role, require_claim_access)
│   └── schemas.py          # LoginRequest, TokenResponse Pydantic
│
├── queue/
│   ├── __init__.py
│   ├── task_queue.py       # Bull/Celery queue setup
│   ├── tasks.py            # async process_claim_task
│   └── worker.py           # Worker process entry point
│
├── observability/
│   ├── __init__.py
│   ├── telemetry.py        # OpenTelemetry setup
│   ├── metrics.py          # Prometheus metrics
│   ├── logging.py          # Structured JSON logging
│   └── tracer.py           # Distributed tracing context
│
├── data_governance/
│   ├── __init__.py
│   ├── quality.py          # DataQualityValidator class
│   ├── classification.py   # DataClassifier (PII detection)
│   ├── contracts.py        # Schema contracts
│   └── lineage.py          # DataLineageTracker
│
├── memory/
│   ├── __init__.py
│   ├── vector_store.py     # VectorStore (embeddings)
│   ├── cache.py            # RedisCache for hot patterns
│   └── retriever.py        # MemoryRetriever (query agent memory)
│
└── eval/
    ├── __init__.py
    ├── metrics.py          # ClaimEvaluator (accuracy, cost, latency)
    ├── datasets.py         # EvaluationDataset class
    └── harness.py          # Run evaluation suite
```

#### Files to Modify:
```
app/
├── config.py               # Add QUEUE_URL, VAULT_URL, TELEMETRY_* settings
├── main.py                 # Add lifespan: startup telemetry, queue worker
├── db/models.py            # Add User, Role, Permission, DataQualityScore models
└── api/
    ├── __init__.py         # CORS, logging middleware
    ├── auth.py (NEW)       # POST /auth/login, POST /auth/refresh
    ├── claims.py           # Add role checks, modify to queue claims
    ├── audit.py (NEW)      # GET /audit/logs, audit search
    └── admin.py (NEW)      # Admin endpoints

orchestrator/
├── claim_orchestrator.py   # Add tracing spans, memory retrieval
├── audit.py                # Add audit trail to auth/admin endpoints
└── mcp_adapter.py          # Add tracing to MCP calls
```

---

### Phase 1B: Data Governance (Week 2-3)
**Goal**: Quality gates, classification, lineage tracking

#### New Files:
```
data_governance/
├── quality_rules.json      # DQ rules per table (schema)
├── classification_rules.json # PII patterns, sensitivity levels
└── audit/
    ├── lineage_tracker.py  # Track data flow through claim
    └── compliance_log.py   # Immutable compliance audit
```

#### Enhancements:
- `app/db/models.py`: Add `data_quality_score`, `data_classification_tags` to Claim
- `orchestrator/claim_orchestrator.py`: Add DQ validation before/after each stage
- New middleware: `DataQualityGate` (blocks invalid claims)

---

### Phase 1C: Knowledge Graph & GraphRAG (Week 3-4)
**Goal**: Neo4j integration, policy reasoning, fraud patterns

#### New MCP Server:
```
mcp_servers/
├── graphrag_server.py      # GraphRAG server
│   ├── query_policy_graph()      # Find related policies
│   ├── check_coverage()          # Traverse coverage nodes
│   └── find_fraud_patterns()     # Similarity search on graph
│
└── mdm_server.py           # Master Data Management
    ├── get_customer()            # MDM lookup
    ├── get_policy()              # Policy master record
    └── validate_coverage()       # Policy validation with master data
```

#### Infrastructure:
- Neo4j Docker container (docker-compose update)
- Neo4j migration scripts (load policies, coverage, risks)
- Vector embeddings: policy text → Claude embedding → Pinecone

---

### Phase 1D: Agent Memory & Evaluation (Week 4-5)
**Goal**: Persistent agent knowledge, performance tracking

#### New Components:
```
agents/
├── memory.py               # AgentMemory class
├── evaluator.py            # AgentEvaluator (metrics collection)
└── [each agent].py         # Add memory retrieval to reasoning

eval/
├── benchmark_datasets.py   # 100 sample claims for A/B testing
├── run_evaluation.py       # Script to evaluate agent versions
└── comparison_report.py    # Generate evaluation report
```

---

### Phase 1E: Self-Healing & Resilience (Week 5-6)
**Goal**: Error recovery, retry logic, circuit breakers

#### New:
```
resilience/
├── __init__.py
├── retry_handler.py        # ExponentialBackoff, CircuitBreaker
├── error_recovery.py       # Common errors → remediation
└── dead_letter_queue.py    # Failed claims recovery

tests/
├── unit/
│   ├── test_auth.py
│   ├── test_queue.py
│   ├── test_dq.py
│   ├── test_memory.py
│   └── test_eval.py
├── integration/
│   ├── test_claim_flow.py
│   └── test_mcp_servers.py
└── e2e/
    └── test_claim_end_to_end.py
```

---

## Part 4: Priority Roadmap

### **P0 (Week 1-2) — Must Have for MVP+**
1. ✅ **Async Queuing** — Process claims in background
2. ✅ **RBAC** — Role-based access control (adjuster, supervisor, auditor)
3. ✅ **Secrets Management** — Remove API keys from docker-compose
4. ✅ **Observability** — OpenTelemetry + basic metrics
5. ✅ **Data Quality** — Validation gates before processing

**Acceptance**: Claims can be queued, users have roles, API keys are vaulted, logs are structured

### **P1 (Week 2-4) — Enterprise Features**
6. ✅ **GraphRAG** — Neo4j policy graph + reasoning
7. ✅ **Data Lineage** — Track claim data provenance
8. ✅ **Agent Memory** — Persistent memory across claims
9. ✅ **Evaluation Framework** — A/B testing agent versions
10. ✅ **MDM Server** — Master data management for policies/customers

**Acceptance**: Claims are enriched with policy relationships, agents learn from patterns, we can compare agent versions

### **P2 (Week 4-6) — Production Readiness**
11. ✅ **Self-Healing Pipelines** — Error recovery + retry logic
12. ✅ **Advanced Monitoring** — Datadog dashboards, alerting
13. ✅ **Load Testing** — Capacity planning (1000 claims/day)
14. ✅ **CI/CD** — GitHub Actions (lint, test, build, deploy)
15. ✅ **Documentation** — Architecture, API, runbooks

**Acceptance**: System handles 1000 claims/day, auto-recovers from errors, team can debug issues, can deploy confidently

---

## Part 5: Execution Strategy

### **Week-by-Week Timeline**

```
WEEK 1: Foundation
├─ Day 1-2: Auth Manager + RBAC (roles, permissions, JWT)
├─ Day 3-4: Queue Setup (Bull/Celery, async task)
├─ Day 5:   Observability (OTel, metrics, logging)
└─ Weekend: PR review, merge, test locally

WEEK 2: Data Governance
├─ Day 1-2: Data Quality Framework (validation rules)
├─ Day 3-4: Data Classification (PII detection)
├─ Day 5:   Lineage Tracking (data provenance)
└─ Weekend: Integration test, merge

WEEK 3: Knowledge Graph
├─ Day 1-2: Neo4j setup, schema, data loading
├─ Day 3-4: GraphRAG MCP server
├─ Day 5:   Policy reasoning in fraud/decision agents
└─ Weekend: E2E test, merge

WEEK 4: Agent Intelligence
├─ Day 1-2: Agent Memory (vector store, cache)
├─ Day 3-4: Evaluation Framework (datasets, metrics)
├─ Day 5:   A/B testing harness
└─ Weekend: Evaluation report, merge

WEEK 5: Resilience
├─ Day 1-2: Error Recovery (retry logic, circuit breakers)
├─ Day 3-4: Self-Healing (common error remediation)
├─ Day 5:   Dead-letter queue + recovery process
└─ Weekend: Chaos testing, merge

WEEK 6: Polish & Hardening
├─ Day 1-2: Load testing (1000 claims/day scenario)
├─ Day 3-4: CI/CD setup (GitHub Actions)
├─ Day 5:   Security hardening (secret rotation, encryption)
└─ Weekend: Final testing, documentation, release
```

---

## Part 6: File Structure Summary

### **By Layer** (post-implementation):

```
claimflow-enterprise/
│
├── app/                           # FastAPI application
│   ├── api/
│   │   ├── auth.py               # Login, token refresh
│   │   ├── claims.py             # Claim submission, status
│   │   ├── audit.py              # Audit log queries
│   │   └── admin.py              # Admin endpoints
│   ├── db/
│   │   ├── models.py             # SQLAlchemy ORM (+ User, Role, Perm)
│   │   ├── session.py            # Engine, session factory
│   │   └── migrations.py         # Alembic migrations
│   ├── config.py                 # Settings (+ new: queue, vault, telemetry)
│   ├── main.py                   # App factory
│   └── schemas.py                # Pydantic models
│
├── agents/                        # Agent classes
│   ├── base.py                   # ClaimState, ClauseAgent base
│   ├── [4 agents].py             # Intake, Policy, Fraud, Decision
│   ├── memory.py                 # AgentMemory class
│   └── evaluator.py              # Metrics collection
│
├── orchestrator/                 # Multi-agent orchestration
│   ├── claim_orchestrator.py     # Stage sequencing + tracing
│   ├── mcp_adapter.py            # MCP ↔ Tool bridging
│   └── audit.py                  # Audit logging
│
├── mcp_servers/                  # MCP implementations
│   ├── document_server.py        # Document parsing
│   ├── database_server.py        # DB CRUD
│   ├── rag_server.py             # Policy RAG
│   ├── graphrag_server.py        # Neo4j graph + reasoning
│   ├── mdm_server.py             # Master data management
│   └── crm_server.py             # Claimant history
│
├── auth/                         # Authentication & authorization
│   ├── models.py                 # User, Role, Permission ORM
│   ├── manager.py                # AuthManager (JWT, RBAC)
│   ├── dependencies.py           # FastAPI dependencies
│   └── schemas.py                # Pydantic auth models
│
├── queue/                        # Async task queue
│   ├── task_queue.py             # Bull/Celery setup
│   ├── tasks.py                  # process_claim_task, etc
│   └── worker.py                 # Worker process
│
├── data_governance/              # Data quality, classification, lineage
│   ├── quality.py                # DataQualityValidator
│   ├── classification.py         # DataClassifier
│   ├── lineage.py                # DataLineageTracker
│   ├── audit.py                  # Compliance audit logs
│   └── rules/
│       ├── quality_rules.json
│       └── classification_rules.json
│
├── memory/                       # Agent memory systems
│   ├── vector_store.py           # VectorStore (Pinecone, Weaviate)
│   ├── cache.py                  # RedisCache
│   └── retriever.py              # MemoryRetriever
│
├── observability/                # Telemetry, metrics, tracing
│   ├── telemetry.py              # OpenTelemetry setup
│   ├── metrics.py                # Prometheus metrics
│   ├── logging.py                # Structured logging
│   └── tracer.py                 # Distributed tracing
│
├── resilience/                   # Error recovery, resilience
│   ├── retry_handler.py          # Retry logic, circuit breakers
│   ├── error_recovery.py         # Error → remediation mapping
│   └── dead_letter_queue.py      # Failed claim recovery
│
├── eval/                         # Evaluation & metrics
│   ├── metrics.py                # ClaimEvaluator
│   ├── datasets.py               # Benchmark datasets
│   ├── harness.py                # Evaluation runner
│   └── reports.py                # Report generation
│
├── finops/                       # Cost tracking & optimization
│   ├── cost_tracker.py           # Per-claim, per-agent costs
│   └── optimizer.py              # Cost optimization suggestions
│
├── dashboard/                    # Streamlit UI
│   ├── streamlit_app.py          # Main dashboard
│   ├── pages/
│   │   ├── claims.py
│   │   ├── analytics.py
│   │   └── admin.py
│   └── components/
│       ├── claim_form.py
│       └── trace_viewer.py
│
├── tests/                        # Test suite
│   ├── unit/
│   │   ├── test_auth.py
│   │   ├── test_queue.py
│   │   └── test_*.py
│   ├── integration/
│   │   └── test_claim_flow.py
│   └── e2e/
│       └── test_end_to_end.py
│
├── infra/                        # Infrastructure
│   ├── docker/
│   │   ├── Dockerfile.api
│   │   ├── Dockerfile.dashboard
│   │   └── docker-compose.yml
│   ├── kubernetes/               # K8s manifests
│   │   ├── deployment.yaml
│   │   └── service.yaml
│   ├── ci-cd/
│   │   └── .github/workflows/
│   │       ├── test.yml
│   │       └── deploy.yml
│   └── terraform/                # IaC (optional)
│       └── main.tf
│
├── data/                         # Sample data
│   ├── policy_docs/              # Policy PDFs for RAG
│   ├── sample_claims.json        # Test data
│   └── neo4j_seed/               # Neo4j initial data
│
├── scripts/                      # Utility scripts
│   ├── init_db.py                # DB schema init
│   ├── load_policies.py          # Load policy docs + Neo4j
│   ├── generate_eval_report.py   # Evaluation reporting
│   └── load_test.py              # Load testing script
│
├── docs/                         # Documentation
│   ├── ARCHITECTURE.md           # System design
│   ├── API.md                    # API reference
│   ├── DEPLOYMENT.md             # Deployment guide
│   ├── RUNBOOKS.md               # Operational runbooks
│   └── SECURITY.md               # Security practices
│
├── requirements.txt              # Python dependencies
├── pyproject.toml                # Project config
├── .env.example                  # Environment template
└── README.md                     # Quick start
```

---

## Part 7: Key Implementation Decisions

### **1. Queue System: Bull (Node.js) vs Celery (Python)**
- **Decision**: Celery (Python)
  - **Why**: Existing Python stack, no Node.js dependency
  - **Tradeoff**: Celery can be complex; Bull is simpler but adds Node.js
  - **Implementation**: `queue/task_queue.py` uses Celery with Redis backend

### **2. Vector Database: Pinecone vs Weaviate vs Local**
- **Decision**: Weaviate (self-hosted in Docker)
  - **Why**: No external dependency, full control, free tier sufficient for MVP
  - **Tradeoff**: Self-managed ops; Pinecone is easier but adds cost
  - **Implementation**: Weaviate Docker container in docker-compose.yml

### **3. Knowledge Graph: Neo4j vs RDF/Triplestore**
- **Decision**: Neo4j
  - **Why**: Industry standard, Cypher is powerful, great tooling
  - **Tradeoff**: Another database to manage
  - **Implementation**: Neo4j Docker + Python driver (neo4j)

### **4. Observability: Custom vs Datadog vs New Relic**
- **Decision**: OpenTelemetry (self-hosted initially, migrate to Datadog at scale)
  - **Why**: Vendor-agnostic, open-source, can start free
  - **Tradeoff**: More setup initially; Datadog is easier but pricy
  - **Implementation**: `observability/telemetry.py` with OTel SDK

### **5. Secrets: AWS Secrets Manager vs HashiCorp Vault vs 1Password**
- **Decision**: Environment-based (dev/test/prod)
  - **Dev**: `.env` file
  - **Test**: In-memory mock vault
  - **Prod**: AWS Secrets Manager (via boto3)
  - **Why**: Flexibility, no vendor lock-in
  - **Implementation**: `auth/manager.py` with pluggable vault adapter

### **6. Testing Strategy: Synthetic vs Real Data**
- **Decision**: Mixed
  - **Unit**: Synthetic data (mocks)
  - **Integration**: Small real dataset (10 claims)
  - **E2E**: Full scenario (submit → decision)
  - **Load test**: 1000 synthetic claims/day scenario
  - **Implementation**: `tests/` with fixtures and factories

---

## Part 8: Success Metrics

### **P0 Metrics (Week 1-2)**
- [ ] Auth system: 100% API endpoints protected
- [ ] RBAC: 3+ roles (adjuster, supervisor, auditor) with distinct permissions
- [ ] Secrets: 0 API keys in version control
- [ ] Queue: Claims processed async, can handle 50 concurrent claims
- [ ] Observability: All API endpoints traced, <5s p95 latency

### **P1 Metrics (Week 2-4)**
- [ ] GraphRAG: 95%+ policy coverage (all policies in graph)
- [ ] Agent Memory: 10%+ improvement in fraud detection F1 score
- [ ] Lineage: 100% of claim fields have lineage recorded
- [ ] Evaluation: A/B test report shows winner with p<0.05

### **P2 Metrics (Week 4-6)**
- [ ] Load: System stable at 1000 claims/day
- [ ] Resilience: <1% claim failure rate after auto-recovery
- [ ] Cost: Cost/claim tracked, 20% improvement with optimizations
- [ ] Coverage: >80% test coverage, all critical paths covered
- [ ] Documentation: Complete runbooks for on-call engineers

---

## Part 9: Proof Pack (Hackathon Ready)

### **Artifacts to Create:**

1. **Demo Video** (3 min)
   - Submit claim → see real-time agent reasoning → decision made
   - Show GraphRAG policy lookup
   - Show evaluation metrics (agent improved by X%)

2. **Architecture Diagram**
   - High-res PNG with all components
   - Data flow: claim → orchestrator → agents → DB
   - Integration points: MCP servers, Neo4j, Redis

3. **Performance Report**
   - Cost analysis: cost/claim before/after
   - Latency: p50, p95, p99 over time
   - Accuracy: fraud detection F1, approval rate vs baseline

4. **Security Audit Report**
   - PII detection: % of fields classified
   - Encryption: all sensitive fields encrypted
   - Access control: RBAC coverage

5. **Evaluation Results**
   - Agent A vs Agent B comparison
   - Dataset: 100 claims with ground truth decisions
   - Metrics: accuracy, precision, recall, latency, cost

6. **Deployment Runbook**
   - Step-by-step: clone → docker-compose up → test
   - Troubleshooting guide for common issues
   - Monitoring dashboard link

7. **API Reference**
   - Auto-generated from OpenAPI spec
   - Example requests/responses
   - Rate limits, authentication

8. **Query Examples**
   - "Show me all claims for customer X"
   - "Find fraud patterns in Q3 claims"
   - "Which agents improved this month?"

---

## Next Steps

1. **Start with P0**: This week, implement auth, queue, observability
2. **Track progress**: Use this doc as source of truth
3. **Weekly reviews**: Demo progress, adjust roadmap if needed
4. **Get feedback**: Show working system weekly to stakeholders

---

**Document Owner**: ClaimFlow AI Team  
**Last Updated**: 2026-08-04  
**Next Review**: 2026-08-11
