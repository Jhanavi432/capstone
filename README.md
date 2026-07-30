# ClaimFlow AI

A production-grade, multi-agent insurance claims processing platform powered by Claude AI, MCP servers, and Postgres.

```
📋 Submit Claim → 🤖 4-Stage Agent Loop → 📊 Decision Made
```

## Overview

ClaimFlow AI automates insurance claim processing through a coordinated team of specialized agents:

1. **Intake Agent** — Extracts claimant, policy, and incident information
2. **Policy Validation Agent** — Verifies coverage using RAG policy search
3. **Fraud Risk Agent** — Assesses fraud risk and red flags
4. **Decision Agent** — Makes final approval/denial decision

Each agent has access to MCP-backed tools:
- **Document Server** — Parse and extract claim documents
- **Database Server** — Store and retrieve claim data
- **RAG Server** — Search policy documents semantically

All decisions are fully audited with turn-by-turn traces.

## Quick Start

### Prerequisites
- Docker & Docker Compose
- ANTHROPIC_API_KEY environment variable set

### Run Locally (Recommended)

```bash
cd infra/docker

# Copy .env template
cp ../../.env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Start all services
docker-compose up --build
```

Once running:
- **API**: http://localhost:8000 (FastAPI)
- **Dashboard**: http://localhost:8501 (Streamlit)
- **Postgres**: localhost:5432 (claimflow/claimflow)

### Test with curl

```bash
# Health check
curl http://localhost:8000/health

# Submit a claim
curl -X POST http://localhost:8000/claims \
  -H "Content-Type: application/json" \
  -d '{
    "claimant_name": "John Doe",
    "claimant_email": "john@example.com",
    "policy_number": "POL-12345",
    "incident_description": "Car accident on Main St",
    "claim_amount": 5000,
    "incident_date": "2024-08-01",
    "incident_location": "Main and Oak"
  }'

# Get claim status
curl http://localhost:8000/claims/{claim_id}

# Get claim audit log
curl http://localhost:8000/claims/{claim_id}/audit

# List all claims
curl http://localhost:8000/claims
```

## Architecture

### Directory Structure

```
AI-agent/
├── agent_framework.py       # Tool/Agent/Turn/ToolStatus (reused)
├── claude_framework.py      # Claude API ReAct loop (reused)
│
├── app/                     # FastAPI backend
│   ├── main.py              # App factory + MCP startup
│   ├── config.py            # Settings
│   ├── schemas.py           # Pydantic models
│   ├── api/
│   │   ├── health.py
│   │   └── claims.py        # Claim endpoints
│   └── db/
│       ├── models.py        # SQLAlchemy ORM
│       └── session.py       # Engine/session
│
├── agents/                  # Specialized agent subclasses
│   ├── base.py              # ClaimState + finalize-tool factory
│   ├── intake_agent.py
│   ├── policy_validation_agent.py
│   ├── fraud_risk_agent.py
│   └── decision_agent.py
│
├── orchestrator/            # Multi-agent orchestration
│   ├── claim_orchestrator.py  # Runs 4 agents in sequence
│   ├── mcp_adapter.py         # MCP ← → Tool bridging
│   └── audit.py               # Postgres + JSONL audit logging
│
├── mcp_servers/             # Real MCP stdio servers
│   ├── document_server.py    # parse_claim_document, list_documents
│   ├── database_server.py    # CRUD + audit log ops
│   └── rag_server.py         # search_policy_docs via chromadb
│
├── dashboard/               # Streamlit UI
│   ├── streamlit_app.py     # Extended from original
│   ├── api_client.py        # FastAPI client
│   └── components/          # Claim form, trace viewer, metrics
│
├── db_init/
│   └── schema.sql           # Postgres DDL
│
├── infra/docker/
│   ├── Dockerfile.api
│   ├── Dockerfile.dashboard
│   └── docker-compose.yml
│
├── tests/                   # Unit tests
├── data/policy_docs/        # Sample policies for RAG
└── legacy/                  # Archived prototypes
```

### Data Model

**claims** — main claim record
- claim_number, status, claimant_name, policy_number, incident_description
- coverage_valid, coverage_limit, coverage_deductible, coverage_details (jsonb)
- risk_score, risk_flags (jsonb)
- decision (approved/denied/pending), decision_amount, decision_rationale

**claim_documents** — uploaded claim files
- filename, document_type, storage_path, extracted_text, extracted_fields (jsonb)

**audit_log** — every tool call and decision
- claim_id, agent_name, turn_number, tool_name, tool_args, tool_status, tool_result, agent_thought

**claim_state_snapshots** — state after each stage (for dashboard + resumability)
- claim_id, stage, state_json (jsonb)

## API Reference

### POST /claims
Submit a new claim and start processing.

**Request:**
```json
{
  "claimant_name": "string",
  "claimant_email": "string (optional)",
  "policy_number": "string",
  "incident_description": "string",
  "claim_amount": 5000.00,
  "incident_date": "2024-08-01 (optional)",
  "incident_location": "string (optional)"
}
```

**Response:** ClaimResponse (includes claim_id, status, all extracted fields, decision)

### GET /claims
List all claims (paginated).

**Query params:**
- `skip`: int (default 0)
- `limit`: int (default 50)

### GET /claims/{claim_id}
Retrieve a specific claim.

### GET /claims/{claim_id}/audit
Get the full audit log (tool calls, decisions, trace) for a claim.

### GET /health
Health check (MCP servers status).

## Configuration

Create a `.env` file from `.env.example`:

```bash
cp .env.example .env
```

**Required:**
- `ANTHROPIC_API_KEY` — Claude API key from https://console.anthropic.com/keys

**Optional:**
- `CLAUDE_MODEL` — Model to use (default: claude-sonnet-5)
- `DATABASE_URL` — Postgres DSN (default: postgresql://claimflow:claimflow@localhost:5432/claimflow)
- `DEBUG` — Enable debug logging (default: false)

## Testing

### Unit Tests

```bash
pip install -r requirements.txt
pytest tests/
```

Tests cover:
- MCP adapter (tool wrapping)
- Claim orchestrator (stage sequencing)
- ClaimState validation

### Manual Testing

1. **Start the system:** `docker-compose up`
2. **Submit a claim** via dashboard or curl
3. **Watch the trace** — each agent's reasoning is logged in real-time
4. **Query the audit log** to see every tool call
5. **Verify Postgres** — inspect claims, audit_log, claim_state_snapshots tables

## Phase 1 Roadmap (Not in Phase 0 MVP)

- **CRM MCP Server** — claimant history and prior claims lookups
- **Analytics MPC Server** — claims-by-status, payout trends, fraud flags
- **RBAC** — adjuster/supervisor/auditor roles with FastAPI dependencies
- **OpenTelemetry** — distributed tracing for production observability
- **Kubernetes** — orchestrate workers, databases, and MCP servers at scale
- **CI/CD** — GitHub Actions for lint, test, build, deploy

## Development

### Add a New Tool to an Agent

1. Create a handler function returning a dict
2. Wrap in an MCP server or define as an agent-local Tool
3. Add to the agent's tools list

### Add a New Agent Stage

1. Create `agents/new_stage_agent.py` subclass of ClaudeAgent
2. Add to the orchestrator's `run_claim()` sequence
3. Define stage-specific tools

### Run Without Docker

```bash
# Install dependencies
pip install -r requirements.txt

# Set env vars
export ANTHROPIC_API_KEY=sk-...
export DATABASE_URL=postgresql://user:pass@localhost:5432/claimflow

# Start Postgres separately (or use 'docker run postgres:15')
# Then run:
python -m uvicorn app.main:app --reload
streamlit run dashboard/streamlit_app.py
```

## Reused Patterns from Prototype

This system builds on proven patterns from the original AI-agent prototype:

- **Tool & Agent classes** (`agent_framework.py`) — no rewrite, just extended
- **ReAct loop** (`claude_framework.py`) — same reason→act→observe cycle
- **Validation & metrics** — same Turn tracking and success rate calculations
- **Simulated vs real LLM** — SimulatedLLM still available for testing

See `legacy/README.md` for the original prototype and `legacy/docs/LEARNING.md` for agent concepts.

## Troubleshooting

### "Database not available"
- Ensure Postgres container is running: `docker-compose ps`
- Check DATABASE_URL in .env

### "ANTHROPIC_API_KEY not set"
- Set it in `.env` and rebuild: `docker-compose up --build`

### MCP server fails to launch
- Check the server logs: `docker-compose logs api`
- Ensure `mcp` package is installed: `pip install -r requirements.txt`

### Claim processing hangs
- Check API logs: `docker-compose logs api`
- Verify Claude API access: try the health endpoint first

## License

MIT. Build on it! 🚀

## Questions?

See the original learning materials in `legacy/docs/LEARNING.md` for deep dives on agent concepts, tool schemas, and the ReAct loop.
