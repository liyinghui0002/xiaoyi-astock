#!/usr/bin/env python3
"""Quarantine only explicitly proven-superseded Git branches.

The original branch ref is copied to archive/quarantine/<unique-name> and only
then removed. The archive ref is permanently deleted after 50 unused days.
This tool never discovers deletion candidates automatically: the manifest is
an explicit, evidence-backed allowlist.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

RETENTION_DAYS = 50
MANIFEST = Path("docs/branch-quarantine-manifest.json")


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(timezone.utc)


def iso_time(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def archive_ref_for(entry: dict) -> str:
    branch = str(entry["branch"]).lower().replace("/", "-")
    slug = re.sub(r"[^a-z0-9-]+", "-", branch).strip("-")
    return f"archive/quarantine/pr-{entry['source_pr']}-{slug}-{entry['expected_sha'][:8]}"


class GitHubAPI:
    def __init__(self, repository: str, token: str, api_url: str | None = None):
        self.repository = repository
        self.token = token
        self.api_url = (api_url or "https://api.github.com").rstrip("/")

    def request(self, method: str, path: str, payload: dict | None = None, allow_404: bool = False):
        url = f"{self.api_url}/repos/{self.repository}/{path.lstrip('/')}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else None
        except HTTPError as exc:
            if allow_404 and exc.code == 404:
                return None
            raise RuntimeError(f"GitHub API {method} {path} failed with HTTP {exc.code}") from exc

    def list_pages(self, path: str) -> list[dict]:
        result: list[dict] = []
        for page in range(1, 21):
            suffix = "&" if "?" in path else "?"
            items = self.request("GET", f"{path}{suffix}per_page=100&page={page}") or []
            if not items:
                break
            result.extend(items)
            if len(items) < 100:
                break
        return result

    def main_sha(self) -> str:
        return self.request("GET", "commits/main")["sha"]

    def compare(self, base: str, head: str) -> dict:
        return self.request("GET", f"compare/{base}...{head}")

    def get_pr(self, number: int) -> dict:
        return self.request("GET", f"pulls/{number}")

    def list_open_prs(self) -> list[dict]:
        return self.list_pages("pulls?state=open")

    def get_branch(self, branch: str) -> dict | None:
        return self.request("GET", f"branches/{quote(branch, safe='/')}", allow_404=True)

    def get_ref(self, ref: str) -> dict | None:
        return self.request("GET", f"git/ref/heads/{quote(ref, safe='/')}", allow_404=True)

    def create_ref(self, ref: str, sha: str) -> None:
        self.request("POST", "git/refs", {"ref": f"refs/heads/{ref}", "sha": sha})

    def delete_ref(self, ref: str) -> None:
        self.request("DELETE", f"git/refs/heads/{quote(ref, safe='/')}")

    def list_runs(self, branch: str) -> list[dict]:
        query = urlencode({"branch": branch, "per_page": 100})
        data = self.request("GET", f"actions/runs?{query}") or {}
        return data.get("workflow_runs", [])


def ref_sha(ref_payload: dict | None) -> str | None:
    return ((ref_payload or {}).get("object") or {}).get("sha")


def referenced_by_open_pr(branch: str, prs: list[dict]) -> bool:
    for pr in prs:
        head = (pr.get("head") or {}).get("ref")
        base = (pr.get("base") or {}).get("ref")
        if branch == head or branch == base:
            return True
    return False


def proof_is_complete(entry: dict) -> bool:
    proof = entry.get("proof") or {}
    return bool(
        proof.get("fully_superseded") is True
        and proof.get("unique_content_migrated") is True
        and proof.get("dependencies_checked") is True
        and proof.get("evidence")
        and entry.get("expected_sha")
        and entry.get("reviewed_main_sha")
        and entry.get("source_pr")
    )


def append_event(entry: dict, status: str, detail: str, at: datetime) -> None:
    events = entry.setdefault("events", [])
    if events and events[-1].get("status") == status and events[-1].get("detail") == detail:
        return
    events.append({"at": iso_time(at), "status": status, "detail": detail})
    entry["events"] = events[-30:]
    entry["last_checked_at"] = iso_time(at)
    entry["last_detail"] = detail


def process_entry(entry: dict, api, now: datetime, allow_mutations: bool = True) -> str:
    status = entry.get("status")
    branch = entry["branch"]
    expected = entry["expected_sha"]
    archive_ref = entry.get("archive_ref") or archive_ref_for(entry)

    if branch == "main" or branch.startswith("archive/quarantine/"):
        entry["status"] = "hold_review"
        append_event(entry, "hold_review", "Protected governance namespace cannot be a source quarantine candidate.", now)
        return "hold_review"

    if status == "eligible":
        if not proof_is_complete(entry):
            entry["status"] = "hold_review"
            append_event(entry, "hold_review", "Supersession proof is incomplete.", now)
            return "hold_review"

        current_main = api.main_sha()
        ancestry = api.compare(entry["reviewed_main_sha"], current_main)
        if ancestry.get("behind_by") != 0:
            append_event(entry, "eligible", "Reviewed main SHA is not an ancestor of current main; re-review required.", now)
            return "waiting_for_mainline"

        pr = api.get_pr(int(entry["source_pr"]))
        if pr.get("state") != "closed":
            append_event(entry, "eligible", "Source PR is not closed.", now)
            return "waiting_for_pr_close"
        pr_head = pr.get("head") or {}
        if pr_head.get("ref") != branch or pr_head.get("sha") != expected:
            entry["status"] = "hold_review"
            append_event(entry, "hold_review", "Source PR head ref/SHA no longer matches the reviewed branch.", now)
            return "hold_review"

        open_prs = api.list_open_prs()
        if referenced_by_open_pr(branch, open_prs) or referenced_by_open_pr(archive_ref, open_prs):
            append_event(entry, "eligible", "An open PR still uses the source or quarantine ref as head or base.", now)
            return "waiting_for_dependency"

        branch_data = api.get_branch(branch)
        archive_data = api.get_ref(archive_ref)
        if branch_data is None and archive_data is None:
            entry["status"] = "archive_missing_hold"
            append_event(entry, "archive_missing_hold", "Both source branch and quarantine ref are absent; manual review required.", now)
            return "archive_missing_hold"
        if branch_data is not None:
            if branch_data.get("protected"):
                append_event(entry, "eligible", "Branch is protected; no mutation performed.", now)
                return "protected"
            live_sha = ((branch_data.get("commit") or {}).get("sha"))
            if live_sha != expected:
                entry["status"] = "hold_review"
                append_event(entry, "hold_review", "Live branch SHA differs from reviewed expected SHA.", now)
                return "hold_review"

        if archive_data is None:
            if not allow_mutations:
                append_event(entry, "eligible", "Read-only audit: quarantine archive would be created; no refs changed.", now)
                return "would_create_archive"
            api.create_ref(archive_ref, expected)
            archive_data = api.get_ref(archive_ref)
        if ref_sha(archive_data) != expected:
            entry["status"] = "hold_review"
            append_event(entry, "hold_review", "Quarantine ref could not be verified at the exact reviewed SHA.", now)
            return "hold_review"

        latest_open_prs = api.list_open_prs()
        if referenced_by_open_pr(branch, latest_open_prs) or referenced_by_open_pr(archive_ref, latest_open_prs):
            append_event(entry, "eligible", "A new open PR dependency appeared during quarantine.", now)
            return "waiting_for_dependency"
        latest_branch = api.get_branch(branch)
        if latest_branch is not None:
            if latest_branch.get("protected") or ((latest_branch.get("commit") or {}).get("sha") != expected):
                entry["status"] = "hold_review"
                append_event(entry, "hold_review", "Branch changed or became protected during quarantine.", now)
                return "hold_review"
            if not allow_mutations:
                append_event(entry, "eligible", "Read-only audit: source ref removal would require explicit confirmation.", now)
                return "would_remove_source_ref"
            api.delete_ref(branch)
            if api.get_branch(branch) is not None:
                append_event(entry, "eligible", "Original branch deletion was not confirmed; archive retained.", now)
                return "delete_not_confirmed"

        if not allow_mutations:
            append_event(entry, "eligible", "Read-only audit: archive verified; quarantine transition awaits explicit confirmation.", now)
            return "ready_for_confirmed_quarantine"
        entry["archive_ref"] = archive_ref
        entry["archived_sha"] = expected
        entry["quarantined_at"] = iso_time(now)
        entry["last_used_at"] = None
        entry["status"] = "quarantined"
        append_event(entry, "quarantined", "Exact SHA archived and original branch ref removed; 50-day retention starts now.", now)
        return "quarantined"

    if status == "quarantined":
        quarantined_at = parse_time(entry.get("quarantined_at"))
        if quarantined_at is None:
            entry["status"] = "hold_review"
            append_event(entry, "hold_review", "Missing quarantine timestamp; cannot calculate retention.", now)
            return "hold_review"
        archive_data = api.get_ref(archive_ref)
        if archive_data is None:
            entry["status"] = "archive_missing_hold"
            append_event(entry, "archive_missing_hold", "Quarantine ref is missing; deletion is not inferred.", now)
            return "archive_missing_hold"
        if ref_sha(archive_data) != entry.get("archived_sha", expected):
            entry["status"] = "hold_used"
            entry["last_used_at"] = iso_time(now)
            append_event(entry, "hold_used", "Quarantine ref SHA changed after quarantine; preserved for manual review.", now)
            return "hold_used"
        if api.get_branch(branch) is not None:
            entry["status"] = "hold_used"
            entry["last_used_at"] = iso_time(now)
            append_event(entry, "hold_used", "Original branch was recreated after quarantine; preserved for manual review.", now)
            return "hold_used"

        open_prs = api.list_open_prs()
        if referenced_by_open_pr(branch, open_prs) or referenced_by_open_pr(archive_ref, open_prs):
            entry["status"] = "hold_used"
            entry["last_used_at"] = iso_time(now)
            append_event(entry, "hold_used", "An open PR references the quarantined branch; preserved for manual review.", now)
            return "hold_used"

        cutoff = max(quarantined_at, parse_time(entry.get("last_used_at")) or quarantined_at)
        newer_runs = [
            run for ref_name in (branch, archive_ref)
            for run in api.list_runs(ref_name)
            if (parse_time(run.get("created_at")) or cutoff) > cutoff
        ]
        if newer_runs:
            dates = [parse_time(run["created_at"]) for run in newer_runs if run.get("created_at")]
            newest = max(dates) if dates else now
            entry["status"] = "hold_used"
            entry["last_used_at"] = iso_time(newest)
            append_event(entry, "hold_used", "A workflow ran on the quarantined ref after quarantine; preserved for manual review.", now)
            return "hold_used"

        if now < cutoff + timedelta(days=RETENTION_DAYS):
            append_event(entry, "quarantined", "No use detected; 50-day retention period has not elapsed.", now)
            return "retained"

        final_open_prs = api.list_open_prs()
        if api.get_branch(branch) is not None or referenced_by_open_pr(branch, final_open_prs) or referenced_by_open_pr(archive_ref, final_open_prs):
            entry["status"] = "hold_used"
            entry["last_used_at"] = iso_time(now)
            append_event(entry, "hold_used", "A source ref or PR dependency reappeared at final check.", now)
            return "hold_used"
        final_archive = api.get_ref(archive_ref)
        if ref_sha(final_archive) != entry.get("archived_sha", expected):
            entry["status"] = "hold_used"
            entry["last_used_at"] = iso_time(now)
            append_event(entry, "hold_used", "Quarantine SHA changed at final check; preserved.", now)
            return "hold_used"
        if not allow_mutations:
            append_event(entry, "quarantined", "Read-only audit: retention elapsed; archive deletion awaits explicit confirmation.", now)
            return "retention_elapsed_pending_confirmation"
        api.delete_ref(archive_ref)
        if api.get_ref(archive_ref) is not None:
            append_event(entry, "quarantined", "Permanent ref deletion was not confirmed.", now)
            return "delete_not_confirmed"
        entry["status"] = "deleted"
        entry["permanently_deleted_at"] = iso_time(now)
        append_event(entry, "deleted", "Quarantine ref permanently deleted after 50 days with no detected use.", now)
        return "deleted"

    return status or "unknown"


def run_manifest(manifest: dict, api, now: datetime, allow_mutations: bool = True) -> list[dict]:
    summary = []
    for entry in manifest.get("entries", []):
        try:
            result = process_entry(entry, api, now, allow_mutations=allow_mutations)
        except Exception as exc:
            result = "error"
            entry["last_error"] = f"{type(exc).__name__}: {exc}"
            append_event(entry, "error", entry["last_error"], now)
        summary.append({"branch": entry.get("branch"), "result": result, "status": entry.get("status")})
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--audit", action="store_true", help="Read-only audit of the explicit allowlist.")
    parser.add_argument("--apply", action="store_true", help="Apply allowlisted quarantine/deletion operations.")
    parser.add_argument("--confirm-ref-deletions", action="store_true", help="Explicitly confirm source/archive Git ref deletion.")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not args.apply and not args.audit:
        print(json.dumps({"mode": "dry_run", "entries": len(manifest.get("entries", []))}, ensure_ascii=False))
        return 0
    if args.apply and not args.confirm_ref_deletions:
        print("--apply requires --confirm-ref-deletions.", file=sys.stderr)
        return 2
    repository = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    if not repository or not token:
        print("GITHUB_REPOSITORY/GITHUB_TOKEN is required for --apply.", file=sys.stderr)
        return 2
    api = GitHubAPI(repository, token, os.environ.get("GITHUB_API_URL"))
    summary = run_manifest(manifest, api, datetime.now(timezone.utc), allow_mutations=args.apply)
    if args.apply:
        args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write("## Branch quarantine retention\n\n")
            for item in summary:
                handle.write(f"- {item['branch']}: **{item['result']}** (status {item['status']})\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
