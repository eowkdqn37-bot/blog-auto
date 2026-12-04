"""Minimal Google OAuth + Blogger v3 + Sheets v4 client using a refresh token."""
import time
import requests

from . import config

TOKEN_URL = "https://oauth2.googleapis.com/token"
BLOGGER = "https://www.googleapis.com/blogger/v3"
SHEETS = "https://sheets.googleapis.com/v4/spreadsheets"

_token = {"value": None, "exp": 0.0}


class GoogleAuthError(RuntimeError):
    pass


def access_token() -> str:
    if _token["value"] and time.time() < _token["exp"] - 60:
        return _token["value"]
    missing = [n for n in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REFRESH_TOKEN")
               if not getattr(config, n)]
    if missing:
        raise GoogleAuthError("GitHub Secrets에 다음 값이 없습니다: " + ", ".join(missing))
    r = requests.post(TOKEN_URL, data={
        "client_id": config.GOOGLE_CLIENT_ID,
        "client_secret": config.GOOGLE_CLIENT_SECRET,
        "refresh_token": config.GOOGLE_REFRESH_TOKEN,
        "grant_type": "refresh_token",
    }, timeout=30)
    if r.status_code != 200:
        raise GoogleAuthError(
            f"구글 로그인 토큰 갱신 실패 ({r.status_code}): {r.text[:300]}\n"
            "→ GOOGLE_REFRESH_TOKEN이 만료되었을 수 있습니다. README의 '토큰 다시 받기'를 따라 주세요.")
    data = r.json()
    _token["value"] = data["access_token"]
    _token["exp"] = time.time() + int(data.get("expires_in", 3600))
    return _token["value"]


def _req(method: str, url: str, **kw):
    headers = kw.pop("headers", {})
    headers["Authorization"] = f"Bearer {access_token()}"
    r = requests.request(method, url, headers=headers, timeout=60, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {url} → {r.status_code}: {r.text[:500]}")
    return r.json() if r.text else {}


# ---------- Blogger ----------
def list_post_titles(limit: int = 500) -> list[str]:
    titles, page = [], None
    for status in ("live", "draft", "scheduled"):
        page = None
        while True:
            params = {"maxResults": 500, "fetchBodies": "false", "status": status}
            if page:
                params["pageToken"] = page
            data = _req("GET", f"{BLOGGER}/blogs/{config.BLOG_ID}/posts", params=params)
            titles += [p.get("title", "") for p in data.get("items", [])]
            page = data.get("nextPageToken")
            if not page or len(titles) >= limit:
                break
    return titles


def insert_post(title: str, html: str, labels: list[str], draft: bool) -> dict:
    body = {"kind": "blogger#post", "title": title, "content": html, "labels": labels}
    return _req("POST", f"{BLOGGER}/blogs/{config.BLOG_ID}/posts",
                params={"isDraft": "true" if draft else "false"}, json=body)


def list_pages() -> list[dict]:
    data = _req("GET", f"{BLOGGER}/blogs/{config.BLOG_ID}/pages", params={"status": ["live", "draft"]})
    return data.get("items", [])


def insert_page(title: str, html: str, draft: bool = False) -> dict:
    return _req("POST", f"{BLOGGER}/blogs/{config.BLOG_ID}/pages",
                params={"isDraft": "true" if draft else "false"},
                json={"kind": "blogger#page", "title": title, "content": html})


# ---------- Sheets ----------
def sheet_get(range_a1: str) -> list[list[str]]:
    data = _req("GET", f"{SHEETS}/{config.SHEET_ID}/values/{requests.utils.quote(range_a1)}")
    return data.get("values", [])


def sheet_update(range_a1: str, rows: list[list[str]]):
    _req("PUT", f"{SHEETS}/{config.SHEET_ID}/values/{requests.utils.quote(range_a1)}",
         params={"valueInputOption": "USER_ENTERED"}, json={"values": rows})


def sheet_append(range_a1: str, rows: list[list[str]]):
    _req("POST", f"{SHEETS}/{config.SHEET_ID}/values/{requests.utils.quote(range_a1)}:append",
         params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
         json={"values": rows})
