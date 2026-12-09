# VOOM Meta Instagram Reels Integration — Design v0.1

## Status
Engineering implementation is offline-only and draft-only. The owner selected Creator as the target account type, but the last confirmed live account type remains Personal until the owner manually converts it and confirms the change. Live Instagram account eligibility is unverified. No Meta API calls, OAuth flow, token storage, account setting changes, upload, publishing, deployment, or permission request has been performed.

## Scope
Integrate the existing VOOM Affiliate MCP with Instagram Reels publishing through the official Meta Instagram Platform. The first release is for one owner-controlled Instagram professional account. Consumer Instagram password login, browser automation, scraping, unofficial/private APIs, and direct publishing from the legacy Flask `/generate` route are out of scope.

## Current repository baseline
- Repository: `vutting895/affiliate-video-studio`
- Repository main SHA audited for this batch: `47b9187c6e76dd3d691eee5a06a5e06e136cfd5c`
- Existing MCP branch: `feat/voom-affiliate-mcp-remote-local`
- VOOM umbrella repository main SHA checked: `ec48f85d6c81ff02412447fc32c3c919022cdd9c` (current tree contains only a minimal README; no detailed work item was available there).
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

### Account eligibility — confirmed blocker
The owner confirmed that the intended account is Personal. The official Instagram API with Instagram Login is designed around Instagram professional accounts and its publishing permission is `instagram_business_content_publishing`; it is not an operational publishing API for Personal accounts. Therefore the current Personal account cannot be connected to this Reels publishing workflow through the supported Instagram API. A read-only OAuth preflight against this Personal account is also not an available substitute through this professional-account API product.

Meta Content Library can include a limited subset of public Personal accounts for approved research use cases, but it is a separate research product with eligibility and access controls; it is not an account-management or Reels-publishing integration and must not be treated as a workaround.

Required owner action before Meta account integration can proceed: manually change the Instagram account type to Professional and select Business or Creator, if the owner chooses. This change is not performed by VOOM and is not authorized by this request. Do not request credentials or tokens. After the owner confirms the conversion, re-check current Meta documentation and the account's actual eligibility before OAuth.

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
4. Live read-only preflight against an owner-controlled Professional (Business or Creator) account only after the owner confirms the account conversion, configures Meta app credentials and explicitly approves the OAuth connection. Do not attempt against the current Personal account.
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

## Current decision and remaining gates
- Account type: Personal (owner-confirmed). Status: blocked for official Instagram API account connection and Reels publishing.
- Login path after eligibility: Instagram Login is the preferred candidate; verify current Meta requirements and exact permissions again before implementation.
- Operating mode: read-only and draft-only. Publishing remains disabled and requires separate explicit approval for each exact Reel.
- Owner decision: Creator selected as the intended Professional account type. This is a target-state decision only; the account is still Personal until the owner manually changes it in Instagram and confirms completion. VOOM must not change this setting.
- Until owner confirmation of the manual conversion: no OAuth, no Meta account connection, no token handling, and no live API calls. Continue offline/read-only design, validation and mock tests only.
- After owner confirmation: perform a read-only eligibility/permissions preflight first. No container creation, upload, publishing, scheduling, or other Meta write operation is permitted under this authorization.


## Implemented offline scope — 2026-12-09
The following code is present on `feat/meta-instagram-reels-integration`:
- `voom_affiliate_mcp/instagram_policy.py`: offline account-type policy, local-only Reel draft, and hard-denied publish-readiness response.
- `voom_affiliate_mcp/server.py`: exposes `instagram_account_preflight`, `instagram_reel_prepare`, and `instagram_reel_publish_readiness` as MCP tools. Server status advertises draft-only capability and explicitly disabled Instagram OAuth/upload/publishing.
- `tests/test_instagram_policy.py`: deterministic tests for Personal block, Creator target-state semantics, unknown type, local draft, and hard-disabled publishing.
- `tests/test_server_bootstrap.py`: verifies the three Instagram tools are present in MCP tool discovery.
- `README_MCP.md`: documents current offline-only behavior and limitations.
- `.github/workflows/mcp-tests.yml`: runs on the integration branch and pull requests targeting the MCP integration base branch.

Important semantics:
- The account-type argument is user-declared input, not a live Meta account check.
- `api_eligible_type` describes only whether the declared type is a professional account type. `account_verified` and `api_connection_allowed` remain false until a future, separately approved read-only Meta integration verifies the actual account.
- Draft preparation stores nothing and makes no external request; it only returns normalized title/caption text.
- Publish readiness always returns false. No upload, container creation, scheduling, or publishing tools are registered.

## Verification evidence and remaining acceptance gates
- GitHub Actions workflow run previously completed successfully on commit `33fcb87d2517968f5e68a597e2a0cba75332c350`; later changes require a fresh run on the latest branch head.
- CI currently compiles the package and runs deterministic unit tests. This is not a live MCP client E2E test and does not prove Windows host registration or Remote Streamable HTTP operation.
- Local Windows stdio registration remains unverified; no Windows host or user machine was accessed in this task.
- Remote MCP remains fail-closed unless an OIDC issuer, JWKS URL, audience, and resource URL are configured. No credentials were requested or configured.
- Live Meta preflight remains blocked until the owner manually changes the account to Creator and confirms it, then separately authorizes a read-only OAuth test.
- No PR merge, deployment, Meta write, upload, or publication is authorized by this work.
