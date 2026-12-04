"""Publishes every post file in posts/ready/ to Blogger, records it in the sheet,
and moves the file to posts/published/."""
import datetime as dt
import glob
import os
import shutil
import sys
import traceback

from . import config, google_api, post_file, queue

KST = dt.timezone(dt.timedelta(hours=9))
READY, DONE_DIR = "posts/ready", "posts/published"


def _norm(s):
    return "".join(s.split()).lower()


def _find_topic(q, keyword):
    for t in q.all():
        if _norm(t.keyword) == _norm(keyword):
            return t
    q.add([(keyword, "")])
    return [t for t in q.all() if _norm(t.keyword) == _norm(keyword)][-1]


def run() -> int:
    files = sorted(glob.glob(f"{READY}/*.html"))
    if not files:
        print("올릴 글이 없습니다.")
        return 0
    q = queue.get_queue()
    q.ensure_header()
    titles = {_norm(t) for t in google_api.list_post_titles()}
    draft = config.PUBLISH_MODE == "draft"
    failed = 0
    os.makedirs(DONE_DIR, exist_ok=True)
    for path in files:
        print("▶", path)
        topic = None
        try:
            p = post_file.parse(open(path, encoding="utf-8").read())
            topic = _find_topic(q, p.keyword or os.path.basename(path))
            errs = post_file.problems(p)
            if errs:
                raise post_file.PostError(" / ".join(errs))
            if _norm(p.title) in titles:
                raise post_file.PostError(f"같은 제목의 글이 이미 있습니다: {p.title}")
            res = google_api.insert_post(p.title, p.html, p.labels, draft)
            url = res.get("url", "") or "(임시저장)"
            q.mark(topic, queue.DONE, p.title, url, dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
                   "임시저장" if draft else "")
            titles.add(_norm(p.title))
            shutil.move(path, os.path.join(DONE_DIR, os.path.basename(path)))
            print(f"  ✓ {'임시저장' if draft else '발행'}: {p.title} {url}")
        except Exception as e:
            failed += 1
            traceback.print_exc()
            if topic:
                q.mark(topic, queue.FAILED, memo=str(e))
            os.makedirs("posts/failed", exist_ok=True)
            shutil.move(path, os.path.join("posts/failed", os.path.basename(path)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
