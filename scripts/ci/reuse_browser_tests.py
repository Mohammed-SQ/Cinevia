#!/usr/bin/env python3
"""Fail closed to full browser tests unless a recent PR run proves equivalent inputs."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

BRANCH = "samsung-remote-fix"
WORKFLOW_PATH = ".github/workflows/webapp.yml"
MAX_AGE = timedelta(hours=24)
MAX_COMPARE_FILES = 300
TESTED_SHA_STEP = "Verify checked-out source "

CHROMIUM_SHARD_NAMES = tuple(f"E2E chromium shard {shard}/4" for shard in range(1, 5))
WEBKIT_SHARD_NAMES = tuple(f"E2E webkit shard {shard}/4" for shard in range(1, 5))
MATRIX_SHARD_GROUPS = (
    (CHROMIUM_SHARD_NAMES, "E2E chromium shard ${{ matrix.shard }}/4"),
    (WEBKIT_SHARD_NAMES, "E2E webkit shard ${{ matrix.shard }}/4"),
)
SHARD_NAMES = (*CHROMIUM_SHARD_NAMES, *WEBKIT_SHARD_NAMES, "End to end (webkit-iphone)")
AGGREGATE_NAMES = ("End to end (chromium)", "End to end (webkit)")
REQUIRED_BROWSER_JOBS = (*SHARD_NAMES, *AGGREGATE_NAMES)
REUSE_JOB_NAME = "Verify PR browser test reuse"
DEPLOY_WORKFLOW_PATH = ".github/workflows/deploy-verified.yml"
DEPLOY_JOB_NAME = "Deploy verified artifact to Cloudflare Pages"
DEPLOYMENT_TITLE_PREFIX = "CINEVIA verified deployment source-sha-"

INFRASTRUCTURE_FILES = {
    "webapp/package.json",
    "webapp/pnpm-lock.yaml",
    "webapp/playwright.config.ts",
    "webapp/vite.config.ts",
    "webapp/e2e/vite.e2e.ts",
}
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class EvidenceUnavailable(Exception):
    """Evidence was missing, invalid, or could not be independently checked."""


class GitHubApi:
    def __init__(self) -> None:
        token = os.environ.get("GH_TOKEN", "")
        api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
        if not token:
            raise EvidenceUnavailable("GH_TOKEN is unavailable")
        self.base_url = f"{api_url}/"
        self.origin = urllib.parse.urlsplit(self.base_url).netloc
        self.token = token

    def get(self, url: str) -> tuple[Any, str | None]:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "User-Agent": "CINEVIA-post-merge-test-reuse",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = json.loads(response.read())
                return payload, response.headers.get("Link")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise EvidenceUnavailable(f"GitHub API request failed: {exc}") from exc

    def pages(self, path: str, params: dict[str, str] | None = None) -> list[Any]:
        query = urllib.parse.urlencode(params or {})
        url = urllib.parse.urljoin(self.base_url, path.lstrip("/"))
        if query:
            url = f"{url}?{query}"
        values: list[Any] = []
        while url:
            if urllib.parse.urlsplit(url).netloc != self.origin:
                raise EvidenceUnavailable("GitHub API pagination changed origin")
            payload, links = self.get(url)
            if not isinstance(payload, list):
                raise EvidenceUnavailable("GitHub API returned an unexpected list response")
            values.extend(payload)
            url = self._next_link(links)
        return values

    def endpoint_pages(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        query = urllib.parse.urlencode(params or {})
        url = urllib.parse.urljoin(self.base_url, path.lstrip("/"))
        if query:
            url = f"{url}?{query}"
        payload, links = self.get(url)
        if not isinstance(payload, dict):
            raise EvidenceUnavailable("GitHub API returned an unexpected object response")
        values = payload.get("jobs")
        total_count = payload.get("total_count")
        if not isinstance(values, list) or not isinstance(total_count, int):
            raise EvidenceUnavailable("GitHub API response has no jobs")
        if any(not isinstance(job, dict) for job in values):
            raise EvidenceUnavailable("GitHub API returned an invalid job entry")
        jobs = list(values)
        while (url := self._next_link(links)):
            if urllib.parse.urlsplit(url).netloc != self.origin:
                raise EvidenceUnavailable("GitHub API pagination changed origin")
            payload, links = self.get(url)
            if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
                raise EvidenceUnavailable("GitHub API returned invalid job pagination")
            if any(not isinstance(job, dict) for job in payload["jobs"]):
                raise EvidenceUnavailable("GitHub API returned an invalid paginated job entry")
            jobs.extend(payload["jobs"])
        if len(jobs) != total_count:
            raise EvidenceUnavailable("GitHub API job pagination is incomplete")
        return {"jobs": jobs}

    def workflow_runs(self, path: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        query = urllib.parse.urlencode(params or {})
        url = urllib.parse.urljoin(self.base_url, path.lstrip("/"))
        if query:
            url = f"{url}?{query}"
        runs: list[dict[str, Any]] = []
        expected_count: int | None = None
        while url:
            if urllib.parse.urlsplit(url).netloc != self.origin:
                raise EvidenceUnavailable("GitHub API pagination changed origin")
            payload, links = self.get(url)
            if not isinstance(payload, dict):
                raise EvidenceUnavailable("GitHub API returned an unexpected workflow-run response")
            values = payload.get("workflow_runs")
            total_count = payload.get("total_count")
            if (
                not isinstance(values, list)
                or not isinstance(total_count, int)
                or total_count < 0
                or any(not isinstance(run, dict) for run in values)
                or (expected_count is not None and total_count != expected_count)
            ):
                raise EvidenceUnavailable("GitHub API returned invalid workflow-run pagination")
            expected_count = total_count
            runs.extend(values)
            url = self._next_link(links)
        if expected_count is None or len(runs) != expected_count:
            raise EvidenceUnavailable("GitHub API workflow-run pagination is incomplete")
        return runs

    @staticmethod
    def _next_link(header: str | None) -> str | None:
        if not header:
            return None
        for part in header.split(","):
            match = re.match(r'\s*<([^>]+)>;\s*rel="([^"]+)"', part)
            if match and match.group(2) == "next":
                return match.group(1)
        return None

    def object(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        query = urllib.parse.urlencode(params or {})
        url = urllib.parse.urljoin(self.base_url, path.lstrip("/"))
        if query:
            url = f"{url}?{query}"
        payload, _ = self.get(url)
        if not isinstance(payload, dict):
            raise EvidenceUnavailable("GitHub API returned an unexpected object response")
        return payload


def repository_context() -> tuple[str, str, str]:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    sha = os.environ.get("GITHUB_SHA", "")
    ref = os.environ.get("GITHUB_REF", "")
    if not repo or not SHA_RE.fullmatch(sha):
        raise EvidenceUnavailable("Repository or commit context is invalid")
    return repo, sha, ref


def commit_parts(commit: dict[str, Any]) -> tuple[str, tuple[str, ...]]:
    tree = commit.get("tree")
    parents = commit.get("parents")
    tree_sha = tree.get("sha") if isinstance(tree, dict) else None
    if not isinstance(tree_sha, str) or not SHA_RE.fullmatch(tree_sha):
        raise EvidenceUnavailable("Commit has no valid tree SHA")
    if not isinstance(parents, list):
        raise EvidenceUnavailable("Commit has no valid parent list")
    parent_shas = tuple(
        parent.get("sha", "") for parent in parents if isinstance(parent, dict)
    )
    if len(parent_shas) != len(parents) or any(not SHA_RE.fullmatch(parent) for parent in parent_shas):
        raise EvidenceUnavailable("Commit has an invalid parent SHA")
    return tree_sha, parent_shas


def requires_full_suite(paths: list[str]) -> bool:
    return any(
        path.startswith((".github/workflows/", "scripts/ci/", "webapp/e2e/"))
        or path in INFRASTRUCTURE_FILES
        for path in paths
    )


def parse_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise EvidenceUnavailable("Workflow run has no timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise EvidenceUnavailable("Workflow run timestamp is invalid") from exc
    if parsed.tzinfo is None:
        raise EvidenceUnavailable("Workflow run timestamp has no timezone")
    return parsed.astimezone(timezone.utc)


def verify_pr(pr: dict[str, Any], repo: str, merge_sha: str, parents: tuple[str, ...]) -> int:
    base = pr.get("base")
    head = pr.get("head")
    base_repo = base.get("repo") if isinstance(base, dict) else None
    head_repo = head.get("repo") if isinstance(head, dict) else None
    if (
        not isinstance(base, dict)
        or not isinstance(head, dict)
        or not isinstance(base_repo, dict)
        or not isinstance(head_repo, dict)
        or base.get("ref") != BRANCH
        or base.get("sha") != parents[0]
        or head.get("sha") != parents[1]
        or base_repo.get("full_name") != repo
        or head_repo.get("full_name") != repo
        or pr.get("merge_commit_sha") != merge_sha
        or not pr.get("merged_at")
    ):
        raise EvidenceUnavailable("No unique merged same-repository PR matches the merge parents")
    number = pr.get("number")
    if not isinstance(number, int) or number < 1:
        raise EvidenceUnavailable("Matching PR has no valid number")
    return number


def verify_run_metadata(
    run: dict[str, Any],
    workflow_id: int,
    repo: str,
    pr_number: int,
    source_sha: str,
    branch: str,
    now: datetime,
) -> None:
    run_path = run.get("path")
    workflow_path = run_path.split("@", 1)[0] if isinstance(run_path, str) else ""
    pull_requests = run.get("pull_requests")
    matching_prs = [
        item for item in pull_requests if isinstance(item, dict) and item.get("number") == pr_number
    ] if isinstance(pull_requests, list) else []
    if (
        run.get("workflow_id") != workflow_id
        or workflow_path != WORKFLOW_PATH
        or run.get("event") != "pull_request"
        or run.get("head_sha") != source_sha
        or run.get("head_branch") != branch
        or not isinstance(run.get("head_repository"), dict)
        or run["head_repository"].get("full_name") != repo
        or not isinstance(run.get("repository"), dict)
        or run["repository"].get("full_name") != repo
        or not isinstance(pull_requests, list)
        or (pull_requests and len(matching_prs) != 1)
        or run.get("status") != "completed"
        or run.get("conclusion") != "success"
    ):
        raise EvidenceUnavailable("Latest matching PR workflow run is incomplete or incompatible")
    updated_at = parse_time(run.get("updated_at"))
    if updated_at > now + timedelta(minutes=5) or now - updated_at > MAX_AGE:
        raise EvidenceUnavailable("Successful PR browser-test evidence is older than 24 hours")


def verify_browser_jobs(jobs: list[dict[str, Any]]) -> None:
    expected = (*REQUIRED_BROWSER_JOBS,)
    by_name: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        name = job.get("name")
        if isinstance(name, str) and name in expected:
            by_name.setdefault(name, []).append(job)
    if set(by_name) != set(expected) or any(len(by_name[name]) != 1 for name in expected):
        raise EvidenceUnavailable("Required browser test jobs are missing or ambiguous")

    tested_shas: set[str] = set()
    for name in expected:
        job = by_name[name][0]
        if job.get("status") != "completed" or job.get("conclusion") != "success":
            raise EvidenceUnavailable(f"Required browser test job did not succeed: {name}")
        if name in AGGREGATE_NAMES:
            continue
        steps = job.get("steps")
        if not isinstance(steps, list):
            raise EvidenceUnavailable(f"Browser test job has no step metadata: {name}")
        checked_out = [
            step for step in steps
            if isinstance(step, dict)
            and isinstance(step.get("name"), str)
            and step["name"].startswith(TESTED_SHA_STEP)
        ]
        if len(checked_out) != 1 or checked_out[0].get("status") != "completed" or checked_out[0].get("conclusion") != "success":
            raise EvidenceUnavailable(f"Checked-out source verification did not succeed: {name}")
        tested_sha = checked_out[0]["name"][len(TESTED_SHA_STEP):]
        if not SHA_RE.fullmatch(tested_sha):
            raise EvidenceUnavailable(f"Checked-out source SHA is invalid: {name}")
        tested_shas.add(tested_sha)
    if len(tested_shas) != 1:
        raise EvidenceUnavailable("Browser test jobs did not test one common source commit")


def validate_reuse_evidence(
    production_commit: dict[str, Any],
    production_sha: str,
    changed_paths: list[str],
    pr: dict[str, Any],
    run: dict[str, Any],
    tested_commit: dict[str, Any],
    jobs: list[dict[str, Any]],
    workflow_id: int,
    repo: str,
    now: datetime,
) -> str:
    production_tree, parents = commit_parts(production_commit)
    if len(parents) != 2:
        raise EvidenceUnavailable("Push is not a two-parent merge commit")
    if requires_full_suite(changed_paths):
        raise EvidenceUnavailable("CI or browser-test infrastructure changed; run the full suite")
    if production_commit.get("sha") != production_sha:
        raise EvidenceUnavailable("Production commit response does not match the push SHA")
    pr_number = verify_pr(pr, repo, production_sha, parents)
    source_branch = pr.get("head", {}).get("ref")
    if not isinstance(source_branch, str) or not source_branch:
        raise EvidenceUnavailable("Matching PR has no source branch")
    verify_run_metadata(run, workflow_id, repo, pr_number, parents[1], source_branch, now)
    tested_sha = tested_sha_from_jobs(jobs)
    verify_browser_jobs(jobs)
    if tested_commit.get("sha") != tested_sha:
        raise EvidenceUnavailable("Tested commit response does not match the checked-out SHA")
    tested_tree, tested_parents = commit_parts(tested_commit)
    if production_tree != tested_tree:
        raise EvidenceUnavailable("PR-tested and production trees differ")
    if parents != tested_parents:
        raise EvidenceUnavailable("PR-tested and production ordered parents differ")
    return f"verified PR #{pr_number}, workflow run {run.get('id')}, tested merge {tested_sha}"


def choose_pr_run(runs: list[dict[str, Any]], workflow_id: int, repo: str, pr_number: int, source_sha: str, branch: str) -> dict[str, Any]:
    candidates = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        path = run.get("path")
        workflow_path = path.split("@", 1)[0] if isinstance(path, str) else ""
        pull_requests = run.get("pull_requests")
        matching_prs = [
            item for item in pull_requests if isinstance(item, dict) and item.get("number") == pr_number
        ] if isinstance(pull_requests, list) else []
        if (
            run.get("workflow_id") == workflow_id
            and workflow_path == WORKFLOW_PATH
            and run.get("event") == "pull_request"
            and run.get("head_sha") == source_sha
            and run.get("head_branch") == branch
            and isinstance(run.get("head_repository"), dict)
            and run["head_repository"].get("full_name") == repo
            and isinstance(run.get("repository"), dict)
            and run["repository"].get("full_name") == repo
            and isinstance(pull_requests, list)
            and (not pull_requests or len(matching_prs) == 1)
        ):
            candidates.append(run)
    if not candidates:
        raise EvidenceUnavailable("No PR workflow run matches the exact source and workflow")
    candidates.sort(key=lambda run: (parse_time(run.get("updated_at")), int(run.get("id", 0))))
    return candidates[-1]


def inspect_reuse(api: GitHubApi, repo: str, sha: str, ref: str) -> tuple[bool, str]:
    try:
        if ref != f"refs/heads/{BRANCH}":
            raise EvidenceUnavailable("Not a trusted production-branch push")
        branch_ref = api.object(f"repos/{repo}/git/ref/heads/{BRANCH}")
        if branch_ref.get("object", {}).get("sha") != sha:
            raise EvidenceUnavailable("The trusted branch has moved since this run started")

        workflow = api.object(f"repos/{repo}/actions/workflows/webapp.yml")
        workflow_id = workflow.get("id")
        if (
            not isinstance(workflow_id, int)
            or workflow.get("path") != WORKFLOW_PATH
            or workflow.get("state") != "active"
        ):
            raise EvidenceUnavailable("The active webapp workflow identity is not verifiable")

        production_commit = api.object(f"repos/{repo}/git/commits/{sha}")
        _, parents = commit_parts(production_commit)
        if len(parents) != 2:
            raise EvidenceUnavailable("Push is not a two-parent merge commit")

        comparison = api.object(f"repos/{repo}/compare/{parents[0]}...{sha}")
        files = comparison.get("files")
        ahead_by = comparison.get("ahead_by")
        if (
            comparison.get("status") != "ahead"
            or not isinstance(ahead_by, int)
            or ahead_by < 1
            or not isinstance(files, list)
            or len(files) >= MAX_COMPARE_FILES
            or any(not isinstance(file, dict) or not isinstance(file.get("filename"), str) for file in files)
        ):
            raise EvidenceUnavailable("Merge comparison is incomplete or ambiguous")
        changed_paths = []
        for file in files:
            changed_paths.append(file["filename"])
            previous_filename = file.get("previous_filename")
            if previous_filename is not None:
                if not isinstance(previous_filename, str):
                    raise EvidenceUnavailable("Merge comparison has an invalid previous filename")
                changed_paths.append(previous_filename)
        if requires_full_suite(changed_paths):
            raise EvidenceUnavailable("CI or browser-test infrastructure changed; run the full suite")

        associated = api.pages(f"repos/{repo}/commits/{parents[1]}/pulls", {"per_page": "100"})
        matching = []
        for pr in associated:
            if not isinstance(pr, dict):
                continue
            base, head = pr.get("base"), pr.get("head")
            if (
                isinstance(base, dict)
                and isinstance(head, dict)
                and base.get("ref") == BRANCH
                and base.get("sha") == parents[0]
                and head.get("sha") == parents[1]
                and isinstance(base.get("repo"), dict)
                and base["repo"].get("full_name") == repo
                and isinstance(head.get("repo"), dict)
                and head["repo"].get("full_name") == repo
                and pr.get("merge_commit_sha") == sha
                and pr.get("merged_at")
            ):
                matching.append(pr)
        if len(matching) != 1:
            raise EvidenceUnavailable("Matching merged PR is missing or ambiguous")
        pr = matching[0]
        pr_number = verify_pr(pr, repo, sha, parents)
        source_branch = pr["head"]["ref"]
        if not isinstance(source_branch, str) or not source_branch:
            raise EvidenceUnavailable("Matching PR has no source branch")

        workflow_runs = api.object(
            f"repos/{repo}/actions/workflows/{workflow_id}/runs",
            {
                "event": "pull_request",
                "branch": source_branch,
                "head_sha": parents[1],
                "per_page": "100",
            },
        )
        runs = workflow_runs.get("workflow_runs")
        total_count = workflow_runs.get("total_count")
        if (
            not isinstance(runs, list)
            or not isinstance(total_count, int)
            or total_count != len(runs)
            or total_count > 100
        ):
            raise EvidenceUnavailable("PR workflow run search is incomplete or ambiguous")
        run = choose_pr_run(runs, workflow_id, repo, pr_number, parents[1], source_branch)
        now = datetime.now(timezone.utc)
        jobs_response = api.endpoint_pages(
            f"repos/{repo}/actions/runs/{run['id']}/jobs",
            {"filter": "latest", "per_page": "100"},
        )
        jobs = jobs_response["jobs"]
        if len(jobs) > 1000:
            raise EvidenceUnavailable("PR workflow job list is unexpectedly large")
        tested_sha = tested_sha_from_jobs(jobs)
        tested_commit = api.object(f"repos/{repo}/git/commits/{tested_sha}")
        detail = validate_reuse_evidence(
            production_commit,
            sha,
            changed_paths,
            pr,
            run,
            tested_commit,
            jobs,
            workflow_id,
            repo,
            now,
        )
        return True, detail
    except (EvidenceUnavailable, AttributeError, KeyError, TypeError, ValueError, IndexError) as exc:
        return False, str(exc)


def tested_sha_from_jobs(jobs: list[dict[str, Any]]) -> str:
    expected = (*SHARD_NAMES,)
    found: set[str] = set()
    for job in jobs:
        if not isinstance(job, dict) or job.get("name") not in expected:
            continue
        steps = job.get("steps")
        if not isinstance(steps, list):
            continue
        for step in steps:
            if (
                isinstance(step, dict)
                and isinstance(step.get("name"), str)
                and step["name"].startswith(TESTED_SHA_STEP)
            ):
                found.add(step["name"][len(TESTED_SHA_STEP):])
    if len(found) != 1:
        raise EvidenceUnavailable("Could not independently identify one tested merge SHA")
    tested_sha = found.pop()
    if not SHA_RE.fullmatch(tested_sha):
        raise EvidenceUnavailable("Tested merge SHA is invalid")
    return tested_sha


def job_map(jobs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        name = job.get("name")
        if isinstance(name, str):
            result.setdefault(name, []).append(job)
    return result


def job_result(by_name: dict[str, list[dict[str, Any]]], name: str) -> str:
    matches = by_name.get(name, [])
    if len(matches) != 1:
        raise EvidenceUnavailable(f"Source workflow has missing or ambiguous job: {name}")
    return matches[0].get("conclusion", "")


def matrix_shard_results(
    by_name: dict[str, list[dict[str, Any]]],
    shard_names: tuple[str, ...],
    placeholder_name: str,
) -> list[str]:
    placeholder_matches = by_name.get(placeholder_name, [])
    expanded_matches = [job for name in shard_names for job in by_name.get(name, [])]
    if placeholder_matches:
        if len(placeholder_matches) != 1 or expanded_matches:
            raise EvidenceUnavailable(
                f"Source workflow has missing or ambiguous matrix job: {placeholder_name}"
            )
        job = placeholder_matches[0]
        if job.get("status") != "completed" or job.get("conclusion") != "skipped":
            raise EvidenceUnavailable(
                f"Collapsed matrix job did not confirm skipped tests: {placeholder_name}"
            )
        return ["skipped"] * len(shard_names)
    results = []
    for name in shard_names:
        matches = by_name.get(name, [])
        if len(matches) != 1:
            raise EvidenceUnavailable(f"Source workflow has missing or ambiguous job: {name}")
        job = matches[0]
        if job.get("status") != "completed":
            raise EvidenceUnavailable(f"Source matrix job did not complete: {name}")
        results.append(job.get("conclusion", ""))
    return results


def has_successful_deployment(
    api: GitHubApi,
    repo: str,
    source_sha: str,
    current_run_id: str | None = None,
) -> bool:
    if not SHA_RE.fullmatch(source_sha):
        raise EvidenceUnavailable("Source commit SHA is invalid for duplicate-deployment detection")
    workflow = api.object(f"repos/{repo}/actions/workflows/deploy-verified.yml")
    workflow_id = workflow.get("id")
    if (
        workflow.get("path") != DEPLOY_WORKFLOW_PATH
        or workflow.get("state") != "active"
        or not isinstance(workflow_id, int)
    ):
        raise EvidenceUnavailable("Could not verify the active deployment workflow identity")

    runs = api.workflow_runs(
        f"repos/{repo}/actions/workflows/{workflow_id}/runs",
        {"event": "workflow_run", "per_page": "100"},
    )
    expected_title_prefix = f"{DEPLOYMENT_TITLE_PREFIX}{source_sha} source-run-"
    legacy_title = f"CINEVIA verified deployment {source_sha}"
    for run in runs:
        if (
            run.get("event") != "workflow_run"
            or run.get("conclusion") != "success"
            or str(run.get("id", "")) == current_run_id
        ):
            continue
        title = run.get("display_title")
        if title != legacy_title and not (
            isinstance(title, str) and title.startswith(expected_title_prefix)
        ):
            continue
        run_path = run.get("path")
        if (
            run.get("workflow_id") != workflow_id
            or not isinstance(run_path, str)
            or run_path.split("@", 1)[0] != DEPLOY_WORKFLOW_PATH
            or run.get("status") != "completed"
            or not isinstance(run.get("id"), int)
            or run["id"] < 1
        ):
            raise EvidenceUnavailable("Matching deployment run has invalid workflow metadata")
        jobs = api.endpoint_pages(
            f"repos/{repo}/actions/runs/{run.get('id')}/jobs",
            {"filter": "latest", "per_page": "100"},
        )["jobs"]
        matching_jobs = [job for job in jobs if job.get("name") == DEPLOY_JOB_NAME]
        if len(matching_jobs) != 1:
            raise EvidenceUnavailable("Matching deployment run has missing or ambiguous deploy job")
        job = matching_jobs[0]
        if job.get("status") == "completed" and job.get("conclusion") == "success":
            return True
    return False


def verify_source_run(
    api: GitHubApi,
    repo: str,
    sha: str,
    ref: str,
    run_id: str,
    expected_event: str | None = None,
) -> tuple[str, str]:
    if ref != f"refs/heads/{BRANCH}":
        raise EvidenceUnavailable("Deploy verification is not running on the trusted branch")
    if not run_id.isdecimal():
        raise EvidenceUnavailable("Source workflow run ID is invalid")
    branch_ref = api.object(f"repos/{repo}/git/ref/heads/{BRANCH}")
    if branch_ref.get("object", {}).get("sha") != sha:
        raise EvidenceUnavailable("Trusted branch tip no longer matches this verification")
    workflow = api.object(f"repos/{repo}/actions/workflows/webapp.yml")
    workflow_id = workflow.get("id")
    if (
        workflow.get("path") != WORKFLOW_PATH
        or workflow.get("state") != "active"
        or not isinstance(workflow_id, int)
    ):
        raise EvidenceUnavailable("Could not verify the active webapp workflow identity")
    run = api.object(f"repos/{repo}/actions/runs/{run_id}")
    event = run.get("event")
    if (
        run.get("workflow_id") != workflow_id
        or event not in ("push", "workflow_dispatch")
        or (expected_event is not None and event != expected_event)
        or run.get("head_sha") != sha
        or run.get("head_branch") != BRANCH
        or not isinstance(run.get("head_repository"), dict)
        or run["head_repository"].get("full_name") != repo
        or not isinstance(run.get("repository"), dict)
        or run["repository"].get("full_name") != repo
        or run.get("status") != "completed"
        or run.get("conclusion") != "success"
    ):
        raise EvidenceUnavailable("Source run is not a successful trusted-branch webapp run")
    updated_at = parse_time(run.get("updated_at"))
    now = datetime.now(timezone.utc)
    if updated_at > now + timedelta(minutes=5) or now - updated_at > MAX_AGE:
        raise EvidenceUnavailable("Source browser-test evidence is older than 24 hours")

    jobs_response = api.endpoint_pages(
        f"repos/{repo}/actions/runs/{run_id}/jobs",
        {"filter": "latest", "per_page": "100"},
    )
    jobs = jobs_response["jobs"]
    by_name = job_map(jobs)
    required_jobs = ("Build", "Credentialed web and TV builds")
    for name in required_jobs:
        if job_result(by_name, name) != "success":
            raise EvidenceUnavailable(f"Required source job did not succeed: {name}")
    reuse_result = job_result(by_name, REUSE_JOB_NAME)
    if event == "push" and reuse_result != "success":
        raise EvidenceUnavailable(f"Required source job did not succeed: {REUSE_JOB_NAME}")
    if event == "workflow_dispatch":
        if reuse_result != "skipped":
            raise EvidenceUnavailable("Manual recovery run unexpectedly attempted browser reuse")
        if job_result(by_name, "Deploy to Cloudflare Pages") != "skipped":
            raise EvidenceUnavailable("Manual full-test recovery run must not deploy")

    browser_results = {
        name: job_result(by_name, name)
        for name in (*AGGREGATE_NAMES, "End to end (webkit-iphone)")
    }
    for name in AGGREGATE_NAMES:
        if browser_results[name] != "success":
            raise EvidenceUnavailable(f"Required aggregate job did not succeed: {name}")
    shard_results = [
        result
        for shard_names, placeholder_name in MATRIX_SHARD_GROUPS
        for result in matrix_shard_results(by_name, shard_names, placeholder_name)
    ]
    shard_results.append(browser_results["End to end (webkit-iphone)"])
    if all(result == "success" for result in shard_results):
        verify_browser_jobs(jobs)
        if tested_sha_from_jobs(jobs) != sha:
            raise EvidenceUnavailable("Full browser suite did not test the trusted push SHA")
        return "full", f"source run {run_id} passed every browser job"
    if event == "push" and all(result == "skipped" for result in shard_results):
        reusable, reason = inspect_reuse(api, repo, sha, ref)
        if not reusable:
            raise EvidenceUnavailable(f"Source run skipped browser tests without valid reuse evidence: {reason}")
        return "reuse", f"source run {run_id} independently revalidated: {reason}"
    raise EvidenceUnavailable("Source run has a mixed or incomplete browser-test path")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-run", help="independently verify this trusted-branch workflow run")
    parser.add_argument("--check-prior-deployment", action="store_true")
    parser.add_argument("--source-sha", help="source commit SHA from a workflow_run event")
    parser.add_argument("--source-ref", help="source branch ref from a workflow_run event")
    parser.add_argument("--current-run-id", help="current deployment workflow run ID")
    parser.add_argument("--expected-event", choices=("push", "workflow_dispatch"))
    parser.add_argument("--mode-only", action="store_true", help="print only the verified full/reuse mode")
    parser.add_argument("--github-output", help="write the decision to a GitHub Actions output file")
    args = parser.parse_args()
    try:
        repo, sha, ref = repository_context()
        api = GitHubApi()
        if args.check_prior_deployment:
            duplicate = has_successful_deployment(
                api, repo, args.source_sha or sha, args.current_run_id
            )
            print("true" if duplicate else "false")
            return 0
        if args.verify_run:
            mode, detail = verify_source_run(
                api,
                repo,
                args.source_sha or sha,
                args.source_ref or ref,
                args.verify_run,
                args.expected_event,
            )
        else:
            reusable, detail = inspect_reuse(api, repo, sha, ref)
            mode = "reuse" if reusable else "full"
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as output:
                output.write(f"mode={mode}\n")
        if args.mode_only:
            print(mode)
        else:
            print(f"::notice::{mode}: {detail}")
            print(mode)
        return 0
    except EvidenceUnavailable as exc:
        if args.verify_run or args.check_prior_deployment:
            print(f"::error::Cannot verify source test path: {exc}", file=sys.stderr)
            return 1
        if args.github_output:
            with open(args.github_output, "a", encoding="utf-8") as output:
                output.write("mode=full\n")
        if args.mode_only:
            print("full")
        else:
            print(f"::notice::full: {exc}")
            print("full")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
