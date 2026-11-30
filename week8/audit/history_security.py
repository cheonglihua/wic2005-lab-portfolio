#!/usr/bin/env python3
"""Read-only Git/history and recognizable-secret audit; never prints secret values.

Uses only Python's standard library and Git. It scans unique blobs from the
entire local object database, including reflog-only and dangling history,
raw commit headers/messages, and current tracked/nonignored working files.
Pattern scanning cannot establish the absence of arbitrary unknown credentials.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def git(*args, binary=False):
    data = subprocess.check_output(["git", *args], cwd=ROOT)
    return data if binary else data.decode("utf-8", errors="replace")


def main():
    head = git("rev-parse", "HEAD").strip()
    # Derive the privacy target locally without committing a full student ID.
    owner_match = re.match(r"(\d{8})(?:_|-)", ROOT.name)
    owner_id = owner_match.group(1) if owner_match else None
    ref_rows = [line.split() for line in git("for-each-ref", "--format=%(refname) %(objectname)").splitlines()]
    # --all also includes private refs/agents and refs/codex checkpoints. Those
    # must never be conflated with the repository's published branch history.
    branch_tag_refs = [(name, oid) for name, oid in ref_rows
                       if name.startswith(("refs/heads/", "refs/remotes/origin/", "refs/tags/"))]
    branch_tag_oids = sorted({oid for _, oid in branch_tag_refs})
    branch_tag_objects = {line.split()[0] for line in git("rev-list", "--objects", *branch_tag_oids).splitlines()}
    ref_reachable_objects = {line.split()[0] for line in git("rev-list", "--objects", "--all").splitlines()}
    objects = [line.split() for line in git("cat-file", "--batch-all-objects",
               "--batch-check=%(objectname) %(objecttype) %(objectsize)").splitlines()]
    commits = [oid for oid, kind, _ in objects if kind == "commit"]
    commit_rows = [(oid, int(size)) for oid, kind, size in objects if kind == "commit"]
    blob_rows = [(oid, int(size)) for oid, kind, size in objects if kind == "blob"]
    blob_paths = defaultdict(set)
    historical_paths = set()
    for commit in commits:
        for entry in git("ls-tree", "-rz", "--full-tree", commit, binary=True).split(b"\0"):
            if not entry:
                continue
            metadata, path = entry.split(b"\t", 1)
            _, kind, oid = metadata.decode().split()
            path = path.decode("utf-8", errors="replace")
            historical_paths.add(path)
            if kind == "blob":
                blob_paths[oid].add(path)
    # A newly staged blob may have no commit tree yet. Preserve its path so
    # narrowly scoped test-fixture classification works before committing.
    for entry in git("ls-files", "--stage", "-z", binary=True).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            _, oid, _ = metadata.decode().split()
            blob_paths[oid].add(path.decode("utf-8", errors="replace"))

    batch = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT,
                           input=("\n".join(oid for oid, _ in blob_rows) + "\n").encode(),
                           stdout=subprocess.PIPE, check=True).stdout
    patterns = {
        "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"),
        "github_token": re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"),
        "openai_token": re.compile(r"sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}"),
        "aws_access_key": re.compile(r"(?:AKIA|ASIA)[A-Z0-9]{16}"),
        "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}"),
        "jwt_token": re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
        "literal_bearer": re.compile(r"Bearer\s+[A-Za-z0-9_.-]{24,}"),
        "credential_in_url": re.compile(r"https?://[^\s/:@]+:[^\s/@]+@"),
    }
    assignment = re.compile(r"(?i)\b(?:password|passwd|api[_-]?key|api[_-]?token|token|secret|LAB_PASSWORD|AWS_SECRET_ACCESS_KEY)\b\s*[:=]\s*(['\"])([^'\"\n]+)\1")
    synthetic_literals = {
        "week8/audit/verify_api_compat.py": {"controlled-expired-token": "controlled_401_test_fixture"},
        "week8/audit/independent_schema.py": {"unused-demo": "invalid_gate_sentinel_credentials"},
    }
    def scan_text(text, paths, location):
        found, public_demo, full_id, synthetic = [], [], [], []
        for number, line in enumerate(text.splitlines(), 1):
            at = {**location, "paths": paths, "line": number}
            for category, pattern in patterns.items():
                if pattern.search(line):
                    found.append({"category": category, **at})
            for match in assignment.finditer(line):
                value = match.group(2)
                if value in ("netops-pass", "viewer-pass"):
                    continue
                # Classification requires an exact known path/value pair from
                # a controlled local test. The same value elsewhere is flagged.
                synthetic_category = (synthetic_literals.get(paths[0], {}).get(value)
                                      if len(paths) == 1 else None)
                if synthetic_category:
                    synthetic.append({"category": synthetic_category, **at})
                    continue
                # Code references and explicit placeholders are not literal credentials.
                if any(marker in value for marker in ("...", "{", "$", "YOUR_", "example", "getenv")):
                    continue
                found.append({"category": "literal_credential_review", **at})
            if re.search(r"\b(?:netops-pass|viewer-pass)\b", line):
                public_demo.append(at)
            if owner_id and owner_id in line:
                full_id.append({"category": "historical_full_student_id", **at})
        return found, public_demo, full_id, synthetic

    # Confirm fixture classification does not suppress the same literal in an
    # unrelated file. These are synthetic strings, never live credentials.
    sample = " ".join(("token", "=", repr("controlled-expired-token")))
    known = scan_text(sample, ["week8/audit/verify_api_compat.py"], {"source": "self-check"})
    elsewhere = scan_text(sample, ["unrelated.py"], {"source": "self-check"})
    assert not known[0] and len(known[3]) == 1
    assert len(elsewhere[0]) == 1 and not elsewhere[3]

    findings, demo, privacy, synthetic = [], [], [], []
    binary_blobs = 0
    position = 0
    for oid, size in blob_rows:
        newline = batch.index(b"\n", position)
        header = batch[position:newline].decode().split()
        assert header[0] == oid and header[1] == "blob" and int(header[2]) == size
        content = batch[newline + 1:newline + 1 + size]
        position = newline + size + 2
        if b"\0" in content:
            binary_blobs += 1
        text = content.decode("utf-8", errors="replace")
        paths = sorted(blob_paths.get(oid, {"<unreferenced-blob>"}))
        groups = scan_text(text, paths, {"blob": oid})
        for destination, rows in zip((findings, demo, privacy, synthetic), groups):
            destination.extend(rows)

    # Commit headers/messages are separate Git objects, not file blobs. Scan
    # every local commit, including private checkpoints and dangling history.
    commit_batch = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT,
                                  input=("\n".join(commits) + "\n").encode(),
                                  stdout=subprocess.PIPE, check=True).stdout
    commit_findings, commit_demo, commit_privacy, commit_synthetic = [], [], [], []
    position = 0
    for oid, size in commit_rows:
        newline = commit_batch.index(b"\n", position)
        header = commit_batch[position:newline].decode().split()
        assert header[0] == oid and header[1] == "commit" and int(header[2]) == size
        content = commit_batch[newline + 1:newline + 1 + size]
        position = newline + size + 2
        groups = scan_text(content.decode("utf-8", errors="replace"), ["<commit-metadata>"],
                           {"commit": oid, "source": "commit-metadata"})
        for destination, rows in zip((commit_findings, commit_demo, commit_privacy, commit_synthetic), groups):
            destination.extend(rows)

    current = set(git("ls-files", "-z").split("\0")) - {""}
    untracked = set(git("ls-files", "--others", "--exclude-standard", "-z").split("\0")) - {""}
    worktree_findings, worktree_demo, worktree_privacy, worktree_synthetic = [], [], [], []
    worktree_files, worktree_bytes = 0, 0
    # These are this script's generated reports; excluding them prevents reports
    # about previous reports growing recursively on every run. Their committed
    # versions are still covered by the Git-object scan above.
    own_reports = {"week8/audit/history-security.json", "week8/audit/history-security.txt"}
    for path in sorted((current | untracked) - own_reports):
        full_path = ROOT / path
        if not full_path.is_file():
            continue
        content = full_path.read_bytes()
        worktree_files += 1
        worktree_bytes += len(content)
        groups = scan_text(content.decode("utf-8", errors="replace"), [path], {"source": "worktree"})
        for destination, rows in zip((worktree_findings, worktree_demo, worktree_privacy, worktree_synthetic), groups):
            destination.extend(rows)
    current_blobs = {entry.split()[2].decode() for entry in git("ls-tree", "-rz", "HEAD", binary=True).split(b"\0") if entry}
    required = ["README.md", "intent.yaml", "wic2005-intent.yang", "validate.py", "sync.py", "run_tests.sh",
                "old/wic2005-intent.yang", "old/example-wifi.yang", "tests/good.yaml",
                "evidence/tests.txt", "evidence/gate.txt", "evidence/update.txt"]
    ignore_probes = ["week8/__pycache__/example.pyc", "week8/.env", "week8/.env.local",
                     "week8/credentials.json", "week8/private.key", "week8/test.tmp"]
    ignored = {path: subprocess.run(["git", "check-ignore", "--no-index", "-q", path], cwd=ROOT).returncode == 0
               for path in ignore_probes}
    week7_paths = sorted(path for path in historical_paths if re.search(r"(?i)(?:week[-_]?0?7|lab[-_]?0?7)(?:/|\\)", path))
    clients = sorted(path for path in historical_paths if Path(path).name in ("sync.py", "intent.yaml"))
    result = {
        "audited_head": head,
        "scope": "All local file blobs and raw commit headers/messages, including refs, reflog-only and dangling history; plus current tracked and nonignored untracked worktree files. No Git mutation.",
        "commands": ["git for-each-ref --format=%(refname) %(objectname)",
                     "git rev-list --all --count", "git rev-list --all --reflog --count",
                     "git rev-list --objects <branch/tag SHAs>", "git rev-list --count <branch/tag SHAs>",
                     "git cat-file --batch-all-objects --batch-check=%(objectname) %(objecttype) %(objectsize)",
                     "git ls-tree -rz --full-tree <each local commit object>",
                     "git cat-file --batch", "git ls-files -z", "git ls-files --stage -z",
                     "git ls-files --others --exclude-standard -z", "git ls-tree -rz HEAD",
                     "git check-ignore --no-index -q <each probe>",
                     "git log --reverse --format=%h %aI %s <branch/tag SHAs> -- week8",
                     "git rev-list --left-right --count HEAD...origin/main"],
        "counts": {"all_ref_commits": int(git("rev-list", "--all", "--count")),
                   "branch_and_tag_history_commits": int(git("rev-list", "--count", *branch_tag_oids)),
                   "ref_and_reflog_commits": int(git("rev-list", "--all", "--reflog", "--count")),
                   "all_object_types": dict(Counter(kind for _, kind, _ in objects)),
                   "historical_paths": len(historical_paths), "unique_blobs_scanned": len(blob_rows),
                   "commit_metadata_objects_scanned": len(commit_rows),
                   "commit_metadata_bytes_scanned": sum(size for _, size in commit_rows),
                   "blob_bytes_scanned": sum(size for _, size in blob_rows), "binary_blobs_also_scanned": binary_blobs,
                   "tracked_current_files": len(current), "tracked_week8_files": sum(p.startswith("week8/") for p in current),
                   "worktree_files_scanned": worktree_files, "worktree_bytes_scanned": worktree_bytes},
        "refs": [name + " " + oid for name, oid in ref_rows],
        "branch_and_tag_refs": [name + " " + oid for name, oid in branch_tag_refs],
        "private_checkpoint_refs": [name + " " + oid for name, oid in ref_rows if (name, oid) not in branch_tag_refs],
        "published_history_basis": "Branch/tag ancestry is separated from private agent/Codex refs. Root verifies live advertised remote heads/tags independently before reporting public synchronization.",
        "week7_historical_paths": week7_paths,
        "all_historical_sync_and_intent_paths": clients,
        "original_week7_submission_found": any(not path.startswith("week8/upstream/") for path in week7_paths),
        "week8_commits": git("log", "--reverse", "--format=%h %aI %s", *branch_tag_oids, "--", "week8").splitlines(),
        "history_interpretation": "Initial four Week8 topic/publication commits occurred within 66 seconds; they do not independently prove incremental implementation or student authorship. Do not backdate or fabricate history.",
        "recognizable_secret_candidates": findings,
        "commit_metadata_secret_candidates": commit_findings,
        "commit_metadata_public_demo_occurrences": commit_demo,
        "commit_metadata_full_id_occurrences": commit_privacy,
        "branch_and_tag_commit_metadata_full_id_occurrences": [row for row in commit_privacy if row["commit"] in branch_tag_objects],
        "private_checkpoint_only_commit_metadata_full_id_occurrences": [row for row in commit_privacy if row["commit"] in ref_reachable_objects and row["commit"] not in branch_tag_objects],
        "local_only_commit_metadata_full_id_occurrences": [row for row in commit_privacy if row["commit"] not in ref_reachable_objects],
        "commit_metadata_scope_counts": {
            "branch_and_tag_commits": sum(oid in branch_tag_objects for oid in commits),
            "private_checkpoint_only_commits": sum(oid in ref_reachable_objects and oid not in branch_tag_objects for oid in commits),
            "local_reflog_or_dangling_only_commits": sum(oid not in ref_reachable_objects for oid in commits),
        },
        "current_secret_candidate_count": sum(row["blob"] in current_blobs for row in findings),
        "worktree_recognizable_secret_candidates": worktree_findings,
        "worktree_scan_exclusions": sorted(own_reports),
        "synthetic_fixture_occurrences": synthetic,
        "worktree_synthetic_fixture_occurrences": worktree_synthetic,
        "synthetic_fixture_note": "Only exact known path/value pairs for the controlled-401 mock and invalid-intent HTTP sentinel are classified as synthetic; the same literals elsewhere are flagged.",
        "synthetic_classification_self_checks": "PASS: exact known fixture classified; same literal in unrelated path flagged.",
        "public_demo_credential_occurrences": demo,
        "worktree_public_demo_credential_occurrences": worktree_demo,
        "public_demo_credential_note": "netops-pass and viewer-pass are public course API demonstration accounts, not personal or production credentials.",
        "historical_full_id_occurrences": privacy,
        "worktree_full_id_occurrences": worktree_privacy,
        "full_id_target_derived_from_local_folder": owner_id is not None,
        "ref_reachable_historical_full_id_occurrences": [row for row in privacy if row["blob"] in ref_reachable_objects],
        "branch_and_tag_historical_full_id_occurrences": [row for row in privacy if row["blob"] in branch_tag_objects],
        "private_checkpoint_only_historical_full_id_occurrences": [row for row in privacy if row["blob"] in ref_reachable_objects and row["blob"] not in branch_tag_objects],
        "local_only_historical_full_id_occurrences": [row for row in privacy if row["blob"] not in ref_reachable_objects],
        "current_repository_full_id_occurrences": [row for row in privacy if row["blob"] in current_blobs],
        "current_week8_full_id_occurrences": [row for row in privacy if row["blob"] in current_blobs and any(path.startswith("week8/") for path in row["paths"])],
        "ignore_probes": ignored,
        "required_files_tracked": {"week8/" + path: "week8/" + path in current for path in required},
        "negative_fixture_count": len([p for p in current if re.fullmatch(r"week8/tests/bad-.*\.yaml", p)]),
        "tracking_relation": git("rev-list", "--left-right", "--count", "HEAD...origin/main").strip(),
        "limitations": ["Pattern scanning cannot prove absence of arbitrary unknown credentials.",
                       "Local origin/main is a cached tracking ref; root verifies the live remote separately.",
                       "Prior student understanding, manual runs and development process cannot be inferred from Git artifacts."]
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "history-security.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    lines = ["Read-only Git history/security audit", "Audited HEAD: " + head,
             json.dumps(result["counts"], sort_keys=True),
             "Original Week7 submission found: " + str(result["original_week7_submission_found"]),
             "Recognizable secret candidates (values redacted): " + str(len(findings)),
             "Raw commit headers/messages secret candidates: " + str(len(commit_findings)),
             "Raw commit headers/messages full-ID occurrences: " + str(len(commit_privacy)),
             "Of those, branch/tag commit metadata occurrences: " + str(len(result["branch_and_tag_commit_metadata_full_id_occurrences"])),
             "Of those, private checkpoint-only commit metadata occurrences: " + str(len(result["private_checkpoint_only_commit_metadata_full_id_occurrences"])),
             "Of those, local reflog/dangling commit metadata occurrences: " + str(len(result["local_only_commit_metadata_full_id_occurrences"])),
             "Current candidate count: " + str(result["current_secret_candidate_count"]),
             "Current tracked/nonignored-untracked worktree candidates: " + str(len(worktree_findings)),
             "Synthetic controlled-test fixture occurrences in worktree: " + str(len(worktree_synthetic)),
             "Public demonstration credential occurrences: " + str(len(demo)),
             "Historical full-ID occurrences: " + str(len(privacy)),
             "Of those, branch/tag history occurrences: " + str(len(result["branch_and_tag_historical_full_id_occurrences"])),
             "Of those, private agent/Codex checkpoint-only occurrences: " + str(len(result["private_checkpoint_only_historical_full_id_occurrences"])),
             "Of those, local-only reflog/dangling occurrences: " + str(len(result["local_only_historical_full_id_occurrences"])),
             "Current repository full-ID occurrences: " + str(len(result["current_repository_full_id_occurrences"])),
             "Current Week8 full-ID occurrences: " + str(len(result["current_week8_full_id_occurrences"])),
             "Current worktree full-ID occurrences: " + str(len(worktree_privacy)),
             "Ignore probes: " + json.dumps(ignored, sort_keys=True),
             "Required files all tracked: " + str(all(result["required_files_tracked"].values())),
             "Cached HEAD...origin/main ahead/behind: " + result["tracking_relation"],
             result["history_interpretation"],
             "Candidate details contain only category, blob, path and line; inspect JSON for redacted locations."]
    (OUT / "history-security.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
