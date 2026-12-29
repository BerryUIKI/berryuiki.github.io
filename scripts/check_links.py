"""Audit outbound site links. Distinguish missing pages from unavailable services."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        url = dict(attrs).get("href") or ""
        if tag == "a" and url.startswith(("https://", "http://")):
            self.urls.add(url.split("#")[0])


def check(url):
    try:
        with urlopen(Request(url, headers={"User-Agent": "BerryUIKI-LinkCheck/1.0"}), timeout=12) as response:
            return response.status
    except HTTPError as error:
        return error.code
    except (OSError, ValueError) as error:
        return type(error).__name__


if __name__ == "__main__":
    parser = Links()
    for page in Path("dist").rglob("*.html"):
        parser.feed(page.read_text(encoding="utf-8"))
    urls = sorted(parser.urls)
    if not urls:
        raise SystemExit("Build the website before checking links.")
    missing = uncertain = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for url, status in zip(urls, pool.map(check, urls)):
            if status in (404, 410):
                missing += 1
                print(f"::error::Missing page ({status}) {url}")
            elif not isinstance(status, int) or status >= 400:
                uncertain += 1
                print(f"::warning::Unverified ({status}) {url}")
    print(f"{len(urls)} links, {missing} missing, {uncertain} unverified")
    raise SystemExit(bool(missing))
