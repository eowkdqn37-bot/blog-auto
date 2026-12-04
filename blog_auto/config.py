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

# Writing
MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
NICHE = os.environ.get(
    "BLOG_NICHE",
    "5060 세대를 위한 정부지원금·복지제도, 국민연금·기초연금·주택연금 등 노후 재무, "
    "건강보험·실손보험, 중장년 건강관리 정보",
)
AUDIENCE = os.environ.get("BLOG_AUDIENCE", "50~60대와 그 자녀 세대")

# "live" publishes immediately, "draft" saves as a Blogger draft for review
PUBLISH_MODE = os.environ.get("PUBLISH_MODE", "live").strip().lower()
POSTS_PER_RUN = int(os.environ.get("POSTS_PER_RUN", "1") or 1)
# When fewer than this many keywords are waiting, Claude adds new ones
MIN_QUEUE = int(os.environ.get("MIN_QUEUE", "5") or 5)
