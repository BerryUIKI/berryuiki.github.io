"""Fetch only the unauthenticated, publicly visible GitHub contribution calendar."""
import argparse
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from http.client import HTTPException
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

USERNAME = "BerryUIKI"
SOURCE = f"https://github.com/users/{USERNAME}/contributions"
SNAPSHOT_PATH = Path(__file__).resolve().parent / "src/content/github-contributions.json"


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tooltips = {}
        self.tooltip_id = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "ContributionCalendar-day" in attrs.get("class", "").split() and attrs.get("data-date"):
            cell_id = attrs["id"]
            if cell_id in self.cells:
                raise ValueError("Duplicate contribution cell")
            self.cells[cell_id] = {"date": attrs["data-date"], "level": int(attrs["data-level"])}
        if tag == "tool-tip" and attrs.get("for"):
            self.tooltip_id = attrs["for"]
            self.tooltips[self.tooltip_id] = ""

    def handle_data(self, data):
        if self.tooltip_id is not None:
            self.tooltips[self.tooltip_id] += data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip_id = None

    def days(self):
        days = []
        for cell_id, cell in self.cells.items():
            tooltip = self.tooltips.get(cell_id, "").strip()
            match = re.match(r"^(No|[0-9][0-9,]*) contributions?\b", tooltip)
            if not match:
                raise ValueError(f"Missing contribution count for {cell['date']}")
            count = 0 if match[1] == "No" else int(match[1].replace(",", ""))
            days.append({**cell, "count": count})
        return sorted(days, key=lambda day: day["date"])


def validate_snapshot(snapshot):
    if snapshot.get("username") != USERNAME or snapshot.get("source") != SOURCE:
        raise ValueError("Unexpected contribution source")
    datetime.fromisoformat(snapshot["updated_at"].replace("Z", "+00:00"))
    days = snapshot["days"]
    if not 350 <= len(days) <= 371:
        raise ValueError("Incomplete contribution year")
    previous = None
    for day in days:
        current = date.fromisoformat(day["date"])
        if previous is not None and current != previous + timedelta(days=1):
            raise ValueError("Contribution dates must be unique and consecutive")
        if type(day["level"]) is not int or not 0 <= day["level"] <= 4:
            raise ValueError("Invalid contribution level")
        if type(day["count"]) is not int or day["count"] < 0:
            raise ValueError("Invalid contribution count")
        if (day["count"] == 0) != (day["level"] == 0):
            raise ValueError("Contribution count and level disagree")
        previous = current
    return snapshot


def load_snapshot(path=None):
    path = path or SNAPSHOT_PATH
    return validate_snapshot(json.loads(path.read_text(encoding="utf-8")))


def fetch_snapshot():
    # No GitHub token, cookies, or authenticated API: only what public visitors see.
    request = Request(SOURCE, headers={"User-Agent": "THE-BERRY-Portfolio", "Accept-Language": "en-US,en;q=0.9"})
    with urlopen(request, timeout=20) as response:
        content = response.read(2_000_001)
    if len(content) > 2_000_000:
        raise ValueError("Unexpected contribution response size")
    parser = CalendarParser()
    parser.feed(content.decode("utf-8"))
    return validate_snapshot({
        "username": USERNAME,
        "source": SOURCE,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "days": parser.days(),
    })


def snapshot_json(snapshot):
    # One row per day keeps the checked-in fallback easy to inspect.
    header = {key: value for key, value in snapshot.items() if key != "days"}
    start = json.dumps(header, ensure_ascii=False, indent=2).rstrip()[:-1].rstrip()
    rows = ",\n".join("    " + json.dumps(day, separators=(", ", ": ")) for day in snapshot["days"])
    return start + ',\n  "days": [\n' + rows + '\n  ]\n}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdout", action="store_true", help="Print fresh data without updating the fallback")
    args = parser.parse_args()
    try:
        snapshot = fetch_snapshot()
    except (OSError, HTTPException, ValueError, KeyError) as error:
        if args.stdout:
            raise SystemExit(f"Cannot fetch public contributions: {error}") from error
        cached = load_snapshot()
        print(f"::warning::GitHub calendar unavailable; retaining snapshot from {cached['updated_at']}: {error}", file=sys.stderr)
        return
    if args.stdout:
        print(snapshot_json(snapshot), end="")
    else:
        temporary = SNAPSHOT_PATH.with_suffix(".tmp")
        temporary.write_text(snapshot_json(snapshot), encoding="utf-8")
        temporary.replace(SNAPSHOT_PATH)
        print(f"Public GitHub calendar refreshed: {len(snapshot['days'])} days")


if __name__ == "__main__":
    main()
