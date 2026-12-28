#!/usr/bin/env python3
"""Open a GitHub issue when one of the board's data jobs fails twice in a row; close it after a good run.

Runs from .github/workflows/watchdog.yml each time a data job finishes.
The repository is public, so issue titles and text stay generic (no names or addresses).
"""
import json
import os
import urllib.request

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GITHUB_TOKEN"]
API = "https://api.github.com/repos/" + REPO
LABEL = "board-problem"  # not "reminder": remind.py and reminder-done.yml key on that label
FAILS_BEFORE_ALERT = 2


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": "Bearer " + TOKEN,
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def main():
    name = os.environ["WORKFLOW_NAME"]
    title = "Board problem: '%s' job failing" % name
    # Latest finished runs of this workflow, newest first (skip manual test runs that were cancelled)
    runs = [r for r in call("GET", "/actions/workflows/%s/runs?per_page=10" % os.environ["WORKFLOW_ID"])["workflow_runs"]
            if r["status"] == "completed" and r["conclusion"] in ("success", "failure")]
    if not runs:
        return
    streak = 0
    for r in runs:
        if r["conclusion"] != "failure":
            break
        streak += 1
    open_issue = next((i for i in call("GET", "/issues?state=open&labels=%s&per_page=100" % LABEL)
                       if i["title"] == title), None)

    if streak == 0:
        if open_issue:
            call("PATCH", "/issues/%d" % open_issue["number"],
                 {"state": "closed", "body": (open_issue["body"] or "") + "\n\nFixed: the run on %s worked (%s)."
                  % (runs[0]["created_at"][:10], runs[0]["html_url"])})
            print("Closed", open_issue["html_url"])
        return
    if streak < FAILS_BEFORE_ALERT:
        print("%s failed once; waiting for a second failure before raising an issue." % name)
        return

    latest = runs[0]
    failed_steps = []
    for job in call("GET", "/actions/runs/%d/jobs" % latest["id"])["jobs"]:
        failed_steps += [s["name"] for s in job["steps"] if s["conclusion"] == "failure"]
    since = runs[streak - 1]["created_at"][:10]
    body = ("The **%s** job has failed %d times in a row (since %s), so the family board may be showing old data.\n\n"
            "Latest failed run: %s\nFailed steps: %s\n\n"
            "This issue closes by itself after the next good run. Please don't add ratings to this repository by hand: "
            "it is public, and the next run would replace them."
            % (name, streak, since, latest["html_url"], ", ".join(failed_steps) or "see the run"))
    if open_issue:
        call("PATCH", "/issues/%d" % open_issue["number"], {"body": body})  # quiet update, no new notification
        print("Updated", open_issue["html_url"])
    else:
        issue = call("POST", "/issues", {"title": title, "labels": [LABEL], "body": body})
        print("Opened", issue["html_url"])


if __name__ == "__main__":
    main()
