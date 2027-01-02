#!/usr/bin/env python3
"""Fetch the latest posts from the Substack RSS feed and write _data/substack.json.

Exits non-zero (leaving the existing file untouched) if the feed cannot be read or has no posts.
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime

FEED = "https://rutum.substack.com/feed"
ARCHIVE = "https://rutum.substack.com/api/v1/archive?sort=new&limit=5"
OUT = "_data/substack.json"
LIMIT = 5
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/rss+xml, application/json, text/xml, */*",
    "Accept-Language": "en-US,en;q=0.9",
}


def clean(text):
    text = html.unescape(text or "")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def from_feed():
    root = ET.fromstring(fetch(FEED))
    posts = []
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate")
        if not (title and link and pub):
            continue
        posts.append(
            {
                "title": title,
                "url": link,
                "date": parsedate_to_datetime(pub).strftime("%B %Y"),
                "subtitle": clean(item.findtext("description")),
            }
        )
    return posts


def from_archive():
    data = json.loads(fetch(ARCHIVE))
    items = data["posts"] if isinstance(data, dict) else data
    posts = []
    for item in items:
        title = clean(item.get("title"))
        link = item.get("canonical_url") or ""
        pub = item.get("post_date")
        if not (title and link and pub):
            continue
        date = datetime.fromisoformat(pub.replace("Z", "+00:00"))
        posts.append(
            {
                "title": title,
                "url": link,
                "date": date.strftime("%B %Y"),
                "subtitle": clean(item.get("subtitle") or item.get("description")),
            }
        )
    return posts


def main():
    posts = []
    for name, getter in (("feed", from_feed), ("archive API", from_archive)):
        try:
            posts = getter()[:LIMIT]
        except Exception as exc:  # noqa: BLE001
            print(f"{name} failed: {exc}", file=sys.stderr)
            continue
        if posts:
            print(f"Loaded {len(posts)} posts from {name}")
            break
    if not posts:
        print("No posts retrieved; leaving existing data untouched", file=sys.stderr)
        return 1
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(posts, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
