"""
Routing Configuration & Token Management Layer
AI-GIS Flood Vulnerability & Public Welfare Prioritization Platform

Handles secure API token resolution for routing services (OpenRouteService,
Mapbox, OSRM, etc.) while prioritizing the local flood-aware NetworkX graph
as the primary source of truth for flood-risk penalized routing.

SECURITY NOTICE:
- API tokens are NEVER hardcoded into source code.
- Tokens are resolved dynamically from environment variables or Streamlit secrets.
- Diagnostic functions mask/redact token values to prevent credential leakage.
"""

import os
from typing import Dict, Any, Optional
from pathlib import Path

# Optional dotenv loading if python-dotenv is installed
try:
    from dotenv import load_dotenv
    BASE_DIR = Path(__file__).resolve().parents[1]
    env_path = BASE_DIR / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except Exception:
    pass


# Candidate environment variable / secret keys for routing providers
ROUTING_TOKEN_KEYS = [
    "ROUTING_TOKEN",
    "OPENROUTESERVICE_API_KEY",
    "ORS_API_KEY",
    "MAPBOX_API_KEY",
    "MAPBOX_TOKEN",
    "ROUTE_TOKEN",
]

DEFAULT_EXTERNAL_PROVIDER = "OpenRouteService"
PRIMARY_ENGINE_NAME = "Local Flood-Aware NetworkX Graph"


def get_routing_token() -> Optional[str]:
    """
    Retrieves the routing service token from environment variables or Streamlit secrets.
    
    Returns:
        The token string if found, otherwise None.
        Never prints or exposes the token in logs or UI.
    """
    # 1. Check Streamlit secrets if running inside Streamlit
    try:
        import streamlit as st
        if hasattr(st, "secrets"):
            for key in ROUTING_TOKEN_KEYS:
                if key in st.secrets and st.secrets[key]:
                    token_val = str(st.secrets[key]).strip()
                    if token_val:
                        return token_val
    except Exception:
        pass

    # 2. Check standard environment variables (.env / OS environment)
    for key in ROUTING_TOKEN_KEYS:
        token_val = os.getenv(key)
        if token_val and str(token_val).strip():
            return str(token_val).strip()

    return None


def has_routing_token() -> bool:
    """Returns True if a valid routing token is configured."""
    return get_routing_token() is not None


def get_routing_provider_info() -> Dict[str, Any]:
    """
    Returns structured diagnostic metadata about the routing provider and token status.
    Guaranteed NEVER to return or print the raw token.
    """
    token_present = has_routing_token()
    
    return {
        "primary_engine": PRIMARY_ENGINE_NAME,
        "external_provider": DEFAULT_EXTERNAL_PROVIDER,
        "token_configured": token_present,
        "token_status": "Configured" if token_present else "Missing",
        "operational_status": "Ready" if token_present else "Configuration Required (Local Engine Active)",
        "fallback_active": True,
        "source_of_truth": "Local GIS Road Network & NRSC Flood Inundation Layers",
        "supported_keys": ROUTING_TOKEN_KEYS,
    }


def get_routing_diagnostic_summary() -> str:
    """
    Returns a safe human-readable diagnostic block matching PRD specification.
    Guaranteed NEVER to print the actual token.
    """
    info = get_routing_provider_info()
    if info["token_configured"]:
        return (
            f"ROUTING CONFIGURATION\n"
            f"Primary Engine: {info['primary_engine']}\n"
            f"External Provider: {info['external_provider']}\n"
            f"Token: Configured\n"
            f"Status: Ready"
        )
    else:
        return (
            f"ROUTING CONFIGURATION\n"
            f"Primary Engine: {info['primary_engine']}\n"
            f"External Provider: {info['external_provider']}\n"
            f"Token: Missing\n"
            f"Status: Configuration Required (Local Engine Active)"
        )
