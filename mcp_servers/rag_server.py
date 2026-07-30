#!/usr/bin/env python3
"""
MCP Server: RAG (Retrieval-Augmented Generation)
Provides policy document search and retrieval using chromadb.

Run standalone: python mcp_servers/rag_server.py
"""

import os
import glob
from typing import Optional
from mcp.server.fastmcp import FastMCP

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
except ImportError:
    chromadb = None

# Initialize FastMCP server
server = FastMCP("rag-server", "1.0.0")

# Initialize Chroma (persistent client in current directory)
if chromadb:
    chroma_client = chromadb.Client(
        ChromaSettings(
            chroma_db_impl="duckdb+parquet",
            persist_directory="./chroma_db",
            anonymized_telemetry=False,
        )
    )
else:
    chroma_client = None

# Track whether we've seeded the collection
_seeded = False


def seed_policy_documents():
    """
    Load policy documents from data/policy_docs/*.txt or .md
    into the Chroma collection for RAG.
    """
    global _seeded
    if _seeded or not chroma_client:
        return

    try:
        # Get or create collection
        collection = chroma_client.get_or_create_collection(
            name="policies",
            metadata={"hnsw:space": "cosine"},
        )

        # Load policy documents
        policy_dir = "data/policy_docs"
        if not os.path.exists(policy_dir):
            os.makedirs(policy_dir, exist_ok=True)
            # Create a sample policy file
            sample_policy = """ClaimFlow Insurance Policy - Comprehensive Coverage

Coverage Types:
- Collision Damage: Up to $50,000
- Liability: Up to $100,000
- Medical Payments: Up to $5,000
- Uninsured Motorist: Up to $50,000

Incident Types Covered:
- Vehicle accidents and collisions
- Weather-related damage (hail, flood, wind)
- Theft and vandalism
- Animal strikes
- Glass damage

Deductibles:
- Collision: $500 standard, $250 if full coverage
- Comprehensive: $250 standard

Exclusions:
- Mechanical or electrical breakdown
- Wear and tear
- Intentional damage
- Racing or speed contests
- Use for business (except commute)

Policy Limits:
- Maximum coverage: $250,000 per incident
- Annual aggregate: $1,000,000

Filing Requirements:
- Report within 30 days of incident
- Provide police report for theft
- Submit receipts for personal property damage
- Allow adjuster inspection
"""
            with open(os.path.join(policy_dir, "sample_policy.txt"), "w") as f:
                f.write(sample_policy)

        # Load all policy documents
        patterns = [
            os.path.join(policy_dir, "*.txt"),
            os.path.join(policy_dir, "*.md"),
        ]
        policy_files = []
        for pattern in patterns:
            policy_files.extend(glob.glob(pattern))

        if not policy_files and os.path.exists(policy_dir):
            # Fallback: read the sample we just created
            policy_files = glob.glob(os.path.join(policy_dir, "*.txt"))

        for policy_file in policy_files:
            try:
                with open(policy_file, "r", encoding="utf-8") as f:
                    content = f.read()

                filename = os.path.basename(policy_file)
                # Split into chunks (simple by paragraph)
                chunks = [c.strip() for c in content.split("\n\n") if c.strip()]

                for i, chunk in enumerate(chunks):
                    doc_id = f"{filename}:chunk:{i}"
                    collection.add(
                        ids=[doc_id],
                        documents=[chunk],
                        metadatas=[{"filename": filename, "chunk": i}],
                    )

            except Exception as e:
                print(f"Error loading policy file {policy_file}: {e}")

        _seeded = True

    except Exception as e:
        print(f"Warning: Could not seed policy documents: {e}")
        _seeded = True


@server.tool()
def search_policy_docs(query: str, top_k: int = 3) -> dict:
    """
    Search policy documents using semantic similarity.
    Returns the most relevant policy excerpts.
    """
    if not chroma_client:
        return {
            "status": "error",
            "message": "RAG not configured (chromadb not available)",
        }

    # Ensure documents are seeded
    seed_policy_documents()

    try:
        collection = chroma_client.get_or_create_collection(
            name="policies",
            metadata={"hnsw:space": "cosine"},
        )

        # Query the collection
        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, 5),
        )

        if not results or not results["documents"] or not results["documents"][0]:
            return {
                "status": "success",
                "query": query,
                "results": [],
                "message": "No matching policy documents found",
            }

        # Format results
        formatted_results = []
        for i, (doc, metadata, distance) in enumerate(
            zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        ):
            formatted_results.append({
                "rank": i + 1,
                "source": metadata.get("filename", "unknown"),
                "excerpt": doc[:200] + "..." if len(doc) > 200 else doc,
                "full_text": doc,
                "relevance_score": 1 - distance,  # Convert distance to similarity
            })

        return {
            "status": "success",
            "query": query,
            "results": formatted_results,
            "count": len(formatted_results),
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Search failed: {str(e)}",
        }


@server.tool()
def list_policy_documents() -> dict:
    """
    List all indexed policy documents.
    """
    if not chroma_client:
        return {
            "status": "error",
            "message": "RAG not configured",
        }

    try:
        collection = chroma_client.get_or_create_collection(
            name="policies",
            metadata={"hnsw:space": "cosine"},
        )

        # Get all metadata
        all_data = collection.get(include=["metadatas"])

        if not all_data["metadatas"]:
            return {
                "status": "success",
                "documents": [],
            }

        # Group by filename
        unique_files = {}
        for metadata in all_data["metadatas"]:
            filename = metadata.get("filename", "unknown")
            if filename not in unique_files:
                unique_files[filename] = 0
            unique_files[filename] += 1

        return {
            "status": "success",
            "documents": [
                {"filename": name, "chunks": count}
                for name, count in unique_files.items()
            ],
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }


if __name__ == "__main__":
    server.run()
