"""Settings read from environment variables (GitHub Actions secrets/variables)."""
import os

BLOG_ID = os.environ.get("BLOG_ID", "1702118901943966786")
BLOG_URL = os.environ.get("BLOG_URL", "https://eowkdqn37.blogspot.com")

# Google OAuth (one refresh token covers Blogger + Sheets)
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REFRESH_TOKEN = os.environ.get("GOOGLE_REFRESH_TOKEN", "")

# Keyword queue: Google Sheet if SHEET_ID is set, otherwise topics.csv in the repo
SHEET_ID = os.environ.get("SHEET_ID", "")
SHEET_TAB = os.environ.get("SHEET_TAB", "글목록")
TOPICS_CSV = os.environ.get("TOPICS_CSV", "topics.csv")

# "live" publishes immediately, "draft" saves as a Blogger draft for review
PUBLISH_MODE = os.environ.get("PUBLISH_MODE", "live").strip().lower()
