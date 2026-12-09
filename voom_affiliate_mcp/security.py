"""Security and validation helpers for VOOM Affiliate MCP.

This module intentionally performs no outbound product fetches or paid API calls.
"""
from __future__ import annotations

import ipaddress
import os
from urllib.parse import urlsplit


ALLOWED_HOST_SUFFIXES = (
    "shopee.co.th",
    "shopee.com",
    "lazada.co.th",
    "lazada.com",
)


def validate_product_url(value: str) -> dict:
    """Validate a product URL without fetching it (SSRF-safe by design)."""
    if not isinstance(value, str) or not value.strip():
        return {"valid": False, "reason": "URL is required"}

    candidate = value.strip()
    if len(candidate) > 2048:
        return {"valid": False, "reason": "URL is too long"}

    try:
        parsed = urlsplit(candidate)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme.lower() != "https":
            return {"valid": False, "reason": "Only HTTPS product URLs are accepted"}
        if not hostname or parsed.username or parsed.password:
            return {"valid": False, "reason": "Invalid URL authority"}
        if parsed.port not in (None, 443):
            return {"valid": False, "reason": "Non-standard ports are not accepted"}
        try:
            ipaddress.ip_address(hostname)
            return {"valid": False, "reason": "IP-address URLs are not accepted"}
        except ValueError:
            pass
        allowed = any(
            hostname == suffix or hostname.endswith("." + suffix)
            for suffix in ALLOWED_HOST_SUFFIXES
        )
        if not allowed:
            return {"valid": False, "reason": "Domain is not on the affiliate platform allowlist"}
        return {
            "valid": True,
            "platform": "shopee" if "shopee" in hostname else "lazada",
            "normalized_url": candidate,
            "fetched": False,
        }
    except ValueError:
        return {"valid": False, "reason": "Malformed URL"}


def paid_generation_readiness() -> dict:
    """Report configuration only; this function never invokes a paid provider."""
    required = ("GEMINI_API_KEY", "FAL_KEY")
    configured = {name: bool(os.getenv(name)) for name in required}
    explicitly_enabled = os.getenv("VOOM_ALLOW_PAID_GENERATION", "").lower() == "true"
    return {
        "ready": False,
        "execution_enabled": False,
        "reason": "Paid media-generation adapter is not implemented in this MCP release",
        "provider_keys_configured": configured,
        "explicit_cost_gate_enabled": explicitly_enabled,
        "external_calls_made": False,
    }
