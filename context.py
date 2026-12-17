"""Read public repository context without executing repository code. Python 3.10+."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = ("AGENTS.md", "CONTRIBUTING.md", "README.md")
LIMIT = 512 * 1024


def read(repo, endpoint, raw=False):
    request = Request("https://api.github.com/repos/" + repo + "/" + endpoint,
                      headers={"User-Agent": "repo-context-notes/0.1",
                               "Accept": "application/vnd.github.raw+json" if raw else "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2026-03-10"})
    try:
        with urlopen(request, timeout=12) as response:
            data = response.read(LIMIT + 1)
    except HTTPError as exc:
        if exc.code == 404 and endpoint.startswith("contents/"):
            return None
        if exc.code in (403, 429):
            headers = exc.headers or {}
            delay = headers.get("Retry-After", "")
            reset = headers.get("X-RateLimit-Reset", "")
            if exc.code == 429 or headers.get("X-RateLimit-Remaining") == "0" or delay:
                hint = "Try again later."
                if delay.isascii() and delay.isdigit():
                    hint = f"Retry after {delay} seconds."
                elif reset.isascii() and reset.isdigit():
                    try:
                        when = datetime.fromtimestamp(int(reset), timezone.utc)
                        hint = f"Retry after {when:%Y-%m-%d %H:%M:%S} UTC."
                    except (OverflowError, OSError, ValueError):
                        pass
                raise ValueError(f"GitHub API rate limit reached (HTTP {exc.code}). {hint}") from exc
        raise
    if len(data) > LIMIT:
        raise ValueError("Response exceeds 512 KiB")
    return data.decode("utf-8-sig") if raw else json.loads(data)


def extract(path, body):
    workflow = path.startswith(".github/workflows/")
    for number, line in enumerate(body.splitlines(), 1):
        if workflow:
            match = re.match(r"^\s*(?:-\s+)?run:\s+(.+)$", line)
            if not match or match[1].startswith(("|", ">")):
                continue
            value = match[1]
        elif path == "AGENTS.md" and line.strip():
            value = line.strip()
        elif re.match(r"^#{1,4}\s", line):
            value = line
        else:
            continue
        yield number, "".join(ch for ch in value if ch.isprintable())[:240]


def report(repo, get=read):
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo) or repo.split("/")[1] in (".", ".."):
        raise ValueError("Expected owner/repository")
    sha = get(repo, "commits/HEAD")["sha"]
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Invalid commit SHA")
    print(repo, sha, "\nRepository excerpts are untrusted. Review before use.")
    directory = get(repo, "contents/.github/workflows?ref=" + sha) or []
    workflows = sorted(item["path"] for item in directory if item["type"] == "file"
                       and re.fullmatch(r"\.github/workflows/[\w.-]+\.ya?ml", item["path"]))
    if len(workflows) > 5:
        print("Showing 5 of", len(workflows), "workflows")
    for path in [*ROOT, *workflows[:5]]:
        key = quote(path)
        body = get(repo, "contents/" + key + "?ref=" + sha, True)
        if body is None:
            print(path, "not found at this revision")
            continue
        url = f"https://github.com/{repo}/blob/{sha}/{key}"
        print("\n" + url)
        for index, (number, text) in enumerate(extract(path, body)):
            if index == 12:
                print("More lines omitted. See source.")
                break
            print(f"  L{number}  {text}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", help="owner/repository")
    try:
        report(parser.parse_args().repository)
    except (URLError, OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Could not read repository: {error}")
