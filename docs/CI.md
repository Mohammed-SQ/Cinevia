# CI and deploys: what runs when, and what publishes

For humans first, agents second. Last checked 2026-11-27. If you change a workflow's trigger or what
it publishes, change this file in the same commit.

## Naming rule

`<surface>-<verb>.yml`. `check` means it tests and builds and publishes nothing. `release` or
`deploy` means it publishes. Files that only support others are named after what they do.

## At a glance

| Workflow file | Runs when | What it does | Publishes or deploys | Run by hand |
| --- | --- | --- | --- | --- |
| `android-check.yml` | pull request touching the build, manual, nightly | Unit tests of core, ui, app; debug APKs | Nothing (14 day artifacts) | `gh workflow run android-check.yml` |
| `core-check.yml` | pull request touching `core/` or build files, manual | Full `:core:jvmTest` on GitHub-hosted Ubuntu 24.04 with JDK 21; retains test reports and logs | Nothing (14 day artifacts) | `gh workflow run core-check.yml` |
| `desktop-check.yml` | pull request touching the build, manual, nightly | Packages the desktop app on Linux and Windows and self-tests it (macOS: manual and nightly only) | Nothing (14 day artifacts) | `gh workflow run desktop-check.yml` |
| `webapp.yml` | pull request touching `webapp/**` or `core/**`, push to `samsung-remote-fix`, manual | Secret-free checks and e2e on pull requests; trusted pushes reuse only independently verified, equivalent PR browser results, otherwise run every browser test; credentialed web and TV builds remain fresh | **Cloudflare Pages, only on a manual run with `deploy` = production** | `gh workflow run webapp.yml -f deploy=none` |
| `apple-ci.yml` | pull request touching iOS paths, manual, nightly | Kotlin compile for iOS (Linux); Xcode build and Swift tests only when the variable `APPLE_MAC_CI` is `true` | Nothing | `gh workflow run apple-ci.yml` |
| `release.yml` | **a tag `v*`** | Builds Android, desktop (3 OS), TV; then the publish job | **GitHub release, update feed and changelog commit to main, AUR, IndexNow, Telegram post, winget** | Push a tag (user only, see docs/RELEASING.md) |
| `apple-release.yml` | **a tag `apple-v*`**, manual (dry run by default) | Builds the IPA | **GitHub release, AltStore `source.json` (push or PR), Telegram post** | `gh workflow run apple-release.yml` (dry run) |
| `style.yml` | push to main, pull request, manual | No em or en dashes; site checks. Seconds | Nothing | `gh workflow run style.yml` |
| `download-mirror.yml` | pull request touching `workers/download-mirror/**` (dry run), manual | Validates the Worker; manual run deploys it | **Cloudflare Worker, manual only** | `gh workflow run download-mirror.yml` |
| `announce.yml` | manual | Posts a message to the Telegram channel | **Telegram** | `gh workflow run announce.yml -f text=...` |
| `deploy-verified.yml` | successful push CI on `samsung-remote-fix`, manual | Independently verifies the exact source run, trusted-branch build artifact and either the complete browser suite or verified PR reuse path; automatic publishing waits for production environment approval | **Cloudflare Pages** | manual, `publish` defaults to false |
| `test-build.yml` | manual | macOS DMG with secrets (release environment gate) | Artifact only | `gh workflow run test-build.yml -f version=...` |
| `nightly.yml` | cron 02:17 UTC | If `main` moved since the last green Android check, dispatches android-check, desktop-check, webapp, apple-ci | Nothing (it never deploys) | `gh workflow run nightly.yml` |
| `site-rebuild.yml` | **cron 05:17 UTC every day**, manual | POSTs the Vercel deploy hook | **tmplayer.org rebuild** (ends green if the secret is missing) | `gh workflow run site-rebuild.yml` |
| `indexnow.yml` | **push to main touching `site/**`** | Waits up to 20 min for Vercel's commit status, then pings Bing | **IndexNow ping** | none |

## Things that happen without anyone clicking

These are easy to miss because they are not in a file called "deploy":

- **Vercel's own git integration** deploys tmplayer.org on every push to `main`. It lives in the
  Vercel dashboard, not in this repo. `site-rebuild.yml` also rebuilds the site every day.
- **`indexnow.yml`** pings Bing after a push to main that touches `site/**`.
- **`release.yml`'s publish job** commits the update feed and changelog to `main` and posts to
  Telegram, AUR and winget the moment a `v*` tag is pushed.
- **`nightly.yml`** starts four other workflows when `main` has new commits. It publishes nothing.
- **The pre-push hook** (`.githooks/pre-push`, via `core.hooksPath`) runs `scripts/ci-local.sh` on
  the maintainer's machine before any push. Web e2e inside it takes 30 to 35 minutes.
  While working, `scripts/ci-local.sh --fast` (about 3 minutes: dash check, Kotlin compiles, web type
  check and node tests) catches the broken build early; a fast pass is not recorded, so the hook still
  runs the full gate. `SKIP_LOCAL_CI=1 git push` skips it; use that only for changes that cannot affect a build, such as
  a workflow-only edit.

`webapp.yml` itself deploys only when started by hand with `deploy=preview` or `deploy=production`.
A successful trusted-branch push CI run also starts
`deploy-verified.yml`; it verifies and reuses that run's credentialed build artifact, then waits for
the mandatory `web-production` environment approval before publishing. A successful verified
deployment for the same source commit prevents a duplicate automatic deployment. Detection scans
the complete paginated listener-run history using the source SHA recorded in its run title, not the
listener's `head_sha`, and requires the earlier deployment job to have succeeded. API errors or
incomplete history fail closed. The shared concurrency group serializes deployments; source
evidence, browser-test evidence, branch tip and duplicate status are checked again after approval.

## Post-merge browser-test reuse

The trusted `samsung-remote-fix` push may reuse PR browser tests only when all evidence agrees:

- The push is the current trusted-branch tip and is a two-parent merge. Exactly one merged,
  same-repository PR must match the base branch, the merge's first parent via `base.sha`, its source
  head via the second parent, and the production merge SHA. The production and tested merge commit
  objects must independently have identical ordered parents.
- The active workflow ID and path match `.github/workflows/webapp.yml`. The latest matching PR run
  must be successful, from the same repository and source head, and completed within 24 hours.
- GitHub job metadata must show every Chromium shard (4), WebKit shard (4), the iPhone WebKit job,
  and both aggregate checks succeeded. Each actual test job reports one common checked-out merge
  SHA in its successful checkout-verification step. PR test jobs check out the workflow run's
  `github.sha` with fetch depth 2. At depth 1 Git treats the merge as a shallow boundary and
  `git show --format=%P` returns no parents. Fetching depth 2 exposes both parents and their commit
  objects. Jobs verify that the ordered parents match the event's base and head SHAs. They do not
  use `pull_request.merge_commit_sha`, which can describe an older merge ref. The GitHub commit API
  must confirm that checked-out SHA has the exact production tree and the same ordered parents.
- On the trusted push, GitHub can report a skipped matrix as one job with the literal name
  `E2E chromium shard ${{ matrix.shard }}/4` or `E2E webkit shard ${{ matrix.shard }}/4`. The
  verifier accepts that only as a single completed, skipped matrix for reuse. A full test run must
  report all eight expanded shards as successful jobs with verified checked-out SHAs.
- Any change under `.github/workflows/`, `scripts/ci/`, `webapp/e2e/`, or to the Playwright/test
  configuration and lockfile forces the full browser suite. Missing, old, failed, incomplete,
  ambiguous, or incompatible evidence also selects the full suite.

Reuse is based on GitHub API run/job/commit metadata, not artifacts or log text. PR artifacts are
never used as proof. Build, type checks, unit tests, and the credentialed production web and TV
build still run on the trusted push. Only the nine browser test jobs are skipped, and the original
required Chromium and WebKit aggregate check names remain successful only after full tests or a
successful reuse decision. `deploy-verified.yml` repeats the test-path verification before and
after production approval, while deploying only the digest-checked artifact from the fresh trusted
push build.

For PR #52, successful workflow run `51101542686` reported source head
`844be8eb48ebe831afa301f9570ebb81de07a434`, but all nine browser jobs checked out
`268df008f4ff37ce5d1230e5fad5fbb55d4ed29b`. That tested merge had tree
`6846de9111015db05e6802554ed3c0e15b4ffc5b` and parents
`95bcd4ee94e31c35af54bb422eba8ac381a3dcd5`,
`a2a3b1b77dca02a2cc2dfbc799cc1ab48bf86e6c`. Production merge
`a743101eb779950f858f78eb8acf1ae6e5aea7fa` had tree
`47a6a58a45514fe925d175e3f03ad4b193344b2e` and parents
`95bcd4ee94e31c35af54bb422eba8ac381a3dcd5`,
`844be8eb48ebe831afa301f9570ebb81de07a434`. The base did not change. The tree difference is
genuine and consists of `core/src/jvmTest/kotlin/com/tmplayer/data/EpisodeStepsTest.kt`,
`core/src/jvmTest/kotlin/com/tmplayer/data/MediaNameTest.kt`, and
`core/src/pureMain/kotlin/com/tmplayer/data/MediaName.kt`, all introduced by the final PR commit.
The full-test fallback was correct, so this historical run cannot safely avoid the post-merge
browser tests. Browser jobs now verify their merge parents against the PR event before succeeding,
preventing stale merge-ref metadata from being treated as current test evidence.

`deploy-verified.yml` listens for completion of `CINEVIA Web player` on `samsung-remote-fix`, but
only proceeds for a successful push run. It uses the event's source run ID and `head_sha`, not the
listener's `GITHUB_SHA`, to verify the workflow identity, branch tip, browser-test path and artifact.
The source workflow remains responsible for the credentialed production build, so this workflow
does not repeat browser tests or rebuild the artifact. Its automatic path always requests the
protected `web-production` environment; only the manual path retains the `publish` toggle.

GitHub starts `workflow_run` listeners only when their workflow file exists on the repository's
default branch. If the default branch differs from `samsung-remote-fix`, this listener must also be
present there before automatic starts can occur. The trigger is limited to the named web player
workflow and trusted branch, and the verifier independently rejects failed, manual, untrusted or
stale source runs. Failed automatic verification can still be recovered with the manual full-test
procedure below.

If browser-test evidence has expired or is unavailable before verification, run a fresh,
non-deploying full validation on the trusted tip, then start deploy verification again:

```sh
gh workflow run webapp.yml --ref samsung-remote-fix -f deploy=none
gh workflow run deploy-verified.yml --ref samsung-remote-fix
```

The recovery accepts only a successful manual run for the exact tip, completed within 24 hours, with
all browser jobs green and its deploy job skipped. Full-suite and reused browser-test evidence both
expire after 24 hours. If evidence expires while approval is pending, the post-approval check blocks
publication; run the full-test recovery and start a new deploy-verification run.

The E2E jobs explicitly check out and verify the PR merge SHA. The app embeds a short SHA and UTC
build date in its version line, but the browser suite checks the version's shape, not a particular
SHA or date; the merge and production SHA values can differ even when their trees and ordered
parents match. The e2e server uses the same locked dependencies, Playwright container, CI retry
setting, and generated rules artifact. Browser-test evidence expires after 24 hours to limit drift
in runner and external action behavior.

## Deploying the web player

1. Push `main` (the pre-push gate must pass or be skipped on purpose). Do not chain the deploy
   after the push in one command: a failed push must stop the deploy.
2. `gh workflow run webapp.yml -f deploy=production` (or `preview`).
3. The run is Build, e2e x3, then Deploy to Cloudflare Pages. The Deploy job checks out only
   `webapp/functions`, `webapp/tmdb` and `webapp/shared` (sparse), because wrangler bundles the poster
   proxy from them. Code both the page and the proxy import (`plain.ts`, `animeGuide.ts`) lives in
   `webapp/shared`, never under `tmdb/`: the dev server and the e2e mocks treat every `/tmdb/` URL as a poster call. A file the proxy imports from anywhere else needs adding there.
4. After it: open https://web.tmplayer.org and the `/tmdb/...` proxy answers JSON, not the page.

## Reading a red run

```sh
gh run list --limit 20
gh run view <id> --json jobs --jq '.jobs[]|select(.conclusion=="failure")|.name'
gh run view <id> --log-failed | sed 's/\x1b\[[0-9;]*m//g' | grep -E 'FAILED|Error|✘|exit code'
```

Kotlin lines starting `w:` are warnings, not the cause.

## Known causes of red, and what was done (2026-11)

| Symptom | Cause | State |
| --- | --- | --- |
| Web deploy: `Could not resolve ../src/...` | The proxy imported from `webapp/src`, which the sparse checkout lacks | Keep the proxy's imports inside `webapp/tmdb` or `webapp/shared` |
| Web e2e: 300+ failures, `ERR_CONNECTION_REFUSED` | The Vite dev server died mid-run: it served the icon package's index (6,000 icons, one 21 MB module) and Node aborted (V8 "Lazy deopt after a fast API call") | `vite.config.ts` rewrites each icon import to the one file it needs (`hugeiconsPerIcon`); the server also gets a 4 GB heap and a start timeout |
| Web e2e `home-defer.spec.ts` counts over the limit | Timing tests that need an idle machine | Tagged `@slow`, run with `pnpm e2e:full` |
| Android, ui and desktop unit tests: a different test fails each run (the search model tests `GlobalSearchViewModelTest`, `TitleSearchModelTest`, `TopicSearchScaleTest` fail on CI about every other run and never locally, cause not found) | Compose in Robolectric (and Compose Desktop) asserted right after an async write, or a frame came late on a loaded runner | Seven tests wait for the real end state. On CI only (`CI` set), `:core`, `:ui`, `:app` and `:desktop` tests that fail run again, twice at most (Gradle test-retry plugin); more than 25 failures are a real break and are not retried. A retry that passes shows as a pass: look at the test report for `retried` tests and fix those |
| Android: 200 test classes `classMethod FAILED` with `MavenArtifactFetcher` and an `IOException` | Robolectric could not download its Android jar from Maven Central | `android-check.yml` keeps `~/.m2/repository/org/robolectric` between runs (cache keyed on the version catalog); a run that finds the cache never downloads |
| Apple release: "not permitted to create pull requests" | A repo setting | **User only**: Settings, Actions, General, Workflow permissions, "Allow GitHub Actions to create and approve pull requests", or set the repository variable `APPLE_SOURCE_PUSH=true` |
| iOS archive failed on `SIZE_MAX` | A Kotlin name that is a C macro | Fixed (renamed) |

Still open: the Android job runs 50 to 60 minutes because `forkEvery = 1` in `app/build.gradle.kts`
starts a JVM per test class. Sharding it across jobs, or `forkEvery = 25` after the screenshot tests
were removed, is the lever. `release.yml` skips its tests only when it finds a green
`android-check.yml` run for the tagged commit on `main`; nothing runs that on a push, so the nightly
run is the only one that can match.

## Web tests

- `pnpm -C webapp check` types, `pnpm -C webapp test:unit` runs all node tests (about 1,000, in
  seconds), `pnpm -C webapp e2e` runs Playwright without the `@slow` tests, `pnpm -C webapp
  e2e:full` runs everything.
- Tag a new e2e test `@slow` in its title when it counts real time (rest timers, flings, idle CPU).
- Specs write their screenshots through `webapp/e2e/shots.ts`: a normal run puts them under the OS
  temp directory (`tmplayer-shots/`), so the tracked pictures in `design/` stay untouched. Set
  `WRITE_SHOTS=1` to refresh the tracked pictures. A new spec uses `shotsDir()` or `shotsUrl()`,
  never a `design/` path.
