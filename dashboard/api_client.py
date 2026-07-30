"""Simple API client for FastAPI backend"""

import requests
import os
from typing import Optional, List, Dict, Any


class ClaimFlowAPIClient:
    """Client for ClaimFlow API"""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or os.getenv("API_BASE_URL", "http://localhost:8000")

    def health(self) -> Dict[str, Any]:
        """Check API health"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def submit_claim(self, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a new claim"""
        try:
            response = requests.post(
                f"{self.base_url}/claims",
                json=claim_data,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def get_claim(self, claim_id: str) -> Dict[str, Any]:
        """Get a specific claim"""
        try:
            response = requests.get(
                f"{self.base_url}/claims/{claim_id}",
                timeout=5,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def list_claims(self, skip: int = 0, limit: int = 50) -> Dict[str, Any]:
        """List all claims"""
        try:
            response = requests.get(
                f"{self.base_url}/claims",
                params={"skip": skip, "limit": limit},
                timeout=5,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def get_claim_audit(self, claim_id: str) -> List[Dict[str, Any]]:
        """Get audit log for a claim"""
        try:
            response = requests.get(
                f"{self.base_url}/claims/{claim_id}/audit",
                timeout=5,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return []
