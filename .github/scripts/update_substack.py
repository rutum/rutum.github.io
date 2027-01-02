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
from email.utils import parsedate_to_datetime

FEED = "https://rutum.substack.com/feed"
OUT = "_data/substack.json"
LIMIT = 5


def clean(text):
    text = html.unescape(text or "")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()


def main():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (site-refresh)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        root = ET.fromstring(resp.read())
    posts = []
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate")
        if not (title and link and pub):
            continue
        date = parsedate_to_datetime(pub)
        posts.append(
            {
                "title": title,
                "url": link,
                "date": date.strftime("%B %Y"),
                "subtitle": clean(item.findtext("description")),
            }
        )
        if len(posts) == LIMIT:
            break
    if not posts:
        print("No posts found in feed", file=sys.stderr)
        return 1
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(posts, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Wrote {len(posts)} posts to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
