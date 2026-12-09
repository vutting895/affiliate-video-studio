# VOOM Affiliate MCP

This repository's existing Flask UI remains separate. The MCP adapter is additive and does not import or execute the legacy media-generation pipeline.

## Supported transports

- **Local MCP:** stdio, launched as a local process by a trusted MCP host.
- **Remote MCP:** Streamable HTTP at `/mcp`, protected by an external OIDC/JWKS issuer. The server verifies signed JWTs and requires the configured scope.

Use Python 3.11 or newer.

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Local stdio

Set `VOOM_MCP_TRANSPORT=stdio` or leave it unset, then configure the MCP host to launch:

```json
{
  "mcpServers": {
    "voom-affiliate": {
      "command": "C:\\path\\to\\repo\\.venv\\Scripts\\python.exe",
      "args": ["-m", "voom_affiliate_mcp.server"],
      "env": {
        "VOOM_MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

The stdio process inherits the local user's security boundary. Do not place secrets in source control or share the MCP configuration with untrusted users.

## Remote Streamable HTTP

Remote mode fails closed unless all of these are configured:

- `VOOM_MCP_AUTH_ISSUER_URL`: HTTPS OIDC issuer URL.
- `VOOM_MCP_AUTH_JWKS_URL`: HTTPS JWKS endpoint for the issuer.
- `VOOM_MCP_AUTH_AUDIENCE`: audience expected in the access token.
- `VOOM_MCP_RESOURCE_URL`: exact public HTTPS MCP resource URL, normally ending in `/mcp`.
- Access tokens must include the scope configured by `VOOM_MCP_REQUIRED_SCOPE` (default: `affiliate:tools`).

Optional:
- `VOOM_MCP_HOST` (default `127.0.0.1`)
- `VOOM_MCP_PORT` (default `8000`)
- `VOOM_MCP_ALLOW_PUBLIC_BIND=true` only when bound behind a TLS-terminating reverse proxy with network controls.

Start:

```powershell
$env:VOOM_MCP_TRANSPORT = "streamable-http"
python -m voom_affiliate_mcp.server
```

Connect clients to the configured HTTPS resource URL. Do not expose plain HTTP to the public internet. Configure issuer, audience, JWKS, token scopes, TLS, and network policy with the identity provider and hosting environment before enabling remote access.

## Tools in this release

| Tool | Behavior |
|---|---|
| `affiliate_server_status` | Reports capability and safety status |
| `affiliate_validate_product_url` | Validates HTTPS Shopee/Lazada URL against an allowlist; does not fetch it |
| `affiliate_prepare_script` | Creates a local template draft from user-supplied facts; no Gemini call |
| `affiliate_generation_readiness` | Reports provider configuration; never calls paid providers |
| `instagram_account_preflight` | Evaluates an owner-declared account type offline; does not verify the live account or start OAuth |
| `instagram_reel_prepare` | Creates a local-only title/caption draft; does not validate or upload media |
| `instagram_reel_publish_readiness` | Always denies readiness; publishing is not implemented and remains disabled |

Instagram support in this branch is offline-only: Creator/Business are recognized as eligible account-type targets, but the live account is not verified and no Meta connection is attempted. Personal is blocked for the professional-account API path. The owner must manually convert the account to Creator and confirm it before any separately approved read-only Meta preflight.

Instagram OAuth, token handling, Meta API requests, media validation against Meta, upload, container creation, scheduling, and publishing are not implemented. Publishing readiness always returns false. Do not infer account conversion from selecting Creator in the local preflight tool.

Paid Gemini/Fal.ai generation, external product scraping, Supabase history, and TikTok publishing are intentionally not exposed. The legacy Flask `/generate` route is not called by the MCP adapter. This prevents accidental API charges and unapproved publication.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The tests are local, deterministic, and do not require provider credentials or network access.
The CI workflow runs deterministic package tests on Linux and Windows runners. This is automated runner coverage only; it does not register the server on the owner's Windows desktop or verify a specific MCP host application.
