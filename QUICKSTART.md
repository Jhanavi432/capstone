# ClaimFlow AI — Quick Start Guide

## 🚀 Fastest Way to Run (3 minutes)

### Option 1: Docker (Recommended)

```bash
# 1. Set up environment
cp .env.example .env
# Edit .env: add your ANTHROPIC_API_KEY

# 2. Start everything
cd infra/docker
docker-compose up --build
```

Then open:
- **Dashboard:** http://localhost:8501
- **API Docs:** http://localhost:8000/docs
- **Database:** localhost:5432 (claimflow/claimflow)

### Option 2: Run Script (Auto-detects Docker)

```bash
cp .env.example .env
# Edit .env: add your ANTHROPIC_API_KEY

./run.sh
```

### Option 3: Local Python (Requires Postgres)

```bash
# Install dependencies
pip install -r requirements.txt

# Start Postgres separately (e.g., Docker or local)
# Then run:
python -m uvicorn app.main:app --reload
```

In another terminal:
```bash
streamlit run dashboard/streamlit_app.py
```

## 📊 Using the Dashboard

1. **Dashboard opens at http://localhost:8501**

2. **Submit a Claim** tab:
   - Fill in claimant name, policy number, incident details
   - Click "Submit Claim & Start Processing"
   - Watch as 4 agents process it end-to-end

3. **View Claims** tab:
   - See all submitted claims
   - View summary statistics (approved, denied, pending)

4. **Claim Details** tab:
   - Enter a claim ID
   - See full policy assessment, fraud risk score, final decision
   - **View the full agent trace** — every tool call each agent made

5. **System Health** tab:
   - Check API and database status
   - View financial metrics

## 🧪 Test with curl

```bash
# Health check
curl http://localhost:8000/health

# Submit a claim
curl -X POST http://localhost:8000/claims \
  -H "Content-Type: application/json" \
  -d '{
    "claimant_name": "Jane Smith",
    "policy_number": "POL-99999",
    "incident_description": "Water damage from burst pipe",
    "claim_amount": 3500
  }'

# Get claim details (replace CLAIM_ID)
curl http://localhost:8000/claims/{CLAIM_ID}

# Get audit log (see every agent decision)
curl http://localhost:8000/claims/{CLAIM_ID}/audit

# List all claims
curl http://localhost:8000/claims
```

## 🛠️ Using Make Commands

```bash
# See all commands
make help

# Install dependencies
make install

# Docker commands
make docker-up       # Start
make docker-down     # Stop
make docker-logs     # View logs

# Local development
make api             # Run FastAPI only
make dashboard       # Run Streamlit only
make test            # Run unit tests
make clean           # Remove temp files
```

## 📖 What's Happening Behind the Scenes?

When you submit a claim, it flows through 4 agents:

```
1. INTAKE AGENT
   ↓
   Extracts: claimant, policy, incident info
   
2. POLICY VALIDATION AGENT
   ↓
   Checks: RAG server → searches policy documents
   Result: coverage_valid, coverage_limit, deductible
   
3. FRAUD RISK AGENT
   ↓
   Queries: Database server → prior claims history
   Result: risk_score, fraud_flags
   
4. DECISION AGENT
   ↓
   Synthesizes all data → makes final decision
   Result: approved/denied/pending + amount
```

Every tool call is logged to the audit table. **View the audit trace in the "Claim Details" tab.**

## 🔧 Configuration

Edit `.env` to change:

```bash
ANTHROPIC_API_KEY=sk-...              # Required: Claude API key
CLAUDE_MODEL=claude-sonnet-5          # Optional: which Claude model
DATABASE_URL=postgresql://...         # Optional: Postgres connection
API_BASE_URL=http://localhost:8000   # Optional: API endpoint for dashboard
DEBUG=false                           # Optional: enable debug logging
```

## ❌ Troubleshooting

### "API is offline"
- Check Docker: `docker-compose ps`
- Check logs: `make docker-logs`
- Verify ANTHROPIC_API_KEY is set

### "Database connection failed"
- Postgres must be running before API starts
- Docker version: containers start in order automatically
- Local version: start Postgres first, then API

### "MCP server failed"
- This is a warning during startup, usually OK
- The system falls back to mocked tools
- Check `docker-compose logs api` for details

### Claim processing hangs
- Check API health: `curl http://localhost:8000/health`
- Verify Claude API access: test in isolation
- Check logs: `make docker-logs`

## 📚 Learn More

- **Full README:** See [README.md](README.md)
- **Architecture:** See [README.md#architecture](README.md#architecture)
- **API Reference:** See [README.md#api-reference](README.md#api-reference)
- **Agent Concepts:** See [legacy/docs/LEARNING.md](legacy/docs/LEARNING.md)

## 🎯 Next Steps

1. ✅ Get a claim submitted and processed
2. ✅ View the agent trace in "Claim Details"
3. ✅ Experiment with different claim scenarios
4. ✅ Check Docker Compose logs to see agent reasoning
5. 💡 Modify agent prompts in `agents/` to change behavior

---

**Questions?** See README.md or check the legacy prototypes in `legacy/` for learning materials.
