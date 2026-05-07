#!/usr/bin/env python3
"""Simple RNR Tire Express page scraper for interview study notes.

Uses only Python standard library so it can run without installing packages.
It extracts page text from a fixed list of official URLs and writes raw text
files into ./scraped_rnr/.
"""

from __future__ import annotations

import html
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


URLS = [
    "https://rnrtires.com/",
    "https://rnrtires.com/services/",
    "https://rnrtires.com/payment-options/",
    "https://rnrtires.com/tips-guides/",
    "https://rnrtires.com/services/alignments/",
    "https://rnrtires.com/services/flat-tire-repair/",
    "https://rnrtires.com/services/nitrogen/",
    "https://rnrtires.com/services/tire-rotation/",
    "https://rnrtires.com/services/maintenance/",
    "https://rnrtires.com/services/caliper-painting/",
    "https://rnrtires.com/tips-guides/what-you-need-to-know-about-driving-on-a-flat-tire/",
    "https://rnrtires.com/tips-guides/how-to-tell-if-your-tires-need-to-be-balanced/",
    "https://rnrtires.com/tips-guides/chrome-vs-polished-wheels-whats-the-difference/",
]


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "svg"}:
            self._skip_depth += 1
        if tag in {"p", "br", "li", "h1", "h2", "h3", "h4", "section", "article"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg"} and self._skip_depth:
            self._skip_depth -= 1
        if tag in {"p", "li", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            text = html.unescape(data).strip()
            if text:
                self.parts.append(text)

    def text(self) -> str:
        raw = " ".join(self.parts)
        lines = [re.sub(r"\s+", " ", line).strip() for line in raw.splitlines()]
        return "\n".join(line for line in lines if line)


def slug(url: str) -> str:
    path = url.rstrip("/").split("rnrtires.com/", 1)[-1] or "home"
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") + ".txt"


def fetch(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 study-guide-scraper/1.0",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urlopen(request, timeout=30) as response:
        body = response.read().decode("utf-8", errors="replace")
    parser = TextExtractor()
    parser.feed(body)
    return parser.text()


def main() -> int:
    output_dir = Path("scraped_rnr")
    output_dir.mkdir(exist_ok=True)

    failures = 0
    for index, url in enumerate(URLS, start=1):
        print(f"[{index}/{len(URLS)}] {url}")
        try:
            text = fetch(url)
        except (HTTPError, URLError, TimeoutError) as exc:
            failures += 1
            print(f"  failed: {exc}", file=sys.stderr)
            continue

        filename = output_dir / slug(url)
        filename.write_text(f"Source: {url}\n\n{text}\n", encoding="utf-8")
        print(f"  wrote {filename}")
        time.sleep(1)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
