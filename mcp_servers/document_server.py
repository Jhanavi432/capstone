#!/usr/bin/env python3
"""
MCP Server: Document Processing
Provides tools for parsing claim documents and extracting fields.
Uses FastMCP (mcp SDK) for easy tool definition and stdio transport.

Run standalone: python mcp_servers/document_server.py
"""

import re
import json
from typing import Any
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
server = FastMCP("document-server", "1.0.0")

# In-memory mock storage of documents per claim
DOCUMENTS = {
    "CLM-001": [
        {
            "id": "DOC-001",
            "filename": "incident_photo.jpg",
            "type": "photo",
            "content": "Photo of damaged car from accident on Main St",
        },
        {
            "id": "DOC-002",
            "filename": "police_report.pdf",
            "type": "police_report",
            "content": "Police Report #2024-08-001: Car accident at intersection of Main and Oak. Two vehicles involved. No injuries reported. Officer Johnson at scene.",
        },
    ],
}


def extract_fields_from_text(text: str) -> dict:
    """
    Simple heuristic extraction of common claim-related fields.
    In production, this would use real NLP/OCR.
    """
    fields = {}

    # Extract dates (simple pattern)
    date_pattern = r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}"
    dates = re.findall(date_pattern, text)
    if dates:
        fields["dates_found"] = dates

    # Extract dollar amounts
    amount_pattern = r"\$[\d,]+\.?\d*"
    amounts = re.findall(amount_pattern, text)
    if amounts:
        fields["amounts_found"] = amounts

    # Extract keywords
    keywords = {
        "accident": re.search(r"accident", text, re.IGNORECASE) is not None,
        "damage": re.search(r"damage", text, re.IGNORECASE) is not None,
        "injury": re.search(r"injury|injured", text, re.IGNORECASE) is not None,
        "police": re.search(r"police|officer", text, re.IGNORECASE) is not None,
        "report": re.search(r"report", text, re.IGNORECASE) is not None,
    }
    fields["keywords"] = {k: v for k, v in keywords.items() if v}

    return fields


@server.tool()
def parse_claim_document(claim_id: str, document_id: str) -> dict:
    """
    Parse and extract fields from a claim document.
    Returns extracted text and structured fields.
    """
    if claim_id not in DOCUMENTS:
        return {
            "status": "error",
            "message": f"Claim {claim_id} not found",
        }

    docs = DOCUMENTS[claim_id]
    doc = next((d for d in docs if d["id"] == document_id), None)
    if not doc:
        return {
            "status": "error",
            "message": f"Document {document_id} not found for claim {claim_id}",
        }

    extracted = extract_fields_from_text(doc["content"])

    return {
        "status": "success",
        "document_id": document_id,
        "filename": doc["filename"],
        "document_type": doc["type"],
        "extracted_text": doc["content"],
        "extracted_fields": extracted,
    }


@server.tool()
def list_documents(claim_id: str) -> dict:
    """
    List all documents attached to a claim.
    """
    if claim_id not in DOCUMENTS:
        return {
            "status": "success",
            "claim_id": claim_id,
            "documents": [],
        }

    docs = DOCUMENTS[claim_id]
    return {
        "status": "success",
        "claim_id": claim_id,
        "documents": [
            {
                "id": d["id"],
                "filename": d["filename"],
                "type": d["type"],
            }
            for d in docs
        ],
    }


@server.tool()
def mock_upload_document(claim_id: str, filename: str, document_type: str, content: str) -> dict:
    """
    Mock: simulate uploading a document for testing.
    In production, this would handle actual file uploads to cloud storage.
    """
    if claim_id not in DOCUMENTS:
        DOCUMENTS[claim_id] = []

    doc_id = f"DOC-{len(DOCUMENTS[claim_id]) + 1:03d}"
    DOCUMENTS[claim_id].append({
        "id": doc_id,
        "filename": filename,
        "type": document_type,
        "content": content,
    })

    return {
        "status": "success",
        "message": f"Document uploaded successfully",
        "document_id": doc_id,
        "claim_id": claim_id,
    }


if __name__ == "__main__":
    # Run the MCP server over stdio
    server.run()
