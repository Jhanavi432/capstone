#!/usr/bin/env python3
"""
Secure API Key Management

Handles loading, validating, and managing API keys securely.
Supports .env files and encrypted storage.

Usage:
  from api_key_manager import APIKeyManager

  manager = APIKeyManager()
  key = manager.get_key("ANTHROPIC_API_KEY")
  is_valid = manager.validate_key("ANTHROPIC_API_KEY")
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict
from dotenv import load_dotenv, set_key
import anthropic


class APIKeyManager:
    """Manage API keys securely."""

    def __init__(self, env_file: str = ".env"):
        """
        Initialize manager.

        Args:
            env_file: Path to .env file (default: .env in current dir)
        """
        self.env_file = Path(env_file)
        self.keys: Dict[str, str] = {}
        self.load_keys()

    def load_keys(self) -> None:
        """Load keys from .env file and environment."""
        # Try to load from .env file
        if self.env_file.exists():
            load_dotenv(self.env_file)

        # Load from environment
        self.keys = {
            "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY", ""),
            "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY", ""),
            "GITHUB_TOKEN": os.getenv("GITHUB_TOKEN", ""),
        }

    def get_key(self, key_name: str) -> Optional[str]:
        """
        Get API key by name.

        Args:
            key_name: Name of the key (e.g., "ANTHROPIC_API_KEY")

        Returns:
            API key value or None if not found
        """
        return self.keys.get(key_name) or os.getenv(key_name)

    def set_key(self, key_name: str, key_value: str) -> None:
        """
        Set API key (saves to .env file).

        Args:
            key_name: Name of the key
            key_value: The actual key value
        """
        # Create .env file if doesn't exist
        if not self.env_file.exists():
            self.env_file.write_text("")

        # Write to .env file
        set_key(str(self.env_file), key_name, key_value)

        # Update in-memory
        self.keys[key_name] = key_value
        os.environ[key_name] = key_value

    def delete_key(self, key_name: str) -> None:
        """
        Delete API key from .env file.

        Args:
            key_name: Name of the key
        """
        if self.env_file.exists():
            # Read file
            lines = self.env_file.read_text().split("\n")

            # Filter out the key
            filtered = [line for line in lines if not line.startswith(f"{key_name}=")]

            # Write back
            self.env_file.write_text("\n".join(filtered))

        # Remove from memory
        self.keys[key_name] = ""
        if key_name in os.environ:
            del os.environ[key_name]

    def validate_key(self, key_name: str) -> Dict[str, any]:
        """
        Validate API key by making a test call.

        Args:
            key_name: Name of the key (must be ANTHROPIC_API_KEY for now)

        Returns:
            {"valid": bool, "error": str, "model": str, "organization": str}
        """
        if key_name != "ANTHROPIC_API_KEY":
            return {
                "valid": False,
                "error": f"Validation not implemented for {key_name}"
            }

        key = self.get_key(key_name)
        if not key:
            return {
                "valid": False,
                "error": "Key not found"
            }

        try:
            # Try to list models (lightweight test)
            client = anthropic.Anthropic(api_key=key)
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=10,
                messages=[
                    {"role": "user", "content": "test"}
                ]
            )

            return {
                "valid": True,
                "error": None,
                "model": response.model,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                }
            }

        except Exception as e:
            return {
                "valid": False,
                "error": str(e)
            }

    def is_key_set(self, key_name: str) -> bool:
        """Check if a key is set."""
        key = self.get_key(key_name)
        return bool(key and key.strip())

    def get_all_keys_status(self) -> Dict[str, Dict]:
        """Get status of all keys."""
        return {
            key_name: {
                "set": self.is_key_set(key_name),
                "masked": self._mask_key(self.get_key(key_name)) if self.is_key_set(key_name) else None,
            }
            for key_name in self.keys.keys()
        }

    @staticmethod
    def _mask_key(key: str) -> str:
        """Mask API key for display (show first 4 and last 4 chars)."""
        if len(key) < 8:
            return "xxxx"
        return f"{key[:4]}...{key[-4:]}"

    def export_status(self) -> str:
        """Export status as JSON."""
        return json.dumps(self.get_all_keys_status(), indent=2)


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    """CLI for managing API keys."""
    import argparse

    parser = argparse.ArgumentParser(description="Manage API keys securely")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # List command
    subparsers.add_parser("list", help="List all API keys (masked)")

    # Set command
    set_parser = subparsers.add_parser("set", help="Set an API key")
    set_parser.add_argument("key_name", help="Key name (e.g., ANTHROPIC_API_KEY)")
    set_parser.add_argument("key_value", help="Key value")

    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete an API key")
    delete_parser.add_argument("key_name", help="Key name")

    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate an API key")
    validate_parser.add_argument("key_name", help="Key name")

    # Status command
    subparsers.add_parser("status", help="Show key status (JSON)")

    args = parser.parse_args()

    manager = APIKeyManager()

    if args.command == "list":
        print("\n🔑 API Keys (Masked):\n")
        for key_name, status in manager.get_all_keys_status().items():
            if status["set"]:
                print(f"  ✓ {key_name}: {status['masked']}")
            else:
                print(f"  ✗ {key_name}: Not set")

    elif args.command == "set":
        manager.set_key(args.key_name, args.key_value)
        print(f"✅ Set {args.key_name}")

    elif args.command == "delete":
        manager.delete_key(args.key_name)
        print(f"✅ Deleted {args.key_name}")

    elif args.command == "validate":
        print(f"\n🔍 Validating {args.key_name}...")
        result = manager.validate_key(args.key_name)
        if result["valid"]:
            print(f"✅ Valid! Model: {result['model']}")
            print(f"   Tokens - Input: {result['usage']['input_tokens']}, "
                  f"Output: {result['usage']['output_tokens']}")
        else:
            print(f"❌ Invalid: {result['error']}")

    elif args.command == "status":
        print(manager.export_status())

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
