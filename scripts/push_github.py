#!/usr/bin/env python3
"""Bootstrap + push the local Sandbox repo to GitHub via the GitHub REST API.

First run (empty remote): creates a README via the Contents API to
initialize the repo (the Git Data API refuses empty repos), then creates
a root commit with every tracked file and force-moves main to it.
Later runs: creates a commit on top of current main and fast-forwards it.
Uses the stored custom.github credential through the authd surrogate
(never touches the real token).

Usage: python3 push_github.py "commit message"
"""
import base64
import json
import subprocess
import sys
import urllib.request
import urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

OWNER = "varunsrinivas2904-dev"
REPO = "sandbox-memory"
LOCAL = "/home/hatch/workspace/sandbox-memory"
API = f"https://api.github.com/repos/{OWNER}/{REPO}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def api(method, path, payload=None):
    url = API + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/vnd.github+json")
    add_surrogate_to_request(req, "custom.github", allowed_hosts=["api.github.com"])
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=120) as resp:
        return read_json_response(resp)


def get_ref():
    try:
        return api("GET", "/git/refs/heads/main")
    except urllib.error.HTTPError as e:
        if e.code in (404, 409):
            # 404: ref missing; 409: repo is empty (no commits yet).
            return None
        raise


def main():
    if len(sys.argv) < 2:
        print("usage: push_github.py \"commit message\"")
        sys.exit(1)
    commit_msg = sys.argv[1]

    out = subprocess.run(
        ["git", "-C", LOCAL, "ls-files"],
        capture_output=True, text=True, check=True,
    )
    files = [f for f in out.stdout.splitlines() if f.strip()]
    print(f"tracked files: {len(files)}")

    ref = get_ref()
    if ref is None:
        # Empty remote: initialize with a README via the Contents API.
        print("remote is empty; initializing with README via Contents API")
        readme = open(f"{LOCAL}/README.md", "rb").read()
        api("PUT", "/contents/README.md", {
            "message": "Initial commit",
            "content": base64.b64encode(readme).decode("ascii"),
            "branch": "main",
        })
        print("README created; remote initialized")
        parent = None
    else:
        parent = ref["object"]["sha"]
        print("parent:", parent)

    # 1. Blobs for every tracked file.
    tree_entries = []
    for rel in files:
        with open(f"{LOCAL}/{rel}", "rb") as fh:
            raw = fh.read()
        try:
            content = raw.decode("utf-8")
            encoding = "utf-8"
        except UnicodeDecodeError:
            content = base64.b64encode(raw).decode("ascii")
            encoding = "base64"
        blob = api("POST", "/git/blobs", {"content": content, "encoding": encoding})
        tree_entries.append({
            "path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"],
        })
    print(f"blobs created: {len(tree_entries)}")

    # 2. Tree.
    tree = api("POST", "/git/trees", {"tree": tree_entries})
    print("tree:", tree["sha"])

    # 3. Commit. Root commit on first run (replaces the throwaway README
    # commit); otherwise on top of main.
    payload = {"message": commit_msg, "tree": tree["sha"]}
    if parent:
        payload["parents"] = [parent]
    commit = api("POST", "/git/commits", payload)
    print("commit:", commit["sha"])

    # 4. Move main to the new commit (force on first run, fast-forward after).
    if parent:
        ref = api("PATCH", "/git/refs/heads/main", {"sha": commit["sha"]})
    else:
        ref = api("PATCH", "/git/refs/heads/main", {"sha": commit["sha"], "force": True})
    print("ref:", ref["ref"], "->", ref["object"]["sha"])
    print("PUSH COMPLETE")


if __name__ == "__main__":
    main()
