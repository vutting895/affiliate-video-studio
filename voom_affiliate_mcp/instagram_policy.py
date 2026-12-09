"""Offline Instagram account policy and Reels draft readiness.

This module deliberately performs no Meta network calls and has no publishing path.
"""
from __future__ import annotations

ALLOWED_PROFESSIONAL_TYPES = {"creator", "business"}


def instagram_account_preflight(account_type: str, *, oauth_configured: bool = False) -> dict:
    """Evaluate a user-supplied account type without contacting Instagram."""
    normalized = str(account_type or "").strip().lower()
    if normalized not in {"personal", "creator", "business", "unknown"}:
        normalized = "unknown"

    if normalized == "personal":
        status = "blocked_account_type"
        reason = "Instagram API integration requires a Professional account (Creator or Business)."
    elif normalized == "unknown":
        status = "needs_owner_confirmation"
        reason = "Account type is unknown; confirm it in Instagram before any OAuth step."
    else:
        status = "professional_type_selected"
        reason = "Professional account type selected; live account ownership and permissions remain unverified."

    return {
        "success": True,
        "account_type": normalized,
        "api_eligible_type": normalized in ALLOWED_PROFESSIONAL_TYPES,
        "account_verified": False,
        "api_connection_allowed": False,
        "oauth_configured": bool(oauth_configured),
        "oauth_started": False,
        "external_calls_made": False,
        "status": status,
        "reason": reason,
        "next_step": "owner_must_confirm_creator_account_in_instagram" if normalized == "creator" else (
            "owner_must_change_personal_to_professional_manually" if normalized == "personal" else "confirm_account_type"
        ),
        "publishing_enabled": False,
    }


def instagram_reel_prepare(title: str, caption: str = "") -> dict:
    """Create a local-only Reel draft; does not upload or validate Meta media."""
    clean_title = " ".join(str(title or "").split())[:120]
    clean_caption = " ".join(str(caption or "").split())[:2200]
    if not clean_title:
        return {"success": False, "error": "title is required", "external_calls_made": False}
    return {
        "success": True,
        "draft": {"title": clean_title, "caption": clean_caption},
        "draft_type": "local_only",
        "external_calls_made": False,
        "uploaded": False,
        "published": False,
        "publishing_enabled": False,
        "note": "Local draft only. Account, media requirements, and Meta permissions are not verified.",
    }


def instagram_reel_publish_readiness() -> dict:
    """Hard-deny publishing until a separately implemented and approved workflow exists."""
    return {
        "ready": False,
        "execution_enabled": False,
        "publishing_enabled": False,
        "approval_required": True,
        "external_calls_made": False,
        "reason": "Publishing is not implemented and remains disabled by policy.",
    }
