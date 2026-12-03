import os
import re
import feedparser

VELOG_ID = "jungchoi1"
RSS_URL = f"https://v2.velog.io/rss/@{VELOG_ID}"
POSTS_DIR = "velog-posts"

os.makedirs(POSTS_DIR, exist_ok=True)
feed = feedparser.parse(RSS_URL)

for entry in feed.entries:
    safe_title = re.sub(r'[\\/:*?"<>|]', "_", entry.title).strip()
    file_path = os.path.join(POSTS_DIR, f"{safe_title}.md")

    content = (
        f"# {entry.title}\n\n"
        f"- Link: {entry.link}\n"
        f"- Published: {getattr(entry, 'published', '')}\n\n"
        f"{getattr(entry, 'summary', '')}\n"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

print(f"Synced {len(feed.entries)} posts.")
