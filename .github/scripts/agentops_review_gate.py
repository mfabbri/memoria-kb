"""Verify an explicit owner authorization for protected changes."""

import json
import os
import subprocess
import sys


def api(path, paginate=False):
    command = ["gh", "api", path]
    if paginate:
        command.extend(["--paginate", "--slurp"])
    return json.loads(subprocess.check_output(command, text=True))


def authorized(comments, owner, number, head):
    marker = f"AgentOps-Owner-Authorization: PR {number} SHA {head}"
    return any(
        comment.get("user", {}).get("login", "").casefold() == owner.casefold()
        and comment.get("author_association") == "OWNER"
        and marker in comment.get("body", "").splitlines()
        for comment in comments
    )


def main():
    with open(sys.argv[1], encoding="utf-8") as stream:
        result = json.load(stream)
    if (result.get("local") != "base_compared"
            or result.get("base") != os.environ["BASE_SHA"]
            or not isinstance(result.get("review_required"), list)):
        raise ValueError("Invalid trusted checker result")
    if not result["review_required"]:
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    number = os.environ["PR_NUMBER"]
    head = os.environ["PR_HEAD"]
    endpoint = f"repos/{repo}/pulls/{number}"
    pr = api(endpoint)
    if pr["head"]["sha"] != head:
        raise ValueError("Pull request head changed")
    owner = api(f"repos/{repo}")["owner"]["login"]
    pages = api(f"repos/{repo}/issues/{number}/comments", paginate=True)
    comments = [comment for page in pages for comment in page]
    reviews = [review for page in api(endpoint + "/reviews", paginate=True) for review in page]
    latest = {}
    for review in sorted(reviews, key=lambda item: item["id"]):
        state = review["state"].upper()
        if state in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            latest[review["user"]["login"].casefold()] = state
    if "CHANGES_REQUESTED" in latest.values():
        raise ValueError("An outstanding changes-requested review blocks authorization")
    if not authorized(comments, owner, number, head):
        raise ValueError("Explicit owner authorization for the current head is required")
    if api(endpoint)["head"]["sha"] != head:
        raise ValueError("Pull request head changed during verification")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        print(f"AgentOps authorization gate failed: {error}", file=sys.stderr)
        sys.exit(1)
