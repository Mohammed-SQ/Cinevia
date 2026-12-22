from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from reuse_browser_tests import (
    AGGREGATE_NAMES,
    REQUIRED_BROWSER_JOBS,
    DEPLOY_JOB_NAME,
    DEPLOY_WORKFLOW_PATH,
    GitHubApi,
    REUSE_JOB_NAME,
    SHARD_NAMES,
    SHA_RE,
    TESTED_SHA_STEP,
    EvidenceUnavailable,
    commit_parts,
    inspect_reuse,
    requires_full_suite,
    verify_browser_jobs,
    validate_reuse_evidence,
    verify_source_run,
    has_successful_deployment,
)


SHA = "1" * 40
OTHER_SHA = "2" * 40
TREE = "3" * 40
BASE = "4" * 40
HEAD = "5" * 40
TESTED_SHA = "6" * 40
NOW = datetime(2026, 12, 22, 1, 0, tzinfo=timezone.utc)
REPO = "Mohammed-SQ/Cinevia"


def commit(
    tree: str = TREE,
    parents: tuple[str, ...] = (BASE, HEAD),
    sha: str = TESTED_SHA,
) -> dict:
    return {"sha": sha, "tree": {"sha": tree}, "parents": [{"sha": sha} for sha in parents]}


def production_commit() -> dict:
    return commit(sha=SHA)


def jobs(tested_sha: str = TESTED_SHA) -> list[dict]:
    result = []
    for name in REQUIRED_BROWSER_JOBS:
        result.append(
            {
                "name": name,
                "status": "completed",
                "conclusion": "success",
                "steps": [
                    {
                        "name": f"{TESTED_SHA_STEP}{tested_sha}",
                        "status": "completed",
                        "conclusion": "success",
                    }
                ],
            }
        )
    return result


def pr() -> dict:
    return {
        "number": 47,
        "merged_at": "2026-12-22T00:00:00Z",
        "merge_commit_sha": SHA,
        "base": {
            "ref": "samsung-remote-fix",
            "sha": BASE,
            "repo": {"full_name": REPO},
        },
        "head": {
            "ref": "feature",
            "sha": HEAD,
            "repo": {"full_name": REPO},
        },
    }


def run() -> dict:
    return {
        "id": 500,
        "workflow_id": 99,
        "path": ".github/workflows/webapp.yml@refs/pull/47/merge",
        "event": "pull_request",
        "head_sha": HEAD,
        "head_branch": "feature",
        "head_repository": {"full_name": REPO},
        "repository": {"full_name": REPO},
        "pull_requests": [{"number": 47}],
        "status": "completed",
        "conclusion": "success",
        "updated_at": "2026-12-22T00:59:00Z",
    }


def historical_pr52_evidence(
    tested_sha: str = "268df008f4ff37ce5d1230e5fad5fbb55d4ed29b",
    tested_tree: str = "6846de9111015db05e6802554ed3c0e15b4ffc5b",
    tested_parents: tuple[str, ...] = (
        "95bcd4ee94e31c35af54bb422eba8ac381a3dcd5",
        "a2a3b1b77dca02a2cc2dfbc799cc1ab48bf86e6c",
    ),
) -> tuple[dict, dict, dict, dict, list[dict]]:
    production_sha = "a743101eb779950f858f78eb8acf1ae6e5aea7fa"
    base_sha = "95bcd4ee94e31c35af54bb422eba8ac381a3dcd5"
    source_sha = "844be8eb48ebe831afa301f9570ebb81de07a434"
    production = commit(
        tree="47a6a58a45514fe925d175e3f03ad4b193344b2e",
        parents=(base_sha, source_sha),
        sha=production_sha,
    )
    merged_pr = {
        "number": 52,
        "merged_at": "2026-12-22T20:01:46Z",
        "merge_commit_sha": production_sha,
        "base": {
            "ref": "samsung-remote-fix",
            "sha": base_sha,
            "repo": {"full_name": REPO},
        },
        "head": {
            "ref": "copilot/fix-season-episode-classification-fairy-tail",
            "sha": source_sha,
            "repo": {"full_name": REPO},
        },
    }
    successful_run = run()
    successful_run.update({
        "id": 51101542686,
        "head_sha": source_sha,
        "head_branch": "copilot/fix-season-episode-classification-fairy-tail",
        "pull_requests": [{"number": 52}],
        "updated_at": "2026-12-22T17:31:10Z",
    })
    return (
        production,
        merged_pr,
        successful_run,
        commit(tree=tested_tree, parents=tested_parents, sha=tested_sha),
        jobs(tested_sha),
    )


def historical_pr56_evidence() -> tuple[dict, dict, dict, dict, list[dict]]:
    production_sha = "f7b312318ba93542886a8b1042f1b10c811883f0"
    tested_sha = "afbbd719598503a367bcfea7179a81eba7f69685"
    base_sha = "38b9d3ab8ac26681e0fd563ddec19e63cb3eb710"
    source_sha = "3a4efc00f3efad01e12e61619f702024e86ad161"
    tree_sha = "9e5b3d49fe29c22bbc8768b21152dd3f61d0c121"
    production = commit(tree=tree_sha, parents=(base_sha, source_sha), sha=production_sha)
    merged_pr = {
        "number": 56,
        "merged_at": "2026-12-22T22:49:56Z",
        "merge_commit_sha": production_sha,
        "base": {
            "ref": "samsung-remote-fix",
            "sha": base_sha,
            "repo": {"full_name": REPO},
        },
        "head": {
            "ref": "copilot/samsung-remote-fix-rename-homepage-branding",
            "sha": source_sha,
            "repo": {"full_name": REPO},
        },
    }
    successful_run = run()
    successful_run.update({
        "id": 51186956030,
        "workflow_id": 433751500,
        "path": ".github/workflows/webapp.yml",
        "head_sha": source_sha,
        "head_branch": "copilot/samsung-remote-fix-rename-homepage-branding",
        "pull_requests": [{"number": 56}],
        "updated_at": "2026-12-22T22:48:01Z",
    })
    return (
        production,
        merged_pr,
        successful_run,
        commit(tree=tree_sha, parents=(base_sha, source_sha), sha=tested_sha),
        jobs(tested_sha),
    )


class FakeApi:
    def __init__(self) -> None:
        self.files: list[dict] = []
        self.ahead_by = 2
        self.failure: str | None = None
        self.pull_request = pr()
        self.workflow_run = run()
        self.workflow_run["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.source_workflow_run = {
            "workflow_id": 99,
            "event": "push",
            "head_sha": SHA,
            "head_branch": "samsung-remote-fix",
            "head_repository": {"full_name": REPO},
            "repository": {"full_name": REPO},
            "status": "completed",
            "conclusion": "success",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self.browser_jobs = jobs()
        self.tested_commit = commit()
        self.source_jobs = []
        self.branch_sha = SHA
        self.deployment_runs: list[dict] = []
        self.deployment_jobs: dict[int, list[dict]] = {}

    def object(self, path: str, params: dict | None = None) -> dict:
        if self.failure:
            raise EvidenceUnavailable(self.failure)
        if path.endswith(f"/git/ref/heads/samsung-remote-fix"):
            return {"object": {"sha": self.branch_sha}}
        if path.endswith("/actions/workflows/webapp.yml"):
            return {"id": 99, "path": ".github/workflows/webapp.yml", "state": "active"}
        if path.endswith("/actions/workflows/deploy-verified.yml"):
            return {"id": 101, "path": DEPLOY_WORKFLOW_PATH, "state": "active"}
        if path.endswith(f"/git/commits/{SHA}"):
            return production_commit()
        if "/compare/" in path:
            commits = [{"sha": f"{number:040x}"} for number in range(self.ahead_by)]
            return {
                "status": "ahead",
                "ahead_by": self.ahead_by,
                "total_commits": self.ahead_by,
                "commits": commits,
                "files": self.files,
            }
        if path.endswith("/actions/workflows/99/runs"):
            return {"total_count": 1, "workflow_runs": [self.workflow_run]}
        if path.endswith("/actions/runs/700"):
            return self.source_workflow_run
        if path.endswith(f"/git/commits/{TESTED_SHA}"):
            return self.tested_commit
        raise AssertionError(f"Unexpected API object request: {path}")

    def pages(self, path: str, params: dict | None = None) -> list:
        if self.failure:
            raise EvidenceUnavailable(self.failure)
        if path.endswith(f"/commits/{HEAD}/pulls"):
            return [self.pull_request]
        raise AssertionError(f"Unexpected API list request: {path}")

    def endpoint_pages(self, path: str, params: dict | None = None) -> dict:
        if self.failure:
            raise EvidenceUnavailable(self.failure)
        if path.endswith("/actions/runs/700/jobs"):
            return {"jobs": self.source_jobs}
        if path.endswith(f"/actions/runs/{self.workflow_run['id']}/jobs"):
            return {"jobs": self.browser_jobs}
        if "/actions/runs/" in path and path.endswith("/jobs"):
            run_id = int(path.rsplit("/", 2)[-2])
            if run_id in self.deployment_jobs:
                return {"jobs": self.deployment_jobs[run_id]}
        raise AssertionError(f"Unexpected API jobs request: {path}")

    def workflow_runs(self, path: str, params: dict | None = None) -> list[dict]:
        if self.failure:
            raise EvidenceUnavailable(self.failure)
        if path.endswith("/actions/workflows/101/runs"):
            return self.deployment_runs
        raise AssertionError(f"Unexpected API workflow-runs request: {path}")


def deployment_run(
    run_id: int,
    source_sha: str = SHA,
    *,
    head_sha: str = OTHER_SHA,
    conclusion: str = "success",
    deploy_conclusion: str = "success",
) -> tuple[dict, list[dict]]:
    return (
        {
            "id": run_id,
            "workflow_id": 101,
            "path": f"{DEPLOY_WORKFLOW_PATH}@refs/heads/samsung-remote-fix",
            "event": "workflow_run",
            "head_sha": head_sha,
            "status": "completed",
            "conclusion": conclusion,
            "display_title": (
                f"CINEVIA verified deployment source-sha-{source_sha} source-run-700"
            ),
        },
        [{
            "name": DEPLOY_JOB_NAME,
            "status": "completed",
            "conclusion": deploy_conclusion,
        }],
    )


class ReuseEvidenceTests(unittest.TestCase):
    def decide(
        self,
        *,
        changed_paths: list[str] | None = None,
        pr_value: dict | None = None,
        run_value: dict | None = None,
        tested: dict | None = None,
        browser_jobs: list[dict] | None = None,
    ) -> str:
        return validate_reuse_evidence(
            production_commit(),
            SHA,
            changed_paths or [],
            pr_value or pr(),
            run_value or run(),
            tested or commit(),
            jobs() if browser_jobs is None else browser_jobs,
            99,
            REPO,
            NOW,
        )

    def test_accepts_exact_merge_tree_parents_and_all_browser_jobs(self) -> None:
        reason = self.decide()
        self.assertIn("PR #47", reason)

    def test_historical_pr52_evidence_rejects_stale_tested_merge(self) -> None:
        evidence = historical_pr52_evidence()
        with self.assertRaisesRegex(EvidenceUnavailable, "trees differ"):
            validate_reuse_evidence(
                evidence[0],
                evidence[0]["sha"],
                [],
                evidence[1],
                evidence[2],
                evidence[3],
                evidence[4],
                99,
                REPO,
                datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc),
            )

    def test_historical_pr52_can_reuse_only_matching_tested_merge_evidence(self) -> None:
        evidence = historical_pr52_evidence(
            tested_sha=TESTED_SHA,
            tested_tree="47a6a58a45514fe925d175e3f03ad4b193344b2e",
            tested_parents=(
                "95bcd4ee94e31c35af54bb422eba8ac381a3dcd5",
                "844be8eb48ebe831afa301f9570ebb81de07a434",
            ),
        )
        reason = validate_reuse_evidence(
            evidence[0],
            evidence[0]["sha"],
            [],
            evidence[1],
            evidence[2],
            evidence[3],
            evidence[4],
            99,
            REPO,
            datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc),
        )
        self.assertIn("PR #52", reason)
        self.assertIn("51101542686", reason)

    def test_historical_pr56_evidence_has_exact_tree_and_ordered_parents(self) -> None:
        evidence = historical_pr56_evidence()
        reason = validate_reuse_evidence(
            evidence[0],
            evidence[0]["sha"],
            [],
            evidence[1],
            evidence[2],
            evidence[3],
            evidence[4],
            433751500,
            REPO,
            datetime(2026, 12, 22, 22, 55, tzinfo=timezone.utc),
        )
        self.assertIn("PR #56", reason)
        self.assertIn("51186956030", reason)
        self.assertIn("afbbd719598503a367bcfea7179a81eba7f69685", reason)

        with self.assertRaisesRegex(EvidenceUnavailable, "trees differ"):
            validate_reuse_evidence(
                evidence[0],
                evidence[0]["sha"],
                [],
                evidence[1],
                evidence[2],
                commit(tree=OTHER_SHA, parents=(BASE, HEAD), sha=evidence[3]["sha"]),
                evidence[4],
                433751500,
                REPO,
                datetime(2026, 12, 22, 22, 55, tzinfo=timezone.utc),
            )
        with self.assertRaisesRegex(EvidenceUnavailable, "ordered parents differ"):
            validate_reuse_evidence(
                evidence[0],
                evidence[0]["sha"],
                [],
                evidence[1],
                evidence[2],
                commit(
                    tree="9e5b3d49fe29c22bbc8768b21152dd3f61d0c121",
                    parents=(
                        "3a4efc00f3efad01e12e61619f702024e86ad161",
                        "38b9d3ab8ac26681e0fd563ddec19e63cb3eb710",
                    ),
                    sha=evidence[3]["sha"],
                ),
                evidence[4],
                433751500,
                REPO,
                datetime(2026, 12, 22, 22, 55, tzinfo=timezone.utc),
            )

    def test_rejects_pr_base_sha_that_differs_from_first_merge_parent(self) -> None:
        merged_pr = pr()
        merged_pr["base"]["sha"] = OTHER_SHA
        with self.assertRaisesRegex(EvidenceUnavailable, "No unique merged"):
            self.decide(pr_value=merged_pr)

    def test_inspect_reuse_accepts_verified_api_evidence(self) -> None:
        accepted, reason = inspect_reuse(
            FakeApi(), REPO, SHA, "refs/heads/samsung-remote-fix"
        )
        self.assertTrue(accepted, reason)
        self.assertIn(f"tested merge {TESTED_SHA}", reason)

    def test_accepts_one_two_and_multiple_pr_commit_comparisons(self) -> None:
        for ahead_by in (2, 3, 8):
            with self.subTest(ahead_by=ahead_by):
                api = FakeApi()
                api.ahead_by = ahead_by
                accepted, reason = inspect_reuse(
                    api, REPO, SHA, "refs/heads/samsung-remote-fix"
                )
                self.assertTrue(accepted, reason)

    def test_inspect_reuse_falls_back_for_infrastructure_or_bad_evidence(self) -> None:
        api = FakeApi()
        api.files = [{"filename": ".github/workflows/webapp.yml"}]
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("infrastructure changed", reason)

        api = FakeApi()
        api.workflow_run["conclusion"] = "failure"
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("incomplete or incompatible", reason)

        api = FakeApi()
        api.tested_commit = commit(tree=OTHER_SHA)
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("trees differ", reason)

    def test_api_errors_missing_pr_and_renamed_infrastructure_force_full_suite(self) -> None:
        api = FakeApi()
        api.failure = "GitHub API request failed"
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("GitHub API request failed", reason)

        api = FakeApi()
        api.pull_request = None
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("missing or ambiguous", reason)

        api = FakeApi()
        api.ahead_by = 0
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("incomplete or ambiguous", reason)

        api = FakeApi()
        api.files = [{
            "filename": "automation/renamed-webapp.yml",
            "previous_filename": ".github/workflows/webapp.yml",
        }]
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("infrastructure changed", reason)

    def test_expired_pr_evidence_falls_back_to_full_suite(self) -> None:
        api = FakeApi()
        api.workflow_run["updated_at"] = (
            datetime.now(timezone.utc) - timedelta(hours=24, seconds=1)
        ).isoformat()
        accepted, reason = inspect_reuse(api, REPO, SHA, "refs/heads/samsung-remote-fix")
        self.assertFalse(accepted)
        self.assertIn("older than 24 hours", reason)

    def test_deploy_verification_accepts_full_and_revalidates_reuse_paths(self) -> None:
        full_api = FakeApi()
        full_api.source_jobs = [
            {"name": name, "status": "completed", "conclusion": "success"}
            for name in ("Build", "Credentialed web and TV builds", REUSE_JOB_NAME)
        ] + jobs(SHA)
        mode, _ = verify_source_run(
            full_api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
        )
        self.assertEqual(mode, "full")

        reuse_api = FakeApi()
        reuse_api.source_jobs = [
            {"name": name, "status": "completed", "conclusion": "success"}
            for name in ("Build", "Credentialed web and TV builds", REUSE_JOB_NAME)
        ] + [
            {
                "name": name,
                "status": "completed",
                "conclusion": "skipped" if name in SHARD_NAMES else "success",
            }
            for name in REQUIRED_BROWSER_JOBS
        ]
        mode, _ = verify_source_run(
            reuse_api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
        )
        self.assertEqual(mode, "reuse")

        with self.assertRaisesRegex(EvidenceUnavailable, "successful trusted-branch"):
            verify_source_run(
                reuse_api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "workflow_dispatch"
            )
        with self.assertRaisesRegex(EvidenceUnavailable, "Trusted branch tip"):
            verify_source_run(
                reuse_api, REPO, OTHER_SHA, "refs/heads/samsung-remote-fix", "700", "push"
            )

        reuse_api.tested_commit = commit(tree=OTHER_SHA)
        with self.assertRaisesRegex(EvidenceUnavailable, "without valid reuse evidence"):
            verify_source_run(
                reuse_api, REPO, SHA, "refs/heads/samsung-remote-fix", "700"
            )

    def test_source_verification_accepts_skipped_matrix_placeholders_as_reuse(self) -> None:
        api = FakeApi()
        api.source_jobs = [
            {
                "name": name,
                "status": "completed",
                "conclusion": "success",
            }
            for name in ("Build", "Credentialed web and TV builds", REUSE_JOB_NAME)
        ] + [
            {
                "name": "E2E chromium shard ${{ matrix.shard }}/4",
                "status": "completed",
                "conclusion": "skipped",
            },
            {
                "name": "E2E webkit shard ${{ matrix.shard }}/4",
                "status": "completed",
                "conclusion": "skipped",
            },
            {
                "name": "End to end (webkit-iphone)",
                "status": "completed",
                "conclusion": "skipped",
            },
            *[
                {
                    "name": name,
                    "status": "completed",
                    "conclusion": "success",
                }
                for name in AGGREGATE_NAMES
            ],
        ]
        mode, _ = verify_source_run(
            api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
        )
        self.assertEqual(mode, "reuse")

    def test_source_verification_never_treats_successful_or_ambiguous_placeholders_as_full(self) -> None:
        api = FakeApi()
        common_jobs = [
            {
                "name": name,
                "status": "completed",
                "conclusion": "success",
            }
            for name in ("Build", "Credentialed web and TV builds", REUSE_JOB_NAME)
        ]
        skipped_jobs = [
            {
                "name": name,
                "status": "completed",
                "conclusion": "skipped",
            }
            for name in (
                "E2E webkit shard ${{ matrix.shard }}/4",
                "End to end (webkit-iphone)",
            )
        ] + [
            {
                "name": name,
                "status": "completed",
                "conclusion": "success",
            }
            for name in AGGREGATE_NAMES
        ]
        api.source_jobs = common_jobs + [
            {
                "name": "E2E chromium shard ${{ matrix.shard }}/4",
                "status": "completed",
                "conclusion": "success",
            },
            *skipped_jobs,
        ]
        with self.assertRaisesRegex(EvidenceUnavailable, "did not confirm skipped tests"):
            verify_source_run(
                api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
            )

        api.source_jobs = common_jobs + [
            {
                "name": "E2E chromium shard ${{ matrix.shard }}/4",
                "status": "completed",
                "conclusion": "skipped",
            },
            {
                "name": "E2E chromium shard ${{ matrix.shard }}/4",
                "status": "completed",
                "conclusion": "skipped",
            },
            *skipped_jobs,
        ]
        with self.assertRaisesRegex(EvidenceUnavailable, "ambiguous matrix job"):
            verify_source_run(
                api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
            )

    def test_automatic_push_verification_rejects_non_push_and_stale_sources(self) -> None:
        api = FakeApi()
        api.source_jobs = [
            {"name": name, "status": "completed", "conclusion": "success"}
            for name in ("Build", "Credentialed web and TV builds", REUSE_JOB_NAME)
        ] + jobs(SHA)
        mode, _ = verify_source_run(
            api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
        )
        self.assertEqual(mode, "full")

        api.source_workflow_run["event"] = "workflow_dispatch"
        with self.assertRaisesRegex(EvidenceUnavailable, "successful trusted-branch"):
            verify_source_run(
                api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
            )
        api.source_workflow_run["event"] = "push"
        api.branch_sha = OTHER_SHA
        with self.assertRaisesRegex(EvidenceUnavailable, "Trusted branch tip"):
            verify_source_run(
                api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
            )

    def test_duplicate_detection_uses_source_sha_not_listener_head_sha(self) -> None:
        api = FakeApi()
        self.assertFalse(has_successful_deployment(api, REPO, SHA, "800"))

        run_value, deploy_jobs = deployment_run(801, head_sha=OTHER_SHA)
        api.deployment_runs = [run_value]
        api.deployment_jobs[801] = deploy_jobs
        self.assertTrue(has_successful_deployment(api, REPO, SHA, "800"))
        self.assertFalse(has_successful_deployment(api, REPO, OTHER_SHA, "800"))
        self.assertFalse(has_successful_deployment(api, REPO, SHA, "801"))

    def test_duplicate_detection_requires_successful_deploy_and_fails_closed(self) -> None:
        api = FakeApi()
        run_value, deploy_jobs = deployment_run(801, deploy_conclusion="skipped")
        api.deployment_runs = [run_value]
        api.deployment_jobs[801] = deploy_jobs
        self.assertFalse(has_successful_deployment(api, REPO, SHA))

        api.deployment_jobs[801] = []
        with self.assertRaisesRegex(EvidenceUnavailable, "missing or ambiguous deploy job"):
            has_successful_deployment(api, REPO, SHA)

        api.failure = "GitHub API request failed"
        with self.assertRaisesRegex(EvidenceUnavailable, "GitHub API request failed"):
            has_successful_deployment(api, REPO, SHA)

    def test_workflow_run_pagination_must_be_complete(self) -> None:
        api = object.__new__(GitHubApi)
        api.base_url = "https://api.github.com/"
        api.origin = "api.github.com"
        responses = iter([
            (
                {"total_count": 2, "workflow_runs": [{"id": 1}]},
                '<https://api.github.com/repos/runs?page=2>; rel="next"',
            ),
            ({"total_count": 2, "workflow_runs": [{"id": 2}]}, None),
        ])
        api.get = lambda _url: next(responses)
        self.assertEqual(
            [run_value["id"] for run_value in api.workflow_runs("repos/runs")],
            [1, 2],
        )

        api.get = lambda _url: ({"total_count": 2, "workflow_runs": [{"id": 1}]}, None)
        with self.assertRaisesRegex(EvidenceUnavailable, "pagination is incomplete"):
            api.workflow_runs("repos/runs")

    def test_manual_full_test_run_is_a_safe_expiry_recovery_source(self) -> None:
        api = FakeApi()
        api.source_workflow_run["event"] = "workflow_dispatch"
        api.source_jobs = [
            {"name": name, "status": "completed", "conclusion": "success"}
            for name in ("Build", "Credentialed web and TV builds")
        ] + [
            {"name": REUSE_JOB_NAME, "status": "completed", "conclusion": "skipped"},
            {"name": "Deploy to Cloudflare Pages", "status": "completed", "conclusion": "skipped"},
        ] + jobs(SHA)
        api.workflow_run["updated_at"] = (
            datetime.now(timezone.utc) - timedelta(hours=25)
        ).isoformat()
        mode, _ = verify_source_run(
            api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "workflow_dispatch"
        )
        self.assertEqual(mode, "full")
        with self.assertRaisesRegex(EvidenceUnavailable, "successful trusted-branch"):
            verify_source_run(
                api, REPO, SHA, "refs/heads/samsung-remote-fix", "700", "push"
            )

        deploy_job = next(
            item for item in api.source_jobs
            if item["name"] == "Deploy to Cloudflare Pages"
        )
        deploy_job["conclusion"] = "success"
        with self.assertRaisesRegex(EvidenceUnavailable, "must not deploy"):
            verify_source_run(api, REPO, SHA, "refs/heads/samsung-remote-fix", "700")

        deploy_job["conclusion"] = "skipped"
        api.source_workflow_run["updated_at"] = (
            datetime.now(timezone.utc) - timedelta(hours=24, seconds=1)
        ).isoformat()
        with self.assertRaisesRegex(EvidenceUnavailable, "older than 24 hours"):
            verify_source_run(api, REPO, SHA, "refs/heads/samsung-remote-fix", "700")

    def test_rejects_expired_full_push_test_results(self) -> None:
        api = FakeApi()
        api.source_jobs = [
            {"name": name, "status": "completed", "conclusion": "success"}
            for name in ("Build", "Credentialed web and TV builds", REUSE_JOB_NAME)
        ] + jobs(SHA)
        api.source_workflow_run["updated_at"] = (
            datetime.now(timezone.utc) - timedelta(hours=24, seconds=1)
        ).isoformat()
        with self.assertRaisesRegex(EvidenceUnavailable, "Source browser-test evidence is older"):
            verify_source_run(api, REPO, SHA, "refs/heads/samsung-remote-fix", "700")

    def test_rejects_tree_or_ordered_parent_mismatch(self) -> None:
        with self.assertRaisesRegex(EvidenceUnavailable, "trees differ"):
            self.decide(tested=commit(tree=OTHER_SHA))
        with self.assertRaisesRegex(EvidenceUnavailable, "ordered parents differ"):
            self.decide(tested=commit(parents=(HEAD, BASE)))

    def test_rejects_single_parent_or_invalid_commit_metadata(self) -> None:
        with self.assertRaisesRegex(EvidenceUnavailable, "invalid parent"):
            commit_parts({"tree": {"sha": TREE}, "parents": [{"sha": "bad"}]})

    def test_forces_full_suite_for_ci_and_browser_harness_changes(self) -> None:
        for path in (
            ".github/workflows/webapp.yml",
            ".github/workflows/deploy-verified.yml",
            "scripts/ci/reuse_browser_tests.py",
            "webapp/e2e/player.spec.ts",
            "webapp/playwright.config.ts",
            "webapp/pnpm-lock.yaml",
        ):
            with self.subTest(path=path):
                self.assertTrue(requires_full_suite([path]))
        self.assertFalse(requires_full_suite(["webapp/src/player/Chrome.tsx", "docs/CI.md"]))
        with self.assertRaisesRegex(EvidenceUnavailable, "infrastructure changed"):
            self.decide(changed_paths=[".github/workflows/webapp.yml"])

    def test_rejects_pr_from_wrong_branch_or_parent_sha(self) -> None:
        wrong = pr()
        wrong["base"]["sha"] = OTHER_SHA
        with self.assertRaisesRegex(EvidenceUnavailable, "No unique merged"):
            validate_reuse_evidence(
                production_commit(), SHA, [], wrong, run(), commit(), jobs(), 99, REPO, NOW
            )
        wrong = pr()
        wrong["base"]["ref"] = "main"
        with self.assertRaisesRegex(EvidenceUnavailable, "No unique merged"):
            validate_reuse_evidence(
                production_commit(), SHA, [], wrong, run(), commit(), jobs(), 99, REPO, NOW
            )

    def test_rejects_wrong_workflow_identity_or_unsuccessful_run(self) -> None:
        wrong = run()
        wrong["workflow_id"] = 100
        with self.assertRaisesRegex(EvidenceUnavailable, "incomplete or incompatible"):
            self.decide(run_value=wrong)
        wrong = run()
        wrong["conclusion"] = "failure"
        with self.assertRaisesRegex(EvidenceUnavailable, "incomplete or incompatible"):
            self.decide(run_value=wrong)

    def test_accepts_run_metadata_when_github_omits_pr_associations(self) -> None:
        run_without_associations = run()
        run_without_associations["pull_requests"] = []
        self.assertIn("PR #47", self.decide(run_value=run_without_associations))

    def test_rejects_malformed_or_conflicting_pr_run_association(self) -> None:
        for associations in (None, [{"number": 48}], [{"number": 47}, {"number": 47}]):
            with self.subTest(associations=associations):
                wrong = run()
                wrong["pull_requests"] = associations
                with self.assertRaises(EvidenceUnavailable):
                    self.decide(run_value=wrong)

    def test_rejects_old_successful_run(self) -> None:
        old = run()
        old["updated_at"] = (NOW - timedelta(hours=24, seconds=1)).isoformat()
        with self.assertRaisesRegex(EvidenceUnavailable, "older than 24 hours"):
            self.decide(run_value=old)

    def test_rejects_missing_failed_duplicate_or_mixed_sha_jobs(self) -> None:
        missing = jobs()[:-1]
        with self.assertRaisesRegex(EvidenceUnavailable, "missing or ambiguous"):
            self.decide(browser_jobs=missing)
        failed = jobs()
        failed[0]["conclusion"] = "failure"
        with self.assertRaisesRegex(EvidenceUnavailable, "did not succeed"):
            self.decide(browser_jobs=failed)
        duplicate = jobs() + [jobs()[0]]
        with self.assertRaisesRegex(EvidenceUnavailable, "missing or ambiguous"):
            verify_browser_jobs(duplicate)
        mixed = jobs()
        mixed[0]["steps"][0]["name"] = f"{TESTED_SHA_STEP}{OTHER_SHA}"
        with self.assertRaisesRegex(EvidenceUnavailable, "one tested merge SHA"):
            self.decide(browser_jobs=mixed)

    def test_rejects_missing_or_invalid_checked_out_sha(self) -> None:
        bad = jobs()
        bad[0]["steps"][0]["conclusion"] = "failure"
        with self.assertRaisesRegex(EvidenceUnavailable, "verification did not succeed"):
            self.decide(browser_jobs=bad)
        bad = jobs()
        bad[0]["steps"][0]["name"] = f"{TESTED_SHA_STEP}not-a-sha"
        with self.assertRaisesRegex(EvidenceUnavailable, "one tested merge SHA"):
            self.decide(browser_jobs=bad)
        self.assertTrue(SHA_RE.fullmatch(SHA))


if __name__ == "__main__":
    unittest.main()
