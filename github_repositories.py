"""Refresh the public repository snapshot without credentials."""
from datetime import datetime, timezone
from http.client import HTTPException
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

from github_contributions import USERNAME

SNAPSHOT_PATH = Path(__file__).resolve().parent / "src/content/github-public.json"
PROFILE = f"https://github.com/{USERNAME}"


def fetch_page(page):
    url = (f"https://api.github.com/users/{USERNAME}/repos"
           f"?type=owner&sort=full_name&per_page=100&page={page}")
    with urlopen(Request(url, headers={"User-Agent": "BerryUIKI-site"}), timeout=20) as response:
        return json.load(response)


def fetch_repositories():
    repos = {}
    page = 1
    while True:
        rows = fetch_page(page)
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError("Invalid repository page")
        for row in rows:
            name = row["name"]
            if (not name or name in repos or row["private"] is not False
                    or row["html_url"] != f"{PROFILE}/{name}"
                    or type(row["fork"]) is not bool or type(row["archived"]) is not bool):
                raise ValueError("Unexpected repository metadata")
            # Reject stale pre-rename pages and keep the last verified snapshot.
            if name.casefold() in {"ai-studio", "berry-ai-studio", "berry ai studio"}:
                raise ValueError("Obsolete repository name")
            repos[name] = {"isArchived": row["archived"], "isFork": row["fork"],
                           "name": name, "url": row["html_url"]}
        if len(rows) < 100:
            break
        page += 1
    if not repos:
        raise ValueError("Empty repository response")
    return list(repos.values())


def main():
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    try:
        repos = fetch_repositories()
    except (OSError, HTTPException, ValueError, KeyError, TypeError) as error:
        if not snapshot["repositories"]:
            raise
        print(f"::warning::Keeping repository snapshot from {snapshot['checked_on']}: {error}", file=sys.stderr)
        return
    snapshot.update(checked_on=datetime.now(timezone.utc).date().isoformat(), repositories=repos)
    temporary = SNAPSHOT_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(SNAPSHOT_PATH)
    print(f"Public repositories refreshed: {len(repos)}")


if __name__ == "__main__":
    main()
