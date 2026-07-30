# Legacy Files

This directory contains the original prototype implementation of the AI-agent project before transformation into **ClaimFlow AI**.

## What's here

### Prototype Scripts
- `h1_logistics.py` - Logistics agent demo (simulated LLM)
- `h2_insurance.py` - Insurance agent demo (simulated LLM)
- `h3_banking.py` - Banking agent demo (simulated LLM, ReAct loop showcase)
- `claude_h1_logistics.py` - Logistics agent (Claude API)
- `claude_h2_insurance.py` - Insurance agent (Claude API)
- `claude_h3_banking.py` - Banking agent (Claude API)

### MCP Integration (Legacy)
- `mcp_server_agents.py` - Hand-rolled stdio JSON-line protocol (pre-dated real MCP SDK usage)
- `claude_desktop_config.json` - Claude Desktop MCP configuration

### Documentation
- `docs/` - Original learning materials and guides for the prototype system

## Why archived

The prototype served as a learning foundation for building the real ClaimFlow AI system:
- Demonstrated the ReAct (Reason+Act) agent loop pattern
- Showed tool definition, validation, and schema handling
- Provided Claude/Gemini integration examples

ClaimFlow AI builds on these patterns but adds:
- **Real MCP servers** using the official `mcp` Python SDK (Streamable HTTP/stdio)
- **Multi-agent orchestration** (4 specialized agents coordinating on a claim)
- **Postgres-backed persistence** (claims, audit logs, state snapshots)
- **FastAPI backend** with claim lifecycle APIs
- **Production-grade infra** (Docker Compose, tests, audit logging, RBAC roadmap)

## If you need the old code

All history is preserved in git. The original files can be restored from commit history if needed:
```bash
git log --follow -- legacy/h1_logistics.py   # see changes over time
git show HEAD~5:h1_logistics.py               # view at a prior commit
```

## Learning resource

The files in `docs/` remain useful introductions to the agent concepts (Tool, Agent, Turn, ReAct loop, metrics) that ClaimFlow AI is built on. See `LEARNING.md` in the root.
