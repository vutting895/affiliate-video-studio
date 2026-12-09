# VOOM Meta Instagram Reels Integration — Design v0.1

## Status
Design-only baseline. No Meta API calls, OAuth flow, token storage, publishing, deployment, or permission request has been performed.

## Scope
Integrate the existing VOOM Affiliate MCP with Instagram Reels publishing through the official Meta Instagram Platform. The first release is for one owner-controlled Instagram professional account. Consumer Instagram password login, browser automation, scraping, unofficial/private APIs, and direct publishing from the legacy Flask `/generate` route are out of scope.

## Current repository baseline
- Repository: `vutting895/affiliate-video-studio`
- Base branch: `main`
- Existing MCP branch: `feat/voom-affiliate-mcp-remote-local`
- Base commit for this design branch: `8f42265c7c37144f491d1705a608fa84836832ce`
- Existing MCP PR #1 remains Draft and must not be merged as part of this design task.
- Existing Flask generator calls Gemini and Fal.ai, and writes Supabase history when configured. It must remain isolated from Meta publishing until cost, concurrency, storage, and approval controls are addressed.

## Proposed architecture
```
VOOM AI Core Brain
  ├─ Identity / tenant / BU context
  ├─ RBAC + policy decision
  ├─ Owner approval + immutable action audit
  ├─ Idempotency + task state + quota
  └─ MCP routing
       ├─ VOOM Affiliate MCP (product facts, script, media job)
       └─ VOOM Meta Instagram Adapter
            ├─ OAuth callback + token lifecycle
            ├─ account/permission preflight (read-only)
            ├─ Reel container create/upload/status
            └─ publish (disabled until explicit approval)
```
The Meta adapter is provider-specific. It must not own user identity or decide whether a privileged action is allowed. Every operation receives a Core Brain-issued principal, tenant, BU, action, resource, correlation ID, and idempotency key. The adapter independently validates its input schema and only accepts tokens from server-side secret storage.

## Meta API path
Preferred candidate: Instagram API with Instagram Login, because it does not require a linked Facebook Page and is oriented around an Instagram professional account. Official Meta changelog lists the Instagram Login host as `graph.instagram.com` and identifies Instagram business permissions. The exact permission identifiers and OAuth configuration must be checked in the Meta App Dashboard and current official publishing guide before implementation; Meta documentation surfaces have used differing permission labels over time.

Fallback: Instagram API with Facebook Login only if the account setup or required product features demand a linked Facebook Page. This changes host, token type, and permission set; do not mix the two login products in one implementation.

Only Instagram Business or Creator (professional) accounts are in scope for API publishing. Personal accounts are not accepted for this workflow.

## Reel publishing workflow
1. `preflight_account` — read-only: verify connected professional account, granted scopes, app mode, account eligibility, publishing capability and current API version.
2. `prepare_reel` — accept an approved media asset, caption, optional cover, and share-to-feed choice; validate format and public media availability.
3. `request_publish_approval` — create an approval record containing account, media checksum, caption checksum, visibility/feed setting, planned action and expiry. No Meta write call.
4. `create_media_container` — only after approval; create the Reel container.
5. `poll_container_status` — poll with bounded intervals, timeout and retry policy until terminal status.
6. `publish_reel` — only after a second, action-specific approval check bound to the exact container/media/caption/account. Use idempotency protection to prevent duplicate publication.
7. `verify_published_media` — read back the resulting media ID/status and persist evidence.
8. `reconcile` — handle uncertain outcomes without blind retries; a timeout after publish must be reconciled by querying state before another publish attempt.

Publishing is disabled by default. No scheduler or autonomous agent may bypass the approval gate.

## MCP contract (proposed)
Read-only / preparation tools:
- `instagram_account_preflight`
- `instagram_permissions_status`
- `instagram_reel_validate_asset`
- `instagram_reel_prepare`
- `instagram_reel_publish_readiness`

Privileged tools, disabled until owner approval and live integration tests:
- `instagram_reel_create_container`
- `instagram_reel_check_container`
- `instagram_reel_publish`

All tools return structured results with `status`, `correlation_id`, `account_ref`, `action_id`, and `evidence_ref` where applicable. Never return access tokens, refresh tokens, authorization codes, or secrets.

## Security and governance requirements
- OAuth authorization-code flow with state and PKCE where supported; exact Meta-supported parameters must be verified before coding.
- Tokens encrypted at rest in approved secret storage; never in source control, browser local storage, MCP arguments, logs, or task descriptions.
- Strict tenant/BU/account binding; no cross-account token reuse.
- Least-privilege permissions: request only the basic account and content-publishing permissions needed for the selected login product. Do not request messaging, insights, ads, or business-management permissions in this phase.
- Validate webhook signatures before accepting events; enforce replay protection and idempotency if webhooks are introduced.
- Media URL must be controlled, short-lived where feasible, and publicly retrievable by Meta only during upload; prevent arbitrary URL fetches and SSRF.
- Enforce file type, codec, duration, resolution, size, caption limits and content policy against the current official Meta specification before upload.
- Audit append-only: actor, tenant, BU, account, requested action, approval ID, media/caption checksums, timestamps, API version, Meta response IDs, outcome and retry history. Redact all credentials and personal data not needed for evidence.
- Rate-limit per account and use bounded retries with exponential backoff only for retry-safe steps.
- No paid media-generation calls or external storage charges without separate approval.

## Test plan
1. Unit tests for URL/media validation, caption validation, state machine, approval binding, tenant isolation, idempotency and token redaction.
2. Mock tests for OAuth errors, revoked/expired tokens, missing scopes, ineligible personal account, upload failure, container processing states, rate limiting, timeout-after-publish and duplicate requests.
3. MCP Inspector/client tests for stdio and Streamable HTTP.
4. Live read-only preflight against an owner-controlled test/professional account only after the user configures Meta app credentials and explicitly approves the OAuth connection.
5. Publish test only after separate explicit approval of the exact Reel, caption, target account and visibility setting.
6. Windows host registration and operational recovery test before any production claim.

## Acceptance criteria
- No publish operation is callable without a valid, unexpired, action-bound Owner Approval.
- Repeated request with same idempotency key cannot create duplicate published Reels.
- Tokens and secrets never appear in responses, logs, diffs or test artifacts.
- Tenant/BU isolation tests pass.
- All API calls are pinned to a verified Graph API version and have documented scopes.
- CI, MCP client E2E, Windows host test and approved live acceptance test pass.
- No deployment or production-ready claim until evidence is attached.

## Open decisions
1. Is the connected Instagram account a Business or Creator account? Confirm that it is Professional, not Personal.
2. Which login path should be used? Recommended default is Instagram Login unless Facebook Page linkage or a required feature makes Facebook Login necessary.
3. Is the first operating mode draft-only (prepare and review), or should publishing be enabled later after separate per-Reel approval? Default is draft-only.
