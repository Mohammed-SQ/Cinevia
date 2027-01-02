# CINEVIA Self-Healing — sandbox writer authorization design

Status: **review-only, NOT authorized for activation**. This document does not grant permissions.

## Security boundary

GitHub Actions `GITHUB_TOKEN` with `contents: write` and `pull-requests: write` is scoped to a repository, **not to an individual branch**. A GitHub App installation token can limit repositories and permission types but does not make a token branch-scoped. The current `sandbox-approval` environment requires a human reviewer and limits the environment to `automation-controller`; that approval gates a job, not its API token's branch scope.

**Proposed strong isolation:** create a dedicated, private or otherwise explicitly approved *sandbox-only repository* for the live write proof. Install a dedicated GitHub App on **only that sandbox repository**, granting `Contents: read/write`, `Pull requests: read/write`, and `Actions: read` as needed. Do not install the App on the production Cinevia repository. The writer's target repository must be configured as an immutable allowlist and independently checked before issuing any API call. Never copy existing `AUTOMATION_GITHUB_TOKEN`, Gemini, Notion, Cloudflare, or Telegram credentials into the new environment.

This new repository and App require the owner's separate approval before creation or installation. Until then, the live writer job remains **disabled** and **read-only** in PR #116.

## Intended approved sequence (future, not executed)

1. Owner approves sandbox repository and App installation, and reviews the App's exact permission grants and repository selection.
2. Security reviewer verifies the isolated fixture, target workflow identity, failed run/attempt, failure step, SHA, and short freshness window. Require the same sandbox repository identity in run metadata and all write endpoints.
3. GitHub `sandbox-approval` gates the writer job; no credentials available before approval. Prefer a separate approver if independent review is required; `Prevent self-review` is currently disabled.
4. After approval, mint a short-lived App installation token only for the sandbox repository. No fallback to a repository-wide token for `Mohammed-SQ/Cinevia`.
5. Use atomic `create-ref` for one-time reservation. Duplicate, replay, stale, ambiguous, or concurrent requests fail closed; do not automatically retry after an uncertain write.
6. Create only an allowlisted repair branch, change only the fixture, verify the exact diff and commit, and create **Draft PR** against the sandbox base.
7. Independently read back the PR to verify `draft=true`, exact head/base and changed file. Record audit evidence; do not merge or deploy.
8. In case of a partial write or uncertain API response, stop and require manual reconciliation. Never delete a reservation or branch automatically.

## Pre-activation acceptance criteria

- [ ] Owner authorizes the isolated repository and credential/App setup.
- [ ] App installation is restricted to that repository only; permissions independently verified.
- [ ] No production Cinevia write credential is exposed to the sandbox writer.
- [ ] Human environment approval remains mandatory; reviewer identity and self-review policy confirmed.
- [ ] Attestation and reservation are bound to the *same* repository, run, attempt and source SHA.
- [ ] One batched suite covers success, stale/future run, duplicate/replay, concurrent reservation, changed base, unexpected diff, failed patch, uncertain Draft response, and wrong actor.
- [ ] One separately approved live sandbox E2E creates a **new Draft PR** with verified evidence.
- [ ] No automatic merge, production changes, or deployment.

## Current implementation caveats

The existing PR #116 writer is hardcoded to `Mohammed-SQ/Cinevia`, and must **not** be activated by simply changing `if: false` or restoring `contents: write`. Migrating to a sandbox-only repository requires updating API root, repository identity checks, workflow path, fixture SHA and test fixtures together, then a coherent review. Existing passing mocked tests do not establish a real write isolation boundary.

Sources: user-reviewed GitHub branch rulesets and environments (2027-01-02), PR #111 and PR #116 code, GitHub Actions permission semantics.
