import feedparser

KEYWORDS = ["XRP", "Ripple", "SEC", "lawsuit", "ruling"]

def check_sentiment():
    feed_url = "https://cryptopanic.com/rss/news/"
    feed = feedparser.parse(feed_url)
    for entry in feed.entries[:10]:
        title = entry.title.lower()
        if any(keyword.lower() in title for keyword in KEYWORDS):
            return f"News Alert: {entry.title}\n{entry.link}"
    return None
