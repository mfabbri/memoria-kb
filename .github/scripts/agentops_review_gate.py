"""Verify independent, current-head reviews for a trusted checker result."""

import json
import os
import subprocess
import sys


def api(path, paginate=False):
    command = ["gh", "api", path]
    if paginate:
        command.extend(["--paginate", "--slurp"])
    return json.loads(subprocess.check_output(command, text=True))


def approved(reviews, author, head, writers):
    latest = {}
    for review in sorted(reviews, key=lambda item: item["id"]):
        state = review["state"].upper()
        if state in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            login = review["user"]["login"].casefold()
            latest[login] = (state, review.get("commit_id"))
    if any(state == "CHANGES_REQUESTED" for state, _ in latest.values()):
        return False
    return any(
        login != author.casefold() and login in writers and state == "APPROVED" and commit == head
        for login, (state, commit) in latest.items()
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
    pages = api(endpoint + "/reviews", paginate=True)
    reviews = [review for page in pages for review in page]
    candidates = {
        review["user"]["login"] for review in reviews
        if review["state"].upper() == "APPROVED"
        and review.get("commit_id") == head
        and review["user"]["login"].casefold() != pr["user"]["login"].casefold()
        and review["user"].get("type") == "User"
    }
    writers = set()
    for login in candidates:
        permission = api(f"repos/{repo}/collaborators/{login}/permission")["permission"]
        if permission in {"admin", "maintain", "write"}:
            writers.add(login.casefold())
    if not approved(reviews, pr["user"]["login"], head, writers):
        raise ValueError("Independent current-head approval from a writer is required")
    if api(endpoint)["head"]["sha"] != head:
        raise ValueError("Pull request head changed during verification")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        print(f"AgentOps review gate failed: {error}", file=sys.stderr)
        sys.exit(1)
