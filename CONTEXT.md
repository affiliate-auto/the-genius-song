# The Genius Song — production source context

## 2026-11-30 — Authorised production reconciliation and SEO repair

- Owner authorised completing the repair in the actual production repository, backing it up and deploying locally, and fixing the shared process for future sites. No Git main push is authorised.
- Correct source: affiliate-auto/the-genius-song, baseline 2862493ad0f5463e51b6c73bd76d520c3588789e. Work branch: fix/production-seo. The older DesignbyFahad checkout is not the production source and is not uploaded.
- Confirmed Pages project: the-genius-song; account: d6245c9ec7e30ac1d307ab88b80230e8; domain: https://thegeniussong-usa.cc. The production branch must be returned by the existing-project API before any upload.
- Corrected all eight existing public pages: head-only unique 30–60 character titles; unique 80–160 character descriptions; self-canonical final URLs; complete Open Graph; WebPage/AboutPage metadata; correct html lang. Added clean legal URL navigation and canonical sitemap/llms entries. The original landing-page and legal wording, affiliate destinations, scripts, functions, security headers and indexing directives are preserved. Repaired existing invalid stars ARIA labels structurally.
- Shared product-agnostic metadata finalizer is saved in tools/seo_metadata.py and integrated into the older pipeline generator. The generator now writes titles before closing head. Active dashboard renderer and publication/readiness validation are also being hardened in its own repository; those changes have a separate deployment state.
- Source drift checks pass against live bodies for every one of the eight pages. Cloudflare's existing, variably injected analytics beacon is excluded from body comparison; no tracker was added or removed from source. Nu HTML Checker 26.11.28 reports zero HTML errors and zero warnings on this source.
- tools/deploy-live.ps1 requires clean, backed-up feature-branch source; validates SEO and live bodies; archives complete tracked public files (including middleware and feed) rather than uploading the older checkout or ignored secrets; verifies the existing Pages target and uses its real production branch. Upload and published verification are distinct, with no automatic repeated upload. Attempt results are appended here and backed up to the feature branch.
- Project token was read only by the fixed-scope pages-account.ps1 process, never displayed. The existing-project lookup returned HTTP 401. Shared login was not used and no project was created or uploaded. This credential failure blocks live publication until the owner privately corrects the existing project credential. No alternative account/key was substituted.
- All changes here are prepared source until a recorded successful production upload and served-page verification below. Do not claim the live defect is fixed based on these files alone.

## 2026-11-30 — Backups verified and full release command attempted

- Production repair backed up at `6d954bbb97c1cdafc153ac40e31f9b061c700c02` on origin/fix/production-seo; remote main remains `2862493ad0f5463e51b6c73bd76d520c3588789e`.
- Running tools/deploy-live.ps1 -CheckOnly passed all eight source/live-body checks. Running the full command then passed those same checks and stopped at the fixed-scope existing-project lookup with HTTP 401. No artifact upload, project creation, DNS mutation or live metadata change occurred.
- Future-site source backups are complete: legacy pipeline `591ab6abeefe58f038f0da585445f16e383cf297` on affiliate-automation-claude-v1/fix/shared-site-seo (four offline generator regressions pass); active dashboard `d2f4780124fd3dad8b2e75c7924a00b94f3177e6` on aa-research-dashboard-codex/fix/shared-site-seo (154 tests pass). Legacy changes are available to subsequent local runs; the hosted dashboard still needs a successful deliberate PC deployment.
- The earlier script path under the-genius-song-seo now forwards to this complete checkout, backed up at `d40f998` on DesignbyFahad/the-genius-song/fix/on-page-seo. It does not ask the owner to provide a nonexistent folder.
- Sole current provider blocker: privately correct CLOUDFLARE_API_TOKEN in the existing ignored dashboard-worker/.cloudflare.local. The account identifier is already pinned to the correct account. Do not paste credentials into chat, use a token ID/global key as a bearer token, or fall back to the unrelated terminal login. After correction the prepared source can be retried without placeholders, followed by actual published verification.

## 2026-11-30 — Owner saved credential; independent verification still rejected

- Owner confirmed the local credential was updated. The authorised fixed-scope script reread it privately for one process and queried the existing Pages project: HTTP 401, before any upload.
- Added redacted diagnostics to pages-account.ps1. Direct Cloudflare user-token verification also returned HTTP 401/status rejected. Basic format checks found no internal whitespace, non-ASCII characters, Bearer prefix or 32-hex token-ID-shaped value. No credential value, prefix, token identifier or raw provider response was printed or recorded.
- The checks do not establish whether the secret is incorrect, revoked, expired or restricted by token conditions. Do not claim that simply adding permissions will resolve this; token validity itself could not be confirmed. Owner must privately confirm/copy a valid active token secret for the account and current PC restrictions. Never use another application's cached identity or search alternate local secret stores.
- No production or dashboard deployment, project creation, DNS mutation or key rotation occurred in this resumed attempt. Prepared source and its earlier validation remain intact. Context and diagnostic improvements are backed up on the feature branch, not main.

## 2026-11-30 15:23:15 IST - PC release attempt
- Source revision: 61c8f7f05e14d2e7049bc6c4f8bfc649d3f75e72.
- Outcome: Upload returned success and published metadata/body verification passed.
- Artifact retained at: C:\Ai Projects\AA\AA Codex\the-genius-song-production\.releases\cce753d3bf7b487c9edc78d7c63c4553\site.
