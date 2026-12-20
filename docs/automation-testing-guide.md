# Automation testing guide

## Safe local check

Run the self-healing smoke test from the repository root:

```bash
python3 automation-tests/repair_test.py
```

It checks the small `add` example and prints `SELF-HEALING TEST PASSED!`. The
`CINEVIA Self-Healing Test` workflow runs this same script on pushes to
`automation-sandbox` when the script or workflow changes, and on pull requests
targeting `automation-sandbox` when the script changes.

## Manual integration checks

These GitHub Actions workflows are started with `workflow_dispatch` and run only
when dispatched from `automation-controller`:

- `CINEVIA Automation Test` checks GitHub API access.
- `Copilot Assignment Test` checks whether assignable Copilot actors are
  available.
- `Gemini API Test` checks Gemini model-list access.
- `Gemini Live API Test` checks a text response from the Gemini Live API.

They use credentials from the protected `ai-automation` environment. Do not
copy credentials into local commands or run these workflows from an untrusted
branch. The local smoke test needs no credentials.

For app and web code, use the relevant repository checks described in
[the development guide](automation-development-guide.md) and
[CI guide](CI.md).
