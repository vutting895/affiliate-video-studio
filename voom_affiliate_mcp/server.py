"""VOOM Affiliate MCP server.

Local transport: stdio.
Remote transport: Streamable HTTP with JWT verification.
Paid provider calls and publishing are deliberately not implemented.
"""
from __future__ import annotations

import os
import re
from typing import Optional

from mcp.server.fastmcp import FastMCP
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings

from .security import paid_generation_readiness, validate_product_url
from .instagram_policy import (
    instagram_account_preflight as evaluate_instagram_account,
    instagram_reel_prepare as prepare_instagram_reel_draft,
    instagram_reel_publish_readiness as check_instagram_publish_readiness,
)


class JWKSAccessTokenVerifier(TokenVerifier):
    """Verify remote access tokens against an external OIDC/JWKS issuer."""

    def __init__(self, issuer: str, jwks_url: str, audience: str, required_scope: str):
        self.issuer = issuer
        self.jwks_url = jwks_url
        self.audience = audience
        self.required_scope = required_scope

    async def verify_token(self, token: str) -> Optional[AccessToken]:
        try:
            import jwt
            from jwt import PyJWKClient

            signing_key = PyJWKClient(self.jwks_url).get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
            raw_scopes = claims.get("scope", claims.get("scp", ""))
            scopes = [str(item) for item in raw_scopes] if isinstance(raw_scopes, list) else str(raw_scopes).split()
            if self.required_scope not in scopes:
                return None
            return AccessToken(
                token=token,
                client_id=str(claims.get("client_id", claims.get("azp", claims["sub"]))),
                scopes=scopes,
                subject=str(claims["sub"]),
                expires_at=int(claims["exp"]),
                claims=claims,
            )
        except Exception:
            # Fail closed. Never log or return the supplied bearer token.
            return None


def build_server() -> FastMCP:
    transport = os.getenv("VOOM_MCP_TRANSPORT", "stdio").strip().lower()
    if transport not in {"stdio", "streamable-http"}:
        raise ValueError("VOOM_MCP_TRANSPORT must be 'stdio' or 'streamable-http'")

    kwargs = {}
    if transport == "streamable-http":
        issuer = os.getenv("VOOM_MCP_AUTH_ISSUER_URL", "").strip()
        jwks_url = os.getenv("VOOM_MCP_AUTH_JWKS_URL", "").strip()
        audience = os.getenv("VOOM_MCP_AUTH_AUDIENCE", "").strip()
        resource_url = os.getenv("VOOM_MCP_RESOURCE_URL", "").strip()
        required_scope = os.getenv("VOOM_MCP_REQUIRED_SCOPE", "affiliate:tools").strip()
        if not all((issuer, jwks_url, audience, resource_url)):
            raise RuntimeError(
                "Remote MCP is disabled: configure VOOM_MCP_AUTH_ISSUER_URL, "
                "VOOM_MCP_AUTH_JWKS_URL, VOOM_MCP_AUTH_AUDIENCE and "
                "VOOM_MCP_RESOURCE_URL before starting."
            )
        if not issuer.startswith("https://") or not jwks_url.startswith("https://") or not resource_url.startswith("https://"):
            raise RuntimeError("Remote MCP issuer, JWKS and resource URLs must use HTTPS.")
        verifier = JWKSAccessTokenVerifier(issuer, jwks_url, audience, required_scope)
        kwargs = {
            "token_verifier": verifier,
            "auth": AuthSettings(
                issuer_url=issuer,
                resource_server_url=resource_url,
                required_scopes=[required_scope],
                validate_token_resource=False,
            ),
        }

    server = FastMCP("VOOM Affiliate MCP", **kwargs)

    @server.tool()
    def affiliate_server_status() -> dict:
        """Return MCP service status and enabled safety boundaries."""
        return {
            "service": "voom-affiliate-mcp",
            "version": "0.1.0",
            "transport": transport,
            "status": "ready",
            "capabilities": [
                "product_url_validation",
                "offline_script_drafting",
                "generation_readiness_check",
                "instagram_account_type_policy",
                "instagram_reel_draft_only",
                "instagram_publish_hard_disabled",
            ],
            "disabled": [
                "paid_media_generation",
                "external_product_fetch",
                "instagram_oauth",
                "instagram_upload",
                "instagram_publishing",
                "publishing",
            ],
            "external_calls_made": False,
        }

    @server.tool()
    def affiliate_validate_product_url(url: str) -> dict:
        """Validate a Shopee/Lazada HTTPS URL without fetching the target."""
        return validate_product_url(url)

    @server.tool()
    def affiliate_prepare_script(
        product_title: str,
        product_facts: str = "",
        tone: str = "informative",
    ) -> dict:
        """Draft a Thai affiliate voiceover locally; no generative AI API is called."""
        title = re.sub(r"\s+", " ", str(product_title)).strip()[:160]
        facts = re.sub(r"\s+", " ", str(product_facts)).strip()[:500]
        if not title:
            return {"success": False, "error": "product_title is required"}
        allowed_tones = {"informative", "friendly", "concise"}
        selected_tone = tone if tone in allowed_tones else "informative"
        fact_line = f"ข้อมูลสินค้า: {facts}" if facts else "ตรวจสอบรายละเอียดสินค้าและเงื่อนไขก่อนสั่งซื้อ"
        script = (
            f"กำลังมองหา {title} อยู่หรือเปล่า? "
            f"{fact_line} "
            "ลองอ่านรายละเอียด รีวิว และราคาให้ครบก่อนตัดสินใจ "
            "หากตรงกับความต้องการ ค่อยกดดูสินค้าจากลิงก์ร้านค้าได้เลย"
        )
        return {
            "success": True,
            "headline": title[:60],
            "script": script,
            "tone": selected_tone,
            "draft_type": "offline_template",
            "claims_verified": False,
            "external_calls_made": False,
            "note": "ข้อความนี้เป็นร่างจากข้อมูลที่ผู้ใช้ป้อน ไม่ได้ตรวจสอบคำกล่าวอ้างของสินค้า",
        }

    @server.tool()
    def affiliate_generation_readiness() -> dict:
        """Check paid-generation configuration without calling Gemini or Fal.ai."""
        return paid_generation_readiness()

    @server.tool()
    def instagram_account_preflight(account_type: str) -> dict:
        """Evaluate a user-confirmed Instagram account type offline; no OAuth or Meta request."""
        return evaluate_instagram_account(account_type)

    @server.tool()
    def instagram_reel_prepare(title: str, caption: str = "") -> dict:
        """Prepare a local-only Instagram Reel draft; does not upload or publish."""
        return prepare_instagram_reel_draft(title, caption)

    @server.tool()
    def instagram_reel_publish_readiness() -> dict:
        """Return the hard-disabled publishing state; never performs a write."""
        return check_instagram_publish_readiness()

    return server


def main() -> None:
    transport = os.getenv("VOOM_MCP_TRANSPORT", "stdio").strip().lower()
    server = build_server()
    if transport == "stdio":
        # Keep stdout reserved for MCP protocol messages.
        server.run(transport="stdio")
        return

    host = os.getenv("VOOM_MCP_HOST", "127.0.0.1").strip()
    port = int(os.getenv("VOOM_MCP_PORT", "8000"))
    if host in {"0.0.0.0", "::"} and os.getenv("VOOM_MCP_ALLOW_PUBLIC_BIND", "").lower() != "true":
        raise RuntimeError(
            "Public bind blocked. Set VOOM_MCP_ALLOW_PUBLIC_BIND=true only behind "
            "a TLS-terminating reverse proxy and network controls."
        )
    server.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
