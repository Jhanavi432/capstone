"""
ClaimFlow AI FastAPI Backend

Runs the FastAPI server with:
- MCP server initialization (document, database, rag)
- Orchestrator setup
- All API endpoints
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.session import engine
from app.db.models import Base
from app.api import health, claims
from orchestrator.mcp_adapter import MCPToolBridge, DOCUMENT_SERVER_TOOLS, DATABASE_SERVER_TOOLS, RAG_SERVER_TOOLS
from orchestrator.claim_orchestrator import ClaimOrchestrator
from orchestrator.audit import AuditLogger

# Global instances
mcp_bridge: MCPToolBridge = None
orchestrator: ClaimOrchestrator = None
audit_logger: AuditLogger = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context: startup and shutdown logic.
    Initializes MCP servers, orchestrator, and audit logger.
    """
    global mcp_bridge, orchestrator, audit_logger

    # --- STARTUP ---
    print("🚀 ClaimFlow AI Backend Starting...")

    # Create database tables
    print("  📊 Creating database schema...")
    Base.metadata.create_all(bind=engine)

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
            # Build tools for this server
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
        model=settings.claude_model,
        model_type="claude",
    )

    # Register orchestrator with claims API
    claims.set_orchestrator(orchestrator)

    print("✅ ClaimFlow AI Backend Ready!")
    print(f"   API: http://{settings.api_host}:{settings.api_port}")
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

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router)
app.include_router(claims.router)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "ClaimFlow AI",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level="info",
    )
